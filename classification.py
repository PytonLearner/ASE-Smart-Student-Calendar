"""
PERSOANA 2 - Perspectiva SV: clasificarea supervizată a evenimentelor.

Intrare X: titlul + descrierea evenimentului (TF-IDF).
Ieșire y: una dintre cele 8 categorii. Categoria reală NU intră în X.

Metode comparate pe ACELEAȘI evenimente de testare:
    1. Baseline - categoria majoritară din setul de antrenare
    2. Clasificarea simbolică RI (classify_by_rules, persoana 1)
    3. Naive Bayes
    4. k-NN
    5. Decision Tree

Metodologie F2:
- 80% antrenare / 20% testare, împărțire pe familii de șabloane (fără leakage);
- TF-IDF ajustat exclusiv pe antrenare (în interiorul Pipeline-ului);
- validare încrucișată pe antrenare (StratifiedGroupKFold) pentru parametri;
- alegerea modelului final pe baza validării, NU pe setul de testare;
- acuratețe, precizie și sensibilitate (media aritmetică pe categorii), matrice de confuzie.
"""
import json
import re
import warnings
from functools import lru_cache

import joblib
import matplotlib
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             precision_score, recall_score)
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.naive_bayes import MultinomialNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

from ai_models.rule_engine import classify_by_rules
from config import settings
from config.calendar_utils import abbreviation, read_csv, write_csv

matplotlib.use("Agg")
warnings.filterwarnings("ignore", message=".*ill-defined.*")
warnings.filterwarnings("ignore", category=UserWarning, module="sklearn")
import matplotlib.pyplot as plt  # noqa: E402

MODEL_PATH = settings.MODELS_DIR / "event_classifier.joblib"
OUT_DIR = settings.RESULTS_DIR / "classification"
SELECTION_METRIC = "recall_macro"   # sensibilitatea medie: nu ignoră categoriile mici


def _subject_patterns():
    """Denumirile disciplinelor (RO + EN) și abrevierile lor, din catalogul comun."""
    names = {name for sems in settings.SUBJECT_CATALOG.values() for subjects in sems.values() for name in subjects}
    by_length = sorted(names, key=len, reverse=True)
    name_re = re.compile("|".join(re.escape(n) for n in by_length), flags=re.IGNORECASE)
    abbrs = sorted({abbreviation(n) for n in names}, key=len, reverse=True)
    abbr_re = re.compile(r"\b(" + "|".join(re.escape(a) for a in abbrs) + r")\b")
    return name_re, abbr_re


NAME_RE, ABBR_RE = _subject_patterns()


def build_text(title, description) -> str:
    """
    Preprocesare: numele disciplinei nu spune nimic despre categorie (aceeași
    disciplină are teste, examene și proiecte), deci îl înlocuim cu un marcaj.
    """
    text = f"{title or ''}. {description or ''}"
    text = NAME_RE.sub(" disciplina ", text)
    return ABBR_RE.sub(" disciplina ", text)


def make_vectorizer():
    return TfidfVectorizer(lowercase=True, strip_accents="unicode", ngram_range=(1, 2), sublinear_tf=True)


CANDIDATES = {
    "Naive Bayes": (MultinomialNB(), {"clf__alpha": [0.05, 0.1, 0.5, 1.0]}),
    "k-NN": (KNeighborsClassifier(metric="cosine", algorithm="brute"),
             {"clf__n_neighbors": [1, 3, 5, 7, 9], "clf__weights": ["uniform", "distance"]}),
    "Decision Tree": (DecisionTreeClassifier(random_state=settings.SEED),
                      {"clf__max_depth": [None, 10, 20, 40], "clf__min_samples_leaf": [1, 2, 5]}),
}


def load_dataset():
    df = read_csv(settings.PROCESSED_DIR / "classification_dataset.csv")
    df["text"] = [build_text(t, d) for t, d in zip(df["title"], df["description"])]
    return df[df["split"] == "train"].reset_index(drop=True), df[df["split"] == "test"].reset_index(drop=True)


def evaluate(y_true, y_pred) -> dict:
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision_macro": precision_score(y_true, y_pred, labels=settings.CATEGORIES,
                                           average="macro", zero_division=0),
        "recall_macro": recall_score(y_true, y_pred, labels=settings.CATEGORIES,
                                     average="macro", zero_division=0),
    }


def plot_confusion(y_true, y_pred, title, path):
    labels = [c for c in settings.CATEGORIES if c in set(y_true) | set(y_pred)]
    matrix = confusion_matrix(y_true, y_pred, labels=labels)
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.imshow(matrix, cmap="Blues")
    ax.set_xticks(range(len(labels)), [settings.CATEGORY_LABELS[c] for c in labels], rotation=45, ha="right")
    ax.set_yticks(range(len(labels)), [settings.CATEGORY_LABELS[c] for c in labels])
    for i in range(len(labels)):
        for j in range(len(labels)):
            ax.text(j, i, matrix[i, j], ha="center", va="center",
                    color="white" if matrix[i, j] > matrix.max() / 2 else "black", fontsize=9)
    ax.set(title=title, xlabel="Categoria prezisă", ylabel="Categoria reală")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def run_experiments():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    settings.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    train, test = load_dataset()
    cv = StratifiedGroupKFold(n_splits=settings.CV_FOLDS, shuffle=True, random_state=settings.SEED)
    scoring = {"accuracy": "accuracy", "precision_macro": "precision_macro", "recall_macro": "recall_macro"}

    results, cv_rows, fitted, predictions = [], [], {}, {}

    # 1. Baseline
    baseline = DummyClassifier(strategy="most_frequent").fit(train["text"], train["category"])
    predictions["Baseline (majoritară)"] = baseline.predict(test["text"])

    # 2. Reguli simbolice (nu se antrenează)
    predictions["Reguli RI"] = np.array([classify_by_rules(t, d) for t, d in zip(test["title"], test["description"])])

    # 3-5. Modele supervizate, parametri aleși prin validare încrucișată pe antrenare
    for name, (estimator, grid) in CANDIDATES.items():
        pipe = Pipeline([("tfidf", make_vectorizer()), ("clf", estimator)])
        search = GridSearchCV(pipe, grid, scoring=scoring, refit=SELECTION_METRIC, cv=cv, n_jobs=-1)
        search.fit(train["text"], train["category"], groups=train["split_group"])
        best = search.best_index_
        cv_rows.append({
            "model": name,
            "best_params": json.dumps({k.replace("clf__", ""): v for k, v in search.best_params_.items()}),
            "cv_accuracy": search.cv_results_["mean_test_accuracy"][best],
            "cv_precision_macro": search.cv_results_["mean_test_precision_macro"][best],
            "cv_recall_macro": search.cv_results_["mean_test_recall_macro"][best],
        })
        fitted[name] = search.best_estimator_
        predictions[name] = search.best_estimator_.predict(test["text"])

    for name, y_pred in predictions.items():
        results.append({"method": name, **evaluate(test["category"], y_pred)})
        safe = name.split(" ")[0].lower().replace("-", "")
        plot_confusion(test["category"], y_pred, f"Matrice de confuzie - {name}", OUT_DIR / f"confusion_{safe}.png")
        report = classification_report(test["category"], y_pred, labels=settings.CATEGORIES,
                                       output_dict=True, zero_division=0)
        per_class = pd.DataFrame(report).T.loc[settings.CATEGORIES].round(3)
        per_class.index.name = "category"
        write_csv(per_class.reset_index(), OUT_DIR / f"per_class_{safe}.csv")

    cv_table = pd.DataFrame(cv_rows).round(4)
    test_table = pd.DataFrame(results).round(4)
    write_csv(cv_table, OUT_DIR / "cv_results.csv")
    write_csv(test_table, OUT_DIR / "test_results.csv")

    # Modelul final: cel mai bun la VALIDARE, apoi reantrenat pe toată antrenarea (deja făcut de refit)
    best_name = cv_table.sort_values("cv_recall_macro", ascending=False).iloc[0]["model"]
    joblib.dump({"name": best_name, "pipeline": fitted[best_name], "categories": settings.CATEGORIES}, MODEL_PATH)
    get_model.cache_clear()

    with open(OUT_DIR / "summary.json", "w", encoding="utf-8") as f:
        json.dump({"selected_model": best_name, "selection_metric": SELECTION_METRIC,
                   "n_train": len(train), "n_test": len(test),
                   "test_distribution": test["category"].value_counts().to_dict()}, f, ensure_ascii=False, indent=2)

    print(f"[SV] antrenare: {len(train)}, testare: {len(test)}")
    print("[SV] validare încrucișată (antrenare):\n" + cv_table.to_string(index=False))
    print("[SV] setul de testare (aceleași evenimente pentru toate metodele):\n" + test_table.to_string(index=False))
    print(f"[SV] model selectat prin validare: {best_name}")
    return test_table


@lru_cache(maxsize=1)
def get_model():
    if not MODEL_PATH.exists():
        raise FileNotFoundError("Clasificatorul nu există. Rulează: python run_pipeline.py")
    return joblib.load(MODEL_PATH)


def classify_event(title: str, description: str = "") -> str:
    """Funcția comună din convenție: titlu + descriere -> categoria prezisă."""
    return str(get_model()["pipeline"].predict([build_text(title, description)])[0])


if __name__ == "__main__":
    run_experiments()