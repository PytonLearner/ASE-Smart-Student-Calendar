"""
TOATĂ ECHIPA - dicționarul de date (data/processed/data_dictionary.csv).

Coloane: table, variable, description, type, unit, allowed_values, source, collected_or_generated.
Fiecare membru completează/ajustează rândurile tabelelor de care răspunde.
"""
import sys
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parent.parent))
from config import settings  # noqa: E402
from config.calendar_utils import write_csv  # noqa: E402

TODAY = date.today().isoformat()
SYN = "sintetic (generator propriu, seed 42)"
OFF = settings.SOURCE_REF_CALENDAR
CAT = ", ".join(settings.CATEGORIES)

ROWS = [
    # table, variable, description, type, unit, allowed, source
    ("events", "event_id", "Identificator unic al evenimentului", "String", "-",
     "OFF_/ACA_/PER_/EXT_ + 4 cifre", "toate"),
    ("events", "title", "Titlul evenimentului", "String", "-", "text liber, cu diacritice", "toate"),
    ("events", "description", "Descrierea evenimentului", "String", "-", "text liber, cu diacritice", "toate"),
    ("events", "category", "Categoria reală (variabila y la SV)", "String", "-", CAT, "toate"),
    ("events", "subject_id", "Disciplina asociată, dacă este cazul", "String", "-", "subjects.subject_id sau gol",
     "academic"),
    ("events", "date", "Data unică a evenimentului (fără ore, fără durate)", "Date", "zi", "YYYY-MM-DD", "toate"),
    ("events", "source", "Tipul sursei", "String", "-", ", ".join(settings.SOURCES), "toate"),
    ("events", "created_by", "Utilizatorul care a creat evenimentul", "String", "-",
     "TE_NNNN, ST_NNNN, ADMIN", "toate"),
    ("events", "is_synthetic", "Înregistrare sintetică sau oficială", "Boolean", "-", "True, False", "toate"),
    ("events", "period_id", "Leagă începutul și sfârșitul unei perioade", "String", "-", "PR_COD sau gol", "oficial"),
    ("events", "boundary", "Marchează începutul sau sfârșitul perioadei", "String", "-", "start, end, gol", "oficial"),
    ("events", "template_id", "Familia de șabloane textuale (anti data leakage, NU e variabilă de intrare)",
     "String", "-", "TMP_CATEGORIE_NR sau gol", "sintetic"),
    ("events", "source_ref", "Documentul oficial de proveniență", "String", "-", "text sau gol", "oficial"),
    ("event_targets", "event_id", "Evenimentul", "String", "-", "events.event_id", "toate"),
    ("event_targets", "target_type", "Tipul destinatarului", "String", "-", ", ".join(settings.TARGET_TYPES), "toate"),
    ("event_targets", "target_id", "Identificatorul destinatarului", "String", "-",
     "CSIE, COD, Y1-Y3, COD_AN, SR_..., GR_..., ST_NNNN", "toate"),
    ("specializations", "specialization_id", "Codul intern al specializării", "String", "-",
     ", ".join(settings.SPECIALIZATIONS), "oferta educațională ASE"),
    ("specializations", "name", "Denumirea specializării", "String", "-", "text", "oferta educațională ASE"),
    ("cohorts", "cohort_id", "Combinația specializare-an", "String", "-", "COD_AN, ex. IA_1", SYN),
    ("cohorts", "year", "Anul de studiu", "Integer", "an", "1, 2, 3", SYN),
    ("series", "series_id", "Seria (sintetică)", "String", "-", "SR_COD_AN_SERIE", SYN),
    ("groups", "group_id", "Grupa (sintetică)", "String", "-", "GR_COD_AN_SERIE_NR", SYN),
    ("students", "student_id", "Profil sintetic de student (fără date personale)", "String", "-", "ST_NNNN", SYN),
    ("teachers", "teacher_id", "Profil sintetic de cadru didactic", "String", "-", "TE_NNNN", SYN),
    ("subjects", "subject_id", "Disciplina", "String", "-", "SUB_COD_AN_SEM_NR", "catalog de simulare / HS 141/2025 (IA)"),
    ("subjects", "semester", "Semestrul", "Integer", "semestru", "1, 2", "catalog de simulare"),
    ("subjects", "assessment_type", "Forma de evaluare finală", "String", "-", "examen, verificare",
     "decizie de simulare"),
    ("classification_dataset", "split_group", "Familia folosită la împărțirea train/test", "String", "-",
     "template_id, period_id sau event_id", "derivat"),
    ("classification_dataset", "split", "Setul din care face parte exemplul", "String", "-", "train, test", "derivat"),
    ("clustering_dataset", "student_id", "Studentul (NU e variabilă de clusterizare)", "String", "-", "ST_NNNN", "derivat"),
    ("clustering_dataset", "week_id", "Data zilei de luni a săptămânii (NU e variabilă de clusterizare)",
     "Date", "săptămână", "YYYY-MM-DD", "derivat"),
    ("clustering_dataset", "n_exams", "Examene în săptămână", "Integer", "evenimente", ">= 0", "derivat"),
    ("clustering_dataset", "n_tests", "Teste în săptămână", "Integer", "evenimente", ">= 0", "derivat"),
    ("clustering_dataset", "n_projects", "Termene de proiect în săptămână", "Integer", "evenimente", ">= 0", "derivat"),
    ("clustering_dataset", "n_admin", "Termene administrative în săptămână", "Integer", "evenimente", ">= 0", "derivat"),
    ("clustering_dataset", "n_extracurricular", "Activități extracurriculare", "Integer", "evenimente", ">= 0", "derivat"),
    ("clustering_dataset", "n_personal", "Activități personale", "Integer", "evenimente", ">= 0", "derivat"),
    ("clustering_dataset", "n_days_with_events", "Zile cu cel puțin o sarcină", "Integer", "zile", "0-7", "derivat"),
    ("clustering_dataset", "max_events_per_day", "Numărul maxim de sarcini într-o zi", "Integer", "evenimente",
     ">= 0", "derivat"),
]


def build():
    df = pd.DataFrame(ROWS, columns=["table", "variable", "description", "type", "unit", "allowed_values", "source"])
    df["collected_or_generated"] = TODAY
    df.loc[df["source"] == "oficial", "source"] = OFF
    write_csv(df, settings.PROCESSED_DIR / "data_dictionary.csv")
    print(f"[dicționar] {len(df)} variabile documentate")


if __name__ == "__main__":
    build()