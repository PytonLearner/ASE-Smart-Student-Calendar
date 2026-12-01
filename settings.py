"""
Constantele comune ale proiectului Smart Academic Calendar - CSIE.

Toate modulele citesc valorile de aici, ca să nu definim aceleași informații
în trei locuri diferite (convenția tehnică v1.0, secțiunea 11).
"""
from datetime import date
from pathlib import Path

# ---------------------------------------------------------------------------
# 1. Anul universitar
# ---------------------------------------------------------------------------
ACADEMIC_YEAR = "2026-2027"
FACULTY = "CSIE"
STUDY_CYCLE = "Licență"
STUDY_FORM = "IF"
STUDY_YEARS = [1, 2, 3]
APP_LANGUAGE = "ro"
TIMEZONE = "Europe/Bucharest"
SEED = 42

# ---------------------------------------------------------------------------
# Căi
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
REFERENCE_DIR = DATA_DIR / "reference"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
MODELS_DIR = PROCESSED_DIR / "models"
APP_DATA_DIR = DATA_DIR / "app"
DOCS_DIR = BASE_DIR / "docs"
FIGURES_DIR = DOCS_DIR / "figures"
RESULTS_DIR = DOCS_DIR / "results"

# ---------------------------------------------------------------------------
# Valori tehnice permise (fără diacritice; interfața afișează varianta corectă)
# ---------------------------------------------------------------------------
CATEGORIES = [
    "test",
    "examen",
    "proiect",
    "administrativ",
    "vacanta",
    "sesiune",
    "personal",
    "extracurricular",
]

CATEGORY_LABELS = {
    "test": "Test",
    "examen": "Examen",
    "proiect": "Proiect",
    "administrativ": "Administrativ",
    "vacanta": "Vacanță",
    "sesiune": "Sesiune",
    "personal": "Personal",
    "extracurricular": "Extracurricular",
}

SOURCES = ["official", "teacher", "student"]

TARGET_TYPES = ["all", "specialization", "year", "cohort", "series", "group", "student"]

BOUNDARIES = ["start", "end"]

# ---------------------------------------------------------------------------
# 2. Perioadele oficiale (Hotărârea Senatului ASE nr. 90/24.06.2026)
# Intervalele servesc la generarea și validarea datelor. În calendar fiecare
# eveniment are o singură dată; începutul și sfârșitul sunt două înregistrări.
# ---------------------------------------------------------------------------
SOURCE_REF_CALENDAR = "HS ASE nr. 90/24.06.2026 - Graficul activităților 2026-2027"

ACADEMIC_PERIODS = [
    # period_id, denumire, categorie, start, end, ani, semestru
    {"period_id": "PR_FRESHMAN_WEEK", "name": "Săptămâna bobocului", "category": "administrativ",
     "start": date(2026, 9, 21), "end": date(2026, 9, 24), "years": [1, 2, 3], "semester": 1},
    {"period_id": "PR_OPENING", "name": "Festivitatea de deschidere", "category": "administrativ",
     "start": date(2026, 9, 25), "end": date(2026, 9, 25), "years": [1, 2, 3], "semester": 1},
    {"period_id": "PR_TEACH_S1_A", "name": "Activitate didactică (semestrul I, partea 1)", "category": "administrativ",
     "start": date(2026, 9, 28), "end": date(2026, 12, 19), "years": [1, 2, 3], "semester": 1},
    {"period_id": "PR_WINTER", "name": "Vacanța de iarnă", "category": "vacanta",
     "start": date(2026, 12, 21), "end": date(2027, 1, 10), "years": [1, 2, 3], "semester": 1},
    {"period_id": "PR_TEACH_S1_B", "name": "Activitate didactică (semestrul I, partea 2)", "category": "administrativ",
     "start": date(2027, 1, 11), "end": date(2027, 1, 23), "years": [1, 2, 3], "semester": 1},
    {"period_id": "PR_WINTER_SESSION", "name": "Sesiunea de iarnă", "category": "sesiune",
     "start": date(2027, 1, 25), "end": date(2027, 2, 13), "years": [1, 2, 3], "semester": 1},
    {"period_id": "PR_INTERSEM", "name": "Vacanța intersemestrială", "category": "vacanta",
     "start": date(2027, 2, 15), "end": date(2027, 2, 21), "years": [1, 2, 3], "semester": 1},
    {"period_id": "PR_TEACH_S2_A", "name": "Activitate didactică (semestrul II, partea 1)", "category": "administrativ",
     "start": date(2027, 2, 22), "end": date(2027, 4, 24), "years": [1, 2, 3], "semester": 2},
    {"period_id": "PR_EASTER", "name": "Vacanța de Paști și Vinerea Mare", "category": "vacanta",
     "start": date(2027, 4, 26), "end": date(2027, 4, 30), "years": [1, 2, 3], "semester": 2},
    {"period_id": "PR_TEACH_S2_B", "name": "Activitate didactică (semestrul II, partea 2)", "category": "administrativ",
     "start": date(2027, 5, 3), "end": date(2027, 6, 5), "years": [1, 2, 3], "semester": 2},
    {"period_id": "PR_SUMMER_SESSION_12", "name": "Sesiunea de vară (anii I și II)", "category": "sesiune",
     "start": date(2027, 6, 7), "end": date(2027, 6, 26), "years": [1, 2], "semester": 2},
    {"period_id": "PR_SUMMER_SESSION_3", "name": "Sesiunea de vară (anul III)", "category": "sesiune",
     "start": date(2027, 6, 7), "end": date(2027, 6, 19), "years": [3], "semester": 2},
    {"period_id": "PR_RESCHED_1_3", "name": "Prima sesiune de reprogramare (anul III)", "category": "sesiune",
     "start": date(2027, 6, 22), "end": date(2027, 6, 30), "years": [3], "semester": 2},
    {"period_id": "PR_RESCHED_12", "name": "Sesiunea de reprogramare (anii I și II)", "category": "sesiune",
     "start": date(2027, 7, 5), "end": date(2027, 7, 11), "years": [1, 2], "semester": 2},
    {"period_id": "PR_RESCHED_2_3", "name": "A doua sesiune de reprogramare (anul III)", "category": "sesiune",
     "start": date(2027, 7, 5), "end": date(2027, 7, 9), "years": [3], "semester": 2},
    {"period_id": "PR_LICENTA", "name": "Susținerea examenului de licență", "category": "examen",
     "start": date(2027, 7, 14), "end": date(2027, 7, 16), "years": [3], "semester": 2},
    {"period_id": "PR_SUMMER", "name": "Vacanța de vară (anii I și II)", "category": "vacanta",
     "start": date(2027, 7, 12), "end": date(2027, 9, 24), "years": [1, 2], "semester": 2},
]

# Zilele libere menționate în graficul didactic (nu e lista exhaustivă a sărbătorilor legale)
HOLIDAYS = {
    date(2026, 11, 30): "Sfântul Andrei",
    date(2026, 12, 1): "Ziua Națională",
    date(2027, 1, 6): "Boboteaza",
    date(2027, 1, 7): "Sfântul Ioan",
    date(2027, 1, 24): "Unirea Principatelor Române",
    date(2027, 4, 30): "Vinerea Mare",
    date(2027, 5, 3): "A doua zi de Paști",
    date(2027, 5, 4): "A treia zi de Paști",
    date(2027, 6, 1): "Ziua Copilului",
    date(2027, 6, 21): "A doua zi de Rusalii",
}

# Perioadele didactice pe semestre (folosite de generatorul persoanei 2)
TEACHING_PERIODS = {
    1: [(date(2026, 9, 28), date(2026, 12, 19)), (date(2027, 1, 11), date(2027, 1, 23))],
    2: [(date(2027, 2, 22), date(2027, 4, 24)), (date(2027, 5, 3), date(2027, 6, 5))],
}

# Sesiunile ordinare, pe semestru și an de studiu
EXAM_SESSIONS = {
    (1, 1): (date(2027, 1, 25), date(2027, 2, 13)),
    (1, 2): (date(2027, 1, 25), date(2027, 2, 13)),
    (1, 3): (date(2027, 1, 25), date(2027, 2, 13)),
    (2, 1): (date(2027, 6, 7), date(2027, 6, 26)),
    (2, 2): (date(2027, 6, 7), date(2027, 6, 26)),
    (2, 3): (date(2027, 6, 7), date(2027, 6, 19)),
}

# Zilele eligibile pentru activități academice: luni (0) - sâmbătă (5)
ELIGIBLE_WEEKDAYS = {0, 1, 2, 3, 4, 5}

# Intervalul calendarului simulat (săptămâni luni-duminică)
CALENDAR_START = date(2026, 9, 21)   # luni, săptămâna bobocului
CALENDAR_END = date(2027, 7, 18)     # duminică, după licență

# ---------------------------------------------------------------------------
# 3. Specializări, serii, grupe
# ---------------------------------------------------------------------------
SPECIALIZATIONS = {
    "CE": {"name": "Cibernetică economică", "years": [1, 2, 3]},
    "IE": {"name": "Informatică economică", "years": [1, 2, 3]},
    "IEE": {"name": "Informatică economică în limba engleză", "years": [1, 2, 3]},
    "SDS": {"name": "Statistică economică și Data Science", "years": [1, 2]},
    "SPE": {"name": "Statistică și previziune economică", "years": [3]},
    "IA": {"name": "Inteligență artificială aplicată în economie și afaceri", "years": [1]},
}

SERIES_LETTERS = ["A", "B"]
GROUPS_PER_SERIES = 2
STUDENTS_PER_GROUP = 3
N_TEACHERS = 30

# ---------------------------------------------------------------------------
# 4. Numărul evenimentelor sintetice
# ---------------------------------------------------------------------------
N_TESTS = 125
N_EXAMS = 125
N_PROJECTS = 250
N_PERSONAL = 150
N_EXTRACURRICULAR = 150

# ---------------------------------------------------------------------------
# 5. Catalogul de discipline (catalog de simulare; doar IA e din planul aprobat
# prin HS nr. 141/30.07.2025)
# ---------------------------------------------------------------------------
SUBJECT_CATALOG = {
    ("IE", 1): {1: ["Programarea calculatoarelor", "Microeconomie", "Algebră liniară", "Statistică"],
                2: ["Structuri de date", "Macroeconomie", "Analiză matematică", "Contabilitate"]},
    ("IE", 2): {1: ["Programare orientată pe obiecte", "Baze de date", "Probabilități", "Econometrie"],
                2: ["Programare web", "Sisteme de operare", "Rețele de calculatoare", "Cercetări operaționale"]},
    ("IE", 3): {1: ["Inteligență artificială", "Inginerie software", "Sisteme informatice", "Programare avansată"],
                2: ["Data mining", "Securitate informatică", "Aplicații mobile", "Proiect software"]},

    ("CE", 1): {1: ["Microeconomie", "Algebră liniară", "Statistică", "Programare"],
                2: ["Macroeconomie", "Analiză matematică", "Probabilități", "Contabilitate"]},
    ("CE", 2): {1: ["Cibernetică economică", "Econometrie", "Cercetări operaționale", "Baze de date"],
                2: ["Teoria jocurilor", "Optimizare", "Modelare economică", "Finanțe"]},
    ("CE", 3): {1: ["Sisteme dinamice", "Simulare economică", "Analiza riscului", "Data mining"],
                2: ["Modelare decizională", "Inteligență artificială", "Prognoză economică", "Economie computațională"]},

    ("SDS", 1): {1: ["Statistică", "Algebră liniară", "Economie", "Programare"],
                 2: ["Probabilități", "Analiză matematică", "Contabilitate", "Statistică matematică"]},
    ("SDS", 2): {1: ["Statistică inferențială", "Econometrie", "Baze de date", "Analiza datelor"],
                 2: ["Analiză multidimensională", "Serii de timp", "Vizualizarea datelor", "Data mining"]},

    ("SPE", 3): {1: ["Prognoză economică", "Statistică multivariată", "Econometrie", "Analiza seriilor de timp"],
                 2: ["Statistică economică", "Analiza riscului", "Metode de previziune", "Modelare statistică"]},

    ("IA", 1): {1: ["Economie", "Matematici fundamentale pentru IA I", "Statistică",
                    "Fundamentele Inteligenței Artificiale", "Cercetări operaționale pentru IA",
                    "Programarea calculatoarelor", "Bazele contabilității", "Limba străină",
                    "Educație fizică și sport"],
                2: ["Matematici fundamentale pentru IA II", "Statistică inferențială",
                    "Structuri de date și algoritmi", "Aplicații ale inteligenței artificiale",
                    "Cibernetica Inteligenței Artificiale în Economie", "Management", "Finanțe",
                    "Educație fizică și sport"]},
}

# IEE folosește catalogul IE, cu denumirile traduse în engleză
IE_TO_ENGLISH = {
    "Programarea calculatoarelor": "Computer Programming",
    "Microeconomie": "Microeconomics",
    "Algebră liniară": "Linear Algebra",
    "Statistică": "Statistics",
    "Structuri de date": "Data Structures",
    "Macroeconomie": "Macroeconomics",
    "Analiză matematică": "Mathematical Analysis",
    "Contabilitate": "Accounting",
    "Programare orientată pe obiecte": "Object-Oriented Programming",
    "Baze de date": "Databases",
    "Probabilități": "Probability Theory",
    "Econometrie": "Econometrics",
    "Programare web": "Web Programming",
    "Sisteme de operare": "Operating Systems",
    "Rețele de calculatoare": "Computer Networks",
    "Cercetări operaționale": "Operations Research",
    "Inteligență artificială": "Artificial Intelligence",
    "Inginerie software": "Software Engineering",
    "Sisteme informatice": "Information Systems",
    "Programare avansată": "Advanced Programming",
    "Data mining": "Data Mining",
    "Securitate informatică": "Information Security",
    "Aplicații mobile": "Mobile Applications",
    "Proiect software": "Software Project",
}
for _year in (1, 2, 3):
    SUBJECT_CATALOG[("IEE", _year)] = {
        sem: [IE_TO_ENGLISH[s] for s in subjects]
        for sem, subjects in SUBJECT_CATALOG[("IE", _year)].items()
    }

# Decizie de simulare: aceste discipline se finalizează prin verificare, nu examen
VERIFICATION_SUBJECTS = {"Limba străină", "Educație fizică și sport", "Proiect software", "Software Project"}

# Discipline pentru care nu generăm teste sau proiecte
NO_EVENT_SUBJECTS = {"Educație fizică și sport"}

# ---------------------------------------------------------------------------
# Notificări (secțiunea 1 din decizii)
# ---------------------------------------------------------------------------
NOTIFICATION_DAYS_BEFORE = [7, 1]
NOTIFICATION_CHANNELS = ["platform", "email"]

# ---------------------------------------------------------------------------
# SV - clasificare supervizată
# ---------------------------------------------------------------------------
TEST_SIZE = 0.20
CV_FOLDS = 5
MIN_EXAMPLES_PER_CATEGORY = 30   # sub acest prag semnalăm categoria în raport

# ---------------------------------------------------------------------------
# KM - clusterizare
# ---------------------------------------------------------------------------
KM_FEATURES = [
    "n_exams",
    "n_tests",
    "n_projects",
    "n_admin",
    "n_extracurricular",
    "n_personal",
    "n_days_with_events",
    "max_events_per_day",
]
KM_K_RANGE = list(range(2, 7))
KM_N_RUNS = 30            # rulări pentru comparația random vs k-means++
KM_N_INIT = 1             # aceeași valoare pentru ambele inițializări

# Pragurile metodei baseline (definite ÎNAINTEA evaluării):
# total sarcini în săptămână: 0-1 redusă, 2-3 moderată, >=4 ridicată
BASELINE_THRESHOLDS = {"redusa": (0, 1), "moderata": (2, 3), "ridicata": (4, 10_000)}

# ---------------------------------------------------------------------------
# GE - asistent conversațional local
# ---------------------------------------------------------------------------
OLLAMA_MODEL = "qwen2.5:7b"
OLLAMA_HOST = "http://localhost:11434"
CHAT_MAX_TOOL_ROUNDS = 3