"""Verificări pentru structura academică, generatorul persoanei 2 și seturile ML."""
from config import settings
from config.calendar_utils import is_eligible_academic_day, read_csv, to_date
from scripts import generate_academic_events


def test_structura_academica():
    ref = settings.REFERENCE_DIR
    assert len(read_csv(ref / "students.csv")) == 156
    assert len(read_csv(ref / "teachers.csv")) == 30
    assert len(read_csv(ref / "series.csv")) == 26
    assert len(read_csv(ref / "groups.csv")) == 52


def test_numar_evenimente_academice():
    events = read_csv(settings.RAW_DIR / "academic_events.csv")
    counts = events["category"].value_counts().to_dict()
    assert counts == {"proiect": 250, "test": 125, "examen": 125}
    assert events["event_id"].is_unique
    assert set(events["source"]) == {"teacher"}


def test_reguli_generator():
    events = read_csv(settings.RAW_DIR / "academic_events.csv")
    subjects = read_csv(settings.REFERENCE_DIR / "subjects.csv").merge(
        read_csv(settings.REFERENCE_DIR / "cohorts.csv")[["cohort_id", "year"]], on="cohort_id"
    ).set_index("subject_id")
    for e in events.to_dict("records"):
        day = to_date(e["date"])
        subject = subjects.loc[e["subject_id"]]
        semester, year = int(subject["semester"]), int(subject["year"])
        assert is_eligible_academic_day(day), e
        if e["category"] == "examen":
            start, end = settings.EXAM_SESSIONS[(semester, year)]
            assert start <= day <= end, e
            assert subject["assessment_type"] == "examen", e
        else:
            assert any(s <= day <= f for s, f in settings.TEACHING_PERIODS[semester]), e


def test_destinatari_compatibili_cu_disciplina():
    events = read_csv(settings.RAW_DIR / "academic_events.csv").set_index("event_id")
    targets = read_csv(settings.RAW_DIR / "academic_targets.csv")
    subjects = read_csv(settings.REFERENCE_DIR / "subjects.csv").set_index("subject_id")
    assert set(targets["target_type"]) <= {"group", "series"}
    for t in targets.to_dict("records"):
        cohort = subjects.loc[events.loc[t["event_id"], "subject_id"], "cohort_id"]
        assert t["target_id"].startswith(("SR_" + cohort + "_", "GR_" + cohort + "_")), t


def test_generator_reproductibil():
    first = generate_academic_events.generate()
    second = generate_academic_events.generate()
    assert first.equals(second)


def test_fara_familii_in_ambele_seturi():
    df = read_csv(settings.PROCESSED_DIR / "classification_dataset.csv")
    train = set(df.loc[df["split"] == "train", "split_group"])
    test = set(df.loc[df["split"] == "test", "split_group"])
    assert not train & test
    assert set(df.loc[df["split"] == "test", "category"]) == set(settings.CATEGORIES)


def test_set_km_complet():
    df = read_csv(settings.PROCESSED_DIR / "clustering_dataset.csv")
    assert len(df) == 156 * df["week_id"].nunique()
    assert not df[settings.KM_FEATURES].isna().any().any()