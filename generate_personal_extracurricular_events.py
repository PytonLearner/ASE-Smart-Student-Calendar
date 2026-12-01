"""
PERSOANA 3 - evenimente personale (150) și extracurriculare (150), sintetice.

VERSIUNE PROVIZORIE: există doar ca pipeline-ul să ruleze cap-coadă și ca
setul SV să conțină toate cele 8 categorii. Persoana 3 o înlocuiește cu
generatorul propriu, păstrând aceleași coloane și prefixele PER_ / EXT_.

Ieșire: data/raw/personal_events.csv, personal_targets.csv,
        extracurricular_events.csv, extracurricular_targets.csv
"""
import random
import sys
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parent.parent))
from config import settings  # noqa: E402
from config.calendar_utils import date_range, read_csv, write_csv  # noqa: E402

FIRST_NAMES = ["Ana", "Mihai", "Ioana", "Andrei", "Elena", "Radu", "Maria", "Vlad", "Irina", "Bogdan"]
TOPICS = ["securitate cibernetică", "inteligență artificială", "dezvoltare web", "analiza datelor",
          "cloud computing", "antreprenoriat", "design de produs", "robotică"]

PERSONAL = {
    "TMP_PER_01": (["Ziua lui {name}", "Aniversare {name}"],
                   ["Petrecere de ziua lui {name}, trebuie cumpărat un cadou.", "Nu uita să îl suni pe {name} de ziua lui."]),
    "TMP_PER_02": (["Plată chirie", "Plata întreținerii"],
                   ["Termen pentru plata chiriei la proprietar.", "Se plătește întreținerea pentru luna curentă."]),
    "TMP_PER_03": (["Plecare acasă", "Drum acasă în weekend"],
                   ["Trenul spre casă, de luat bagajul de dimineață.", "Plec acasă la părinți pentru câteva zile."]),
    "TMP_PER_04": (["Antrenament sală", "Alergare în parc"],
                   ["Antrenament de forță la sală, cu un prieten.", "Alergare de {km} km în parc."]),
    "TMP_PER_05": (["Programare frizer", "Programare la service auto"],
                   ["Programare confirmată, de ajuns cu 10 minute mai devreme.", "Am programare, de verificat adresa."]),
    "TMP_PER_06": (["Cumpărături săptămânale", "Cumpărături pentru cămin"],
                   ["Lista de cumpărături pentru toată săptămâna.", "Cumpărături pentru camera de cămin."]),
    "TMP_PER_07": (["Ieșire cu prietenii", "Cină cu {name}"],
                   ["Ieșire în oraș cu colegii de cameră.", "Cină în oraș cu {name}, rezervare făcută."]),
    "TMP_PER_08": (["Reînnoire abonament transport", "Abonament telefon"],
                   ["Expiră abonamentul de transport, de reînnoit la ghișeu.", "Se reînnoiește abonamentul lunar."]),
}

EXTRACURRICULAR = {
    "TMP_EXT_01": (["Hackathon {topic}", "Hackathon studențesc"],
                   ["Hackathon de 48 de ore pe tema {topic}, echipe de câte 4.", "Competiție de programare în echipă, tema {topic}."]),
    "TMP_EXT_02": (["Workshop {topic}", "Atelier practic de {topic}"],
                   ["Workshop practic despre {topic}, cu înscriere online.", "Atelier pentru studenți despre {topic}."]),
    "TMP_EXT_03": (["Conferință studențească", "Conferința de {topic}"],
                   ["Conferință cu invitați din industrie despre {topic}.", "Prezentări și discuții despre {topic}."]),
    "TMP_EXT_04": (["Voluntariat", "Acțiune de voluntariat"],
                   ["Acțiune de voluntariat organizată de liga studenților.", "Voluntariat la un eveniment caritabil."]),
    "TMP_EXT_05": (["Târg de cariere", "Târg de internship-uri"],
                   ["Târg cu firme care oferă stagii de practică.", "Întâlniri cu angajatori, de pregătit CV-ul."]),
    "TMP_EXT_06": (["Competiție sportivă", "Turneu de fotbal"],
                   ["Turneu sportiv între facultăți.", "Meci în campionatul universitar."]),
    "TMP_EXT_07": (["Întâlnire club {topic}", "Club de lectură"],
                   ["Întâlnirea săptămânală a clubului studențesc.", "Discuție la club despre {topic}."]),
    "TMP_EXT_08": (["Webinar {topic}", "Sesiune online {topic}"],
                   ["Webinar gratuit despre {topic}, link primit pe e-mail.", "Sesiune online cu un specialist în {topic}."]),
}


def _generate(rng, families, n, prefix, category, student_ids, days):
    events, targets = [], []
    sequence = [sorted(families)[i % len(families)] for i in range(n)]
    rng.shuffle(sequence)
    for i, template_id in enumerate(sequence, start=1):
        titles, descriptions = families[template_id]
        values = {"name": rng.choice(FIRST_NAMES), "topic": rng.choice(TOPICS), "km": rng.randint(3, 10)}
        student_id = rng.choice(student_ids)
        event_id = f"{prefix}_{i:04d}"
        events.append({
            "event_id": event_id,
            "title": rng.choice(titles).format(**values),
            "description": rng.choice(descriptions).format(**values),
            "category": category,
            "subject_id": None,
            "date": rng.choice(days).isoformat(),
            "source": "student",
            "created_by": student_id,
            "is_synthetic": True,
            "period_id": None,
            "boundary": None,
            "template_id": template_id,
            "source_ref": None,
        })
        targets.append({"event_id": event_id, "target_type": "student", "target_id": student_id})
    return pd.DataFrame(events), pd.DataFrame(targets)


def generate():
    rng = random.Random(settings.SEED + 3)
    student_ids = read_csv(settings.REFERENCE_DIR / "students.csv")["student_id"].tolist()
    days = list(date_range(settings.CALENDAR_START, settings.CALENDAR_END))

    per_ev, per_tg = _generate(rng, PERSONAL, settings.N_PERSONAL, "PER", "personal", student_ids, days)
    ext_ev, ext_tg = _generate(rng, EXTRACURRICULAR, settings.N_EXTRACURRICULAR, "EXT", "extracurricular",
                               student_ids, days)
    write_csv(per_ev, settings.RAW_DIR / "personal_events.csv")
    write_csv(per_tg, settings.RAW_DIR / "personal_targets.csv")
    write_csv(ext_ev, settings.RAW_DIR / "extracurricular_events.csv")
    write_csv(ext_tg, settings.RAW_DIR / "extracurricular_targets.csv")
    print(f"[persoana 3 - provizoriu] {len(per_ev)} personale, {len(ext_ev)} extracurriculare")


if __name__ == "__main__":
    generate()