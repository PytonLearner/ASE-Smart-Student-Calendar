"""
PERSOANA 2 - pregătirea seturilor pentru SV și KM.

classification_dataset.csv
    event_id, title, description, category, source, split_group, split
    - split_group = familia de șabloane (template_id) sau perioada oficială;
      descrierile din aceeași familie ajung TOATE fie la antrenare, fie la testare;
    - împărțirea 80/20 se face pe familii, separat pentru fiecare categorie,
      ca fiecare categorie să apară și la testare.

clustering_dataset.csv
    student_id, week_id + cele 8 caracteristici KM
    - evenimentele relevante vin din KG (get_student_events);
    - includem și săptămânile fără evenimente, cu valori zero.
"""
import random
import sys
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parent.parent))
from ai_models.clustering import get_weekly_features  # noqa: E402
from ai_models.knowledge_graph import KnowledgeGraph, load_events  # noqa: E402
from config import settings  # noqa: E402
from config.calendar_utils import all_week_mondays, read_csv, write_csv  # noqa: E402


def group_aware_split(df: pd.DataFrame, test_size=settings.TEST_SIZE, seed=settings.SEED) -> pd.Series:
    """Pentru fiecare categorie: alegem familii întregi pentru test până la ~20% din exemple."""
    rng = random.Random(seed)
    split = pd.Series("train", index=df.index)
    for category, part in df.groupby("category"):
        families = sorted(part["split_group"].unique())
        if len(families) < 2:
            print(f"  ! categoria '{category}' are o singură familie; rămâne doar la antrenare")
            continue
        rng.shuffle(families)
        sizes = part["split_group"].value_counts()
        target, taken = test_size * len(part), 0
        for family in families[:-1]:          # cel puțin o familie rămâne la antrenare
            size = int(sizes[family])
            # adăugăm familia doar dacă ne apropie de 20% (prima familie intră mereu)
            if taken == 0 or abs(taken + size - target) < abs(taken - target):
                split.loc[part.index[part["split_group"] == family]] = "test"
                taken += size
    return split


def build_classification_dataset():
    events = read_csv(settings.PROCESSED_DIR / "all_events.csv")
    df = events[["event_id", "title", "description", "category", "source", "template_id", "period_id"]].copy()
    df["split_group"] = df["template_id"].fillna(df["period_id"]).fillna(df["event_id"])
    df["split"] = group_aware_split(df)
    df = df.drop(columns=["template_id", "period_id"])
    write_csv(df, settings.PROCESSED_DIR / "classification_dataset.csv")

    counts = df["category"].value_counts()
    small = counts[counts < settings.MIN_EXAMPLES_PER_CATEGORY]
    print(f"[SV] {len(df)} exemple; test = {(df['split'] == 'test').mean():.1%}; "
          f"distribuție: {counts.to_dict()}")
    if len(small):
        print(f"  ! categorii cu sub {settings.MIN_EXAMPLES_PER_CATEGORY} exemple: {small.to_dict()} "
              f"-> echipa decide dacă le completăm cu date sintetice suplimentare")
    leak = set(df.loc[df["split"] == "train", "split_group"]) & set(df.loc[df["split"] == "test", "split_group"])
    assert not leak, f"Familii prezente în ambele seturi: {leak}"
    return df


def build_clustering_dataset():
    kg = KnowledgeGraph(*load_events(include_app_events=False))
    students = read_csv(settings.REFERENCE_DIR / "students.csv")["student_id"].tolist()
    weeks = all_week_mondays()
    rows = []
    for student_id in students:
        events = kg.get_student_events(student_id)
        for monday in weeks:
            rows.append({"student_id": student_id, "week_id": monday.isoformat(),
                         **get_weekly_features(events, monday)})
    df = pd.DataFrame(rows)
    write_csv(df, settings.PROCESSED_DIR / "clustering_dataset.csv")
    zero_share = (df[settings.KM_FEATURES[:6]].sum(axis=1) == 0).mean()
    print(f"[KM] {len(df)} observații ({len(students)} studenți x {len(weeks)} săptămâni); "
          f"săptămâni fără sarcini: {zero_share:.1%}")
    return df


if __name__ == "__main__":
    build_classification_dataset()
    build_clustering_dataset()