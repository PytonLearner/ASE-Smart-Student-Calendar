"""
PERSOANA 2 - Perspectiva KM: K-means pe încărcarea săptămânală a studenților.

O observație = calendarul unui student într-o săptămână (luni-duminică).
Caracteristici: număr examene, teste, proiecte, deadline-uri administrative,
activități extracurriculare, activități personale, zile cu evenimente,
numărul maxim de evenimente într-o zi.

Nu folosim student_id sau week_id ca variabile. Marcajele de început/sfârșit
ale perioadelor (vacanțe, sesiuni etc.) nu sunt sarcini academice și nu se numără.
K-means descrie încărcarea din calendar, nu stresul sau dificultatea reală.

Metodologie F2: standardizare, k între 2 și 6, Elbow + Silhouette, stabilitate
între rulări, baseline cu praguri prestabilite, comparație init random vs k-means++.
"""
import json
import time
from collections import Counter
from datetime import timedelta
from functools import lru_cache
from itertools import combinations

import joblib
import matplotlib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

from config import settings
from config.calendar_utils import read_csv, to_date, write_csv

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

FEATURE_BY_CATEGORY = {
    "examen": "n_exams",
    "test": "n_tests",
    "proiect": "n_projects",
    "administrativ": "n_admin",
    "extracurricular": "n_extracurricular",
    "personal": "n_personal",
}
TASK_FEATURES = list(FEATURE_BY_CATEGORY.values())
NON_TASK_CATEGORIES = {"vacanta", "sesiune"}
MODEL_PATH = settings.MODELS_DIR / "workload_kmeans.joblib"
OUT_DIR = settings.RESULTS_DIR / "clustering"


# ---------------------------------------------------------------------------
# Construirea caracteristicilor
# ---------------------------------------------------------------------------
def is_task(event: dict) -> bool:
    """Vacanțele, sesiunile și marcajele de perioadă nu sunt sarcini academice."""
    return event["category"] not in NON_TASK_CATEGORIES and not event.get("boundary")


def get_weekly_features(events: list, week) -> dict:
    """Funcția comună din convenție: evenimentele unui student + săptămâna -> caracteristici."""
    monday = to_date(week)
    sunday = monday + timedelta(days=6)
    features = {name: 0 for name in settings.KM_FEATURES}
    per_day = Counter()
    for event in events:
        day = to_date(event["date"])
        if not (monday <= day <= sunday) or not is_task(event):
            continue
        features[FEATURE_BY_CATEGORY[event["category"]]] += 1
        per_day[day] += 1
    features["n_days_with_events"] = len(per_day)
    features["max_events_per_day"] = max(per_day.values(), default=0)
    return features


def total_tasks(features: dict) -> int:
    return sum(int(features[f]) for f in TASK_FEATURES)


def baseline_label(features: dict) -> str:
    """Metoda de referință: pragurile din settings, definite înaintea evaluării."""
    total = total_tasks(features)
    for label, (low, high) in settings.BASELINE_THRESHOLDS.items():
        if low <= total <= high:
            return label
    return "ridicata"


# ---------------------------------------------------------------------------
# Experimente F2
# ---------------------------------------------------------------------------
def _load_matrix():
    df = read_csv(settings.PROCESSED_DIR / "clustering_dataset.csv")
    for col in settings.KM_FEATURES:
        df[col] = df[col].astype(int)
    scaler = StandardScaler().fit(df[settings.KM_FEATURES])
    X = scaler.transform(df[settings.KM_FEATURES])
    return df, X, scaler


def _silhouette(X, labels, seed=settings.SEED):
    if len(set(labels)) < 2:
        return float("nan")
    sample = min(len(X), 4000)
    return float(silhouette_score(X, labels, sample_size=sample, random_state=seed))


def _wcss(X, labels):
    return float(sum(((X[labels == c] - X[labels == c].mean(axis=0)) ** 2).sum() for c in set(labels)))


def _elbow_k(ks, inertias):
    """Punctul cel mai depărtat de dreapta dintre primul și ultimul punct al curbei."""
    x = (np.array(ks) - ks[0]) / ((ks[-1] - ks[0]) or 1)
    y = (np.array(inertias) - inertias[-1]) / ((inertias[0] - inertias[-1]) or 1)
    # dreapta trece prin (0, 1) și (1, 0): x + y - 1 = 0
    dists = np.abs(x + y - 1) / np.sqrt(2)
    return int(ks[int(np.argmax(dists))])


def select_k(X):
    rows = []
    for k in settings.KM_K_RANGE:
        model = KMeans(n_clusters=k, init="k-means++", n_init=10, random_state=settings.SEED).fit(X)
        runs = [KMeans(n_clusters=k, init="k-means++", n_init=1, random_state=s).fit_predict(X)
                for s in range(10)]
        stability = float(np.mean([adjusted_rand_score(a, b) for a, b in combinations(runs, 2)]))
        rows.append({"k": k, "inertia_wcss": round(model.inertia_, 2),
                     "silhouette": round(_silhouette(X, model.labels_), 4),
                     "stability_ari": round(stability, 4)})
    table = pd.DataFrame(rows)
    elbow = _elbow_k(table["k"].tolist(), table["inertia_wcss"].tolist())
    best_silhouette = int(table.loc[table["silhouette"].idxmax(), "k"])
    return table, elbow, best_silhouette


def compare_initializations(X, k):
    rows = []
    for init in ("random", "k-means++"):
        for seed in range(settings.KM_N_RUNS):
            start = time.perf_counter()
            model = KMeans(n_clusters=k, init=init, n_init=settings.KM_N_INIT, random_state=seed).fit(X)
            elapsed = time.perf_counter() - start
            rows.append({"init": init, "random_state": seed, "inertia": model.inertia_,
                         "silhouette": _silhouette(X, model.labels_), "n_iter": model.n_iter_,
                         "time_ms": elapsed * 1000})
    runs = pd.DataFrame(rows)
    summary = runs.groupby("init").agg(
        inertia_mean=("inertia", "mean"), inertia_std=("inertia", "std"),
        silhouette_mean=("silhouette", "mean"), n_iter_mean=("n_iter", "mean"),
        time_ms_mean=("time_ms", "mean")).round(4).reset_index()
    return runs, summary


def compare_with_baseline(df, X, k_best):
    baseline = df.apply(lambda r: baseline_label(r), axis=1).to_numpy()
    rows = [{"method": "baseline praguri (3 grupuri)", "groups": len(set(baseline)),
             "silhouette": round(_silhouette(X, baseline), 4), "wcss": round(_wcss(X, baseline), 2)}]
    for k in sorted({3, k_best}):
        labels = KMeans(n_clusters=k, init="k-means++", n_init=10, random_state=settings.SEED).fit_predict(X)
        rows.append({"method": f"K-means++ k={k}", "groups": k,
                     "silhouette": round(_silhouette(X, labels), 4), "wcss": round(_wcss(X, labels), 2)})
    return pd.DataFrame(rows), pd.Series(baseline).value_counts().to_dict()


FEATURE_NAMES_RO = {
    "n_exams": "examene", "n_tests": "teste", "n_projects": "proiecte", "n_admin": "termene administrative",
    "n_extracurricular": "activități extracurriculare", "n_personal": "activități personale",
}


def interpret_clusters(model, scaler):
    """
    Interpretare automată DUPĂ analiza centroizilor (nu impunem etichetele dinainte):
    - nivelul încărcării = totalul sarcinilor din centroid, comparat cu pragurile baseline;
    - tipul dominant = caracteristica de sarcină cu valoarea cea mai mare în centroid.
    Echipa verifică și ajustează manual interpretarea în raport.
    """
    centroids = pd.DataFrame(scaler.inverse_transform(model.cluster_centers_), columns=settings.KM_FEATURES)
    centroids = centroids.round(3) + 0.0       # elimină "-0.0"
    centroids["task_load"] = centroids[TASK_FEATURES].sum(axis=1).round(3)
    labels = {}
    for cluster, row in centroids.iterrows():
        load = row["task_load"]
        if load < 0.5:
            labels[int(cluster)] = "săptămână fără sarcini"
            continue
        level = "redusă" if load < 1.5 else "moderată" if load < 3.5 else "ridicată"
        dominant = FEATURE_NAMES_RO[row[TASK_FEATURES].astype(float).idxmax()]
        labels[int(cluster)] = f"încărcare {level}, dominată de {dominant}"
    centroids["label"] = [labels[i] for i in centroids.index]
    centroids.index.name = "cluster"
    return centroids.sort_values("task_load"), labels


def run_experiments():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    settings.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    df, X, scaler = _load_matrix()

    k_table, elbow_k, silhouette_k = select_k(X)
    write_csv(k_table, OUT_DIR / "k_selection.csv")
    k_best = silhouette_k

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].plot(k_table["k"], k_table["inertia_wcss"], marker="o")
    axes[0].axvline(elbow_k, ls="--", color="grey")
    axes[0].set(title=f"Metoda Elbow (cot la k={elbow_k})", xlabel="k", ylabel="Inertia (WCSS)")
    axes[1].plot(k_table["k"], k_table["silhouette"], marker="o", color="tab:orange")
    axes[1].axvline(silhouette_k, ls="--", color="grey")
    axes[1].set(title=f"Metoda Silhouette (maxim la k={silhouette_k})", xlabel="k", ylabel="Silhouette Score")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "k_selection.png", dpi=150)
    plt.close(fig)

    runs, init_summary = compare_initializations(X, k_best)
    write_csv(runs.round(4), OUT_DIR / "init_runs.csv")
    write_csv(init_summary, OUT_DIR / "init_comparison.csv")

    baseline_table, baseline_counts = compare_with_baseline(df, X, k_best)
    write_csv(baseline_table, OUT_DIR / "baseline_comparison.csv")

    final = KMeans(n_clusters=k_best, init="k-means++", n_init=10, random_state=settings.SEED).fit(X)
    centroids, labels = interpret_clusters(final, scaler)
    write_csv(centroids.reset_index(), OUT_DIR / "centroids.csv")
    sizes = pd.Series(final.labels_).value_counts().sort_index().to_dict()

    joblib.dump({"scaler": scaler, "model": final, "labels": labels, "features": settings.KM_FEATURES,
                 "centroids": centroids}, MODEL_PATH)
    summary = {"k_elbow": elbow_k, "k_silhouette": silhouette_k, "k_final": k_best,
               "cluster_sizes": {int(k): int(v) for k, v in sizes.items()}, "labels": labels,
               "baseline_group_sizes": baseline_counts, "n_observations": len(df),
               "zero_weeks_share": round(float((df[TASK_FEATURES].astype(int).sum(axis=1) == 0).mean()), 4)}
    with open(OUT_DIR / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    get_model.cache_clear()

    print("[KM] selecția lui k:\n" + k_table.to_string(index=False))
    print(f"[KM] Elbow -> k={elbow_k}, Silhouette -> k={silhouette_k}; model final k={k_best}")
    print("[KM] random vs k-means++:\n" + init_summary.to_string(index=False))
    print("[KM] comparație cu baseline:\n" + baseline_table.to_string(index=False))
    print("[KM] centroizi (unități originale):\n" + centroids.to_string())
    return summary


# ---------------------------------------------------------------------------
# Utilizare în aplicație
# ---------------------------------------------------------------------------
@lru_cache(maxsize=1)
def get_model():
    if not MODEL_PATH.exists():
        raise FileNotFoundError("Modelul K-means nu există. Rulează: python run_pipeline.py")
    return joblib.load(MODEL_PATH)


def predict_workload(features: dict) -> dict:
    """Funcția comună din convenție: caracteristici săptămânale -> cluster și interpretare."""
    bundle = get_model()
    row = pd.DataFrame([[features[f] for f in bundle["features"]]], columns=bundle["features"])
    cluster = int(bundle["model"].predict(bundle["scaler"].transform(row))[0])
    return {
        "cluster": cluster,
        "label": bundle["labels"][cluster],
        "baseline_label": baseline_label(features),
        "total_tasks": total_tasks(features),
        "features": features,
    }


if __name__ == "__main__":
    run_experiments()