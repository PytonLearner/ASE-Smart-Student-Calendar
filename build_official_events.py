"""
PERSOANA 1 - evenimentele oficiale ASE 2026-2027.

Sursa: Hotărârea Senatului ASE nr. 90/24.06.2026 (graficul activităților),
transcrisă în config/settings.py (ACADEMIC_PERIODS și HOLIDAYS).

Reguli:
- fiecare perioadă devine două evenimente (start și end), legate prin period_id;
- o perioadă de o singură zi (festivitatea) devine un singur eveniment;
- zilele libere devin evenimente de o zi, categoria "vacanta";
- destinatarii: "all" (CSIE) când perioada e comună tuturor anilor, altfel "year".

Ieșire: data/raw/official_events.csv și data/raw/official_targets.csv
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parent.parent))
from config import settings  # noqa: E402
from config.calendar_utils import write_csv  # noqa: E402

START_WORDS = {
    "vacanta": "Începe", "sesiune": "Începe", "administrativ": "Începe", "examen": "Începe",
}


def _lower_first(text):
    return text[0].lower() + text[1:]


def _targets_for(years):
    if sorted(years) == settings.STUDY_YEARS:
        return [("all", settings.FACULTY)]
    return [("year", f"Y{y}") for y in years]


def _years_text(years):
    if sorted(years) == settings.STUDY_YEARS:
        return "toți anii de studiu"
    roman = {1: "I", 2: "II", 3: "III"}
    return "anul " + " și ".join(roman[y] for y in years)


def build():
    events, targets = [], []
    counter = 1

    def add(title, description, category, day, period_id, boundary, years):
        nonlocal counter
        event_id = f"OFF_{counter:04d}"
        counter += 1
        events.append({
            "event_id": event_id,
            "title": title,
            "description": description,
            "category": category,
            "subject_id": None,
            "date": day.isoformat(),
            "source": "official",
            "created_by": "ADMIN",
            "is_synthetic": False,
            "period_id": period_id,
            "boundary": boundary,
            "template_id": None,
            "source_ref": settings.SOURCE_REF_CALENDAR,
        })
        for target_type, target_id in _targets_for(years):
            targets.append({"event_id": event_id, "target_type": target_type, "target_id": target_id})

    for p in settings.ACADEMIC_PERIODS:
        name, years = p["name"], p["years"]
        if p["start"] == p["end"]:
            add(name, f"{name} pentru {_years_text(years)}, conform graficului activităților ASE.",
                p["category"], p["start"], p["period_id"], None, years)
            continue
        add(f"Început: {name}",
            f"{START_WORDS[p['category']]} {_lower_first(name)} pentru {_years_text(years)}. "
            f"Perioada se încheie pe {p['end'].strftime('%d.%m.%Y')}.",
            p["category"], p["start"], p["period_id"], "start", years)
        add(f"Sfârșit: {name}",
            f"Ultima zi din {_lower_first(name)} pentru {_years_text(years)}. "
            f"Perioada a început pe {p['start'].strftime('%d.%m.%Y')}.",
            p["category"], p["end"], p["period_id"], "end", years)

    for day, name in sorted(settings.HOLIDAYS.items()):
        add(f"Zi liberă: {name}",
            f"{name} este zi liberă conform graficului didactic. Nu se desfășoară activități didactice.",
            "vacanta", day, None, None, settings.STUDY_YEARS)

    write_csv(pd.DataFrame(events), settings.RAW_DIR / "official_events.csv")
    write_csv(pd.DataFrame(targets), settings.RAW_DIR / "official_targets.csv")
    print(f"[oficial] {len(events)} evenimente oficiale, {len(targets)} destinatari")
    return events, targets


if __name__ == "__main__":
    build()