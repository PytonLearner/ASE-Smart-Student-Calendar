"""
PERSOANA 2 - centralizarea și curățarea datelor.

Reunește evenimentele tuturor membrilor (data/raw/*_events.csv) și verifică:
identificatorii unici, duplicatele, valorile lipsă, validitatea datelor
calendaristice, a categoriilor, a surselor, existența destinatarilor și
compatibilitatea evenimentelor academice cu perioadele academice.

Decizii:
- înregistrările care încalcă o regulă obligatorie sunt eliminate și raportate;
- valorile lipsă justificate (ex. subject_id la un eveniment personal) NU sunt erori;
- duplicatele exacte (aceleași câmpuri, mai puțin event_id) sunt eliminate.

Ieșire: data/processed/all_events.csv, all_event_targets.csv, cleaning_report.json
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parent.parent))
from config import settings  # noqa: E402
from config.calendar_utils import is_eligible_academic_day, read_csv, to_date, write_csv  # noqa: E402

EVENT_FILES = ["official", "academic", "personal", "extracurricular"]
REQUIRED = ["event_id", "title", "description", "category", "date", "source", "is_synthetic"]
EVENT_COLUMNS = ["event_id", "title", "description", "category", "subject_id", "date", "source",
                 "created_by", "is_synthetic", "period_id", "boundary", "template_id", "source_ref"]


def _valid_date(value):
    try:
        to_date(value)
        return True
    except (TypeError, ValueError):
        return False


def _known_target_ids():
    ref = settings.REFERENCE_DIR
    cohorts = read_csv(ref / "cohorts.csv")
    return {
        "all": {settings.FACULTY},
        "specialization": set(read_csv(ref / "specializations.csv")["specialization_id"]),
        "year": {f"Y{y}" for y in settings.STUDY_YEARS},
        "cohort": set(cohorts["cohort_id"]),
        "series": set(read_csv(ref / "series.csv")["series_id"]),
        "group": set(read_csv(ref / "groups.csv")["group_id"]),
        "student": set(read_csv(ref / "students.csv")["student_id"]),
    }


def _academic_period_issue(row, subjects):
    """Verifică regulile generatorului persoanei 2 pentru teste, examene, proiecte."""
    if row["source"] != "teacher" or row["category"] not in ("test", "examen", "proiect"):
        return None
    day = to_date(row["date"])
    subject = subjects.get(row["subject_id"])
    if subject is None:
        return "disciplină inexistentă"
    if not is_eligible_academic_day(day):
        return "zi neeligibilă (duminică sau zi liberă)"
    semester, year = int(subject["semester"]), int(subject["year"])
    if row["category"] == "examen":
        start, end = settings.EXAM_SESSIONS[(semester, year)]
        if not start <= day <= end:
            return "examen în afara sesiunii"
        if subject["assessment_type"] != "examen":
            return "examen la disciplină cu verificare"
    else:
        if not any(s <= day <= e for s, e in settings.TEACHING_PERIODS[semester]):
            return f"{row['category']} în afara perioadei didactice"
    return None


def merge_and_clean():
    report = {"input": {}, "removed": {}, "warnings": {}}
    frames, target_frames = [], []
    for name in EVENT_FILES:
        ev_path = settings.RAW_DIR / f"{name}_events.csv"
        tg_path = settings.RAW_DIR / f"{name}_targets.csv"
        if not ev_path.exists():
            report["warnings"][name] = "fișier lipsă, sărit"
            continue
        ev, tg = read_csv(ev_path), read_csv(tg_path)
        report["input"][name] = {"events": len(ev), "targets": len(tg)}
        frames.append(ev.reindex(columns=EVENT_COLUMNS))
        target_frames.append(tg)

    events = pd.concat(frames, ignore_index=True)
    targets = pd.concat(target_frames, ignore_index=True)
    n_start = len(events)

    def drop(mask, reason):
        nonlocal events
        ids = events.loc[mask, "event_id"].tolist()
        if ids:
            report["removed"][reason] = {"count": len(ids), "examples": ids[:5]}
        events = events.loc[~mask].copy()

    # 1. identificatori unici
    drop(events["event_id"].duplicated(keep="first"), "event_id duplicat")
    # 2. valori lipsă în câmpurile obligatorii
    drop(events[REQUIRED].isna().any(axis=1), "câmp obligatoriu lipsă")
    # 3. date calendaristice valide
    drop(~events["date"].apply(_valid_date), "dată invalidă")
    # 4. categorii și surse valide
    drop(~events["category"].isin(settings.CATEGORIES), "categorie invalidă")
    drop(~events["source"].isin(settings.SOURCES), "sursă invalidă")
    drop(events["boundary"].notna() & ~events["boundary"].isin(settings.BOUNDARIES), "boundary invalid")
    # 5. duplicate de conținut
    content_cols = [c for c in EVENT_COLUMNS if c != "event_id"]
    drop(events.duplicated(subset=content_cols, keep="first"), "duplicat de conținut")

    # 6. destinatari: tip permis, identificator existent, eveniment existent
    known = _known_target_ids()
    valid_type = targets["target_type"].isin(settings.TARGET_TYPES)
    valid_id = targets.apply(lambda r: r["target_id"] in known.get(r["target_type"], set()), axis=1)
    bad_targets = targets[~(valid_type & valid_id)]
    if len(bad_targets):
        report["removed"]["destinatar invalid"] = {"count": len(bad_targets),
                                                   "examples": bad_targets["event_id"].head(5).tolist()}
    targets = targets[valid_type & valid_id]
    targets = targets[targets["event_id"].isin(events["event_id"])].drop_duplicates()
    drop(~events["event_id"].isin(targets["event_id"]), "eveniment fără destinatar")

    # 7. compatibilitatea evenimentelor academice cu perioadele academice
    subjects = read_csv(settings.REFERENCE_DIR / "subjects.csv").merge(
        read_csv(settings.REFERENCE_DIR / "cohorts.csv")[["cohort_id", "year"]], on="cohort_id")
    subjects = subjects.set_index("subject_id").to_dict("index")
    issues = events.apply(lambda r: _academic_period_issue(r, subjects), axis=1)
    for reason in issues.dropna().unique():
        drop(issues.reindex(events.index) == reason, f"incompatibil cu perioada: {reason}")

    # 8. valori lipsă justificate - doar raportate
    report["justified_missing"] = {
        "subject_id lipsă (evenimente fără disciplină)": int(events["subject_id"].isna().sum()),
        "period_id lipsă (evenimente care nu marchează o perioadă)": int(events["period_id"].isna().sum()),
    }

    events = events.sort_values(["date", "event_id"]).reset_index(drop=True)
    targets = targets[targets["event_id"].isin(events["event_id"])].reset_index(drop=True)

    report["output"] = {
        "events": len(events),
        "targets": len(targets),
        "removed_total": n_start - len(events),
        "by_category": events["category"].value_counts().to_dict(),
        "by_source": events["source"].value_counts().to_dict(),
        "synthetic": int((events["is_synthetic"] == "True").sum()),
        "official": int((events["is_synthetic"] == "False").sum()),
    }

    write_csv(events, settings.PROCESSED_DIR / "all_events.csv")
    write_csv(targets, settings.PROCESSED_DIR / "all_event_targets.csv")
    with open(settings.PROCESSED_DIR / "cleaning_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"[curățare] {n_start} -> {len(events)} evenimente, {len(targets)} destinatari, "
          f"eliminate: {report['removed'] or 'niciuna'}")
    return events, targets


if __name__ == "__main__":
    merge_and_clean()