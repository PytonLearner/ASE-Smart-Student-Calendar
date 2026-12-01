"""
PERSOANA 2 - generatorul celor 500 de evenimente academice sintetice.

Reguli (convenția tehnică v1.0, secțiunea 10):
- 125 teste, 125 examene, 250 proiecte, seed 42;
- destinatari: grupe și serii, compatibile cu specializarea și anul disciplinei;
- teste și proiecte numai în perioadele didactice ale semestrului disciplinei;
- examene numai în sesiunea ordinară a anului, numai pentru discipline cu examen;
- zile eligibile: luni-sâmbătă, fără zilele libere; fără ore, fără durate;
- descrieri diverse, organizate pe familii de șabloane (template_id), ca să
  putem ține familiile întregi fie la antrenare, fie la testare (fără data leakage).

Ieșire: data/raw/academic_events.csv și data/raw/academic_targets.csv
"""
import random
import sys
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parent.parent))
from config import settings  # noqa: E402
from config.calendar_utils import abbreviation, eligible_days, read_csv, write_csv  # noqa: E402

# ---------------------------------------------------------------------------
# Familii de șabloane textuale
# {subj} = denumirea disciplinei, {abbr} = abrevierea ei, restul sunt valori aleatoare
# ---------------------------------------------------------------------------
TEMPLATES = {
    "test": {
        "TMP_TEST_01": {
            "titles": ["Parțial {abbr}", "Parțial la {subj}", "{subj} - parțial"],
            "descriptions": ["Parțialul acoperă primele {k} capitole din curs.",
                             "Se dă parțialul din materia predată până acum, capitolele 1-{k}.",
                             "Parțial cu subiecte din cursurile {a}-{b}."],
        },
        "TMP_TEST_02": {
            "titles": ["Evaluare intermediară {abbr}", "{subj}: evaluare intermediară"],
            "descriptions": ["Evaluarea intermediară verifică noțiunile din primele {k} seminare.",
                             "Evaluare intermediară la seminar, cu exerciții din temele {a}-{b}."],
        },
        "TMP_TEST_03": {
            "titles": ["Verificare pe parcurs {abbr}", "Verificare pe parcurs - {subj}"],
            "descriptions": ["Verificare pe parcurs din materia de la seminar.",
                             "Verificarea pe parcurs are loc la seminar și contează {p}% din nota finală."],
        },
        "TMP_TEST_04": {
            "titles": ["Lucrare scrisă {abbr}", "Lucrare scrisă la {subj}"],
            "descriptions": ["Lucrare scrisă la seminar, cu {q} subiecte.",
                             "Lucrare scrisă din capitolele {a}-{b}, fără materiale ajutătoare."],
        },
        "TMP_TEST_05": {
            "titles": ["Test grilă {abbr}", "Test {subj}"],
            "descriptions": ["Test grilă pe platforma de e-learning, {q} întrebări din curs.",
                             "Testul grilă se dă la seminar, din cursurile {a}-{b}."],
        },
        "TMP_TEST_06": {
            "titles": ["Quiz {abbr}", "Mini-test la {subj}"],
            "descriptions": ["Quiz scurt la începutul seminarului, din tema săptămânii trecute.",
                             "Mini-test din exercițiile rezolvate la ultimele {q} seminare."],
        },
        "TMP_TEST_07": {
            "titles": ["Probă practică {abbr}", "Evaluare la laborator - {subj}"],
            "descriptions": ["Probă practică la laborator: rezolvați {q} exerciții pe calculator.",
                             "Evaluare practică din aplicațiile lucrate la laborator, punctaj {p}% din notă."],
        },
        "TMP_TEST_08": {
            "titles": ["Test seminar {abbr}", "Test de seminar la {subj}"],
            "descriptions": ["Testul de seminar intră în nota pe parcurs, capitolele {a}-{b}.",
                             "Test din exercițiile lucrate la seminar, {q} probleme."],
        },
    },
    "examen": {
        "TMP_EXAM_01": {
            "titles": ["Examen {abbr}", "Examen final {subj}"],
            "descriptions": ["Examenul final din toată materia semestrului.",
                             "Examen scris din întreaga materie, cu {q} subiecte."],
        },
        "TMP_EXAM_02": {
            "titles": ["Evaluare finală {abbr}", "{subj}: evaluare finală"],
            "descriptions": ["Evaluarea finală din toate capitolele cursului.",
                             "Evaluare finală cu subiecte teoretice și aplicații, pondere {p}% din notă."],
        },
        "TMP_EXAM_03": {
            "titles": ["Probă scrisă {abbr}", "{subj} - probă scrisă"],
            "descriptions": ["Proba scrisă cuprinde {q} subiecte din întreaga materie.",
                             "Probă scrisă din toată materia, fără materiale ajutătoare."],
        },
        "TMP_EXAM_04": {
            "titles": ["Evaluare de semestru {abbr}", "Evaluarea de semestru la {subj}"],
            "descriptions": ["Evaluarea de semestru stabilește nota finală la disciplină.",
                             "Evaluare de semestru, contează {p}% din nota finală."],
        },
        "TMP_EXAM_05": {
            "titles": ["Examen oral {abbr}", "Oral {subj}"],
            "descriptions": ["Examen oral pe baza biletelor cu întrebări din curs.",
                             "Proba orală din materia predată la curs, {q} întrebări pe bilet."],
        },
        "TMP_EXAM_06": {
            "titles": ["Examen grilă {abbr}", "Grilă finală {subj}"],
            "descriptions": ["Examen tip grilă cu {q}0 de întrebări din toată materia.",
                             "Grila finală se dă pe platforma de e-learning și acoperă tot cursul."],
        },
        "TMP_EXAM_07": {
            "titles": ["Examen sesiune {abbr}", "{subj} - examen în sesiune"],
            "descriptions": ["Examenul din sesiune, programat pentru toată seria.",
                             "Examen în sesiune; se intră pe baza carnetului de student."],
        },
    },
    "proiect": {
        "TMP_PROJ_01": {
            "titles": ["Predare aplicație {abbr}", "Predarea aplicației la {subj}"],
            "descriptions": ["Termen pentru predarea aplicației dezvoltate în echipă.",
                             "Se predă aplicația finală, împreună cu documentația."],
        },
        "TMP_PROJ_02": {
            "titles": ["Încărcare cod sursă {abbr}", "Cod sursă {subj}"],
            "descriptions": ["Încărcați codul sursă pe platformă până la această dată.",
                             "Codul sursă se încarcă într-o arhivă, împreună cu fișierul README."],
        },
        "TMP_PROJ_03": {
            "titles": ["Raport proiect {abbr}", "Livrare raport {subj}"],
            "descriptions": ["Livrarea raportului de proiect, aproximativ {pg} pagini.",
                             "Raportul final al proiectului se trimite pe e-mail cadrului didactic."],
        },
        "TMP_PROJ_04": {
            "titles": ["Prezentare lucrare {abbr}", "Prezentarea lucrării la {subj}"],
            "descriptions": ["Prezentarea lucrării în fața grupei, maximum {m} slide-uri.",
                             "Fiecare echipă prezintă lucrarea realizată pe parcursul semestrului."],
        },
        "TMP_PROJ_05": {
            "titles": ["Etapa {e} proiect {abbr}", "{subj}: etapa {e} a proiectului"],
            "descriptions": ["Termen pentru livrabilul etapei {e} din proiect.",
                             "Se încarcă livrabilul pentru etapa {e}; evaluarea are loc la seminar."],
        },
        "TMP_PROJ_06": {
            "titles": ["Temă de casă {abbr}", "Tema {e} la {subj}"],
            "descriptions": ["Termen limită pentru tema de casă numărul {e}.",
                             "Tema se trimite pe platforma de e-learning, rezolvarea individuală."],
        },
        "TMP_PROJ_07": {
            "titles": ["Documentație proiect {abbr}", "Documentația tehnică - {subj}"],
            "descriptions": ["Predarea documentației tehnice a proiectului de echipă.",
                             "Documentația descrie arhitectura și modul de utilizare al aplicației."],
        },
        "TMP_PROJ_08": {
            "titles": ["Demo final {abbr}", "Demonstrație proiect {subj}"],
            "descriptions": ["Demonstrația aplicației în fața cadrului didactic.",
                             "Echipele fac demo-ul final al proiectului și răspund la întrebări."],
        },
    },
}

def _slots(rng):
    a = rng.randint(1, 4)
    return {
        "k": rng.randint(2, 6), "a": a, "b": a + rng.randint(2, 4), "p": rng.choice([10, 15, 20, 25, 30, 40]),
        "q": rng.randint(2, 6), "pg": rng.randint(10, 20), "m": rng.randint(8, 15), "e": rng.randint(1, 3),
    }


def render_text(rng, category, template_id, subject_name):
    family = TEMPLATES[category][template_id]
    values = _slots(rng) | {"subj": subject_name, "abbr": abbreviation(subject_name)}
    title = rng.choice(family["titles"]).format(**values)
    description = rng.choice(family["descriptions"]).format(**values)
    return title, description


def balanced_families(rng, category, n):
    """Distribuie cele n evenimente aproape egal pe familiile categoriei."""
    families = sorted(TEMPLATES[category])
    sequence = [families[i % len(families)] for i in range(n)]
    rng.shuffle(sequence)
    return sequence


def load_reference():
    ref = settings.REFERENCE_DIR
    subjects = read_csv(ref / "subjects.csv")
    subjects["semester"] = subjects["semester"].astype(int)
    cohorts = read_csv(ref / "cohorts.csv")
    cohorts["year"] = cohorts["year"].astype(int)
    series = read_csv(ref / "series.csv")
    groups = read_csv(ref / "groups.csv")
    assignments = read_csv(ref / "teacher_assignments.csv")
    subjects = subjects.merge(cohorts[["cohort_id", "year"]], on="cohort_id")
    teacher_of = dict(zip(assignments["subject_id"], assignments["teacher_id"]))
    series_of_cohort = series.groupby("cohort_id")["series_id"].apply(list).to_dict()
    groups_of_series = groups.groupby("series_id")["group_id"].apply(list).to_dict()
    return subjects, teacher_of, series_of_cohort, groups_of_series


def choose_targets(rng, category, cohort_id, series_of_cohort, groups_of_series, forced_series=None):
    """Grupe sau serii din aceeași specializare-an cu disciplina."""
    serie = forced_series or rng.choice(series_of_cohort[cohort_id])
    share_series = {"test": 0.5, "examen": 1.0, "proiect": 0.4}[category]
    if rng.random() < share_series:
        return [("series", serie)]
    groups = groups_of_series[serie]
    chosen = rng.sample(groups, k=rng.choice([1, len(groups)]))
    return [("group", g) for g in sorted(chosen)]


def generate():
    rng = random.Random(settings.SEED)
    subjects, teacher_of, series_of_cohort, groups_of_series = load_reference()
    eventful = subjects[~subjects["name"].isin(settings.NO_EVENT_SUBJECTS)].to_dict("records")
    exam_subjects = subjects[subjects["assessment_type"] == "examen"].to_dict("records")

    teaching_days = {sem: eligible_days(periods) for sem, periods in settings.TEACHING_PERIODS.items()}
    session_days = {key: eligible_days([interval]) for key, interval in settings.EXAM_SESSIONS.items()}

    plan = []  # (categorie, disciplină, zi, serie forțată)
    for category, n in (("test", settings.N_TESTS), ("proiect", settings.N_PROJECTS)):
        for _ in range(n):
            subject = rng.choice(eventful)
            plan.append((category, subject, rng.choice(teaching_days[subject["semester"]]), None))

    # Examenele: perechi distincte (disciplină, serie), ca o serie să nu dea de două ori același examen
    exam_pairs = [(s, sr) for s in exam_subjects for sr in series_of_cohort[s["cohort_id"]]]
    for subject, serie in rng.sample(exam_pairs, settings.N_EXAMS):
        day = rng.choice(session_days[(subject["semester"], subject["year"])])
        plan.append(("examen", subject, day, serie))

    families = {cat: iter(balanced_families(rng, cat, sum(1 for p in plan if p[0] == cat)))
                for cat in TEMPLATES}

    events, targets = [], []
    for i, (category, subject, day, forced_series) in enumerate(plan, start=1):
        event_id = f"ACA_{i:04d}"
        template_id = next(families[category])
        title, description = render_text(rng, category, template_id, subject["name"])
        events.append({
            "event_id": event_id,
            "title": title,
            "description": description,
            "category": category,
            "subject_id": subject["subject_id"],
            "date": day.isoformat(),
            "source": "teacher",
            "created_by": teacher_of[subject["subject_id"]],
            "is_synthetic": True,
            "period_id": None,
            "boundary": None,
            "template_id": template_id,
            "source_ref": None,
        })
        for target_type, target_id in choose_targets(rng, category, subject["cohort_id"],
                                                     series_of_cohort, groups_of_series, forced_series):
            targets.append({"event_id": event_id, "target_type": target_type, "target_id": target_id})

    events_df = pd.DataFrame(events)
    write_csv(events_df, settings.RAW_DIR / "academic_events.csv")
    write_csv(pd.DataFrame(targets), settings.RAW_DIR / "academic_targets.csv")
    print(f"[academic] {len(events_df)} evenimente: "
          f"{events_df['category'].value_counts().to_dict()}, {len(targets)} destinatari, "
          f"{events_df['template_id'].nunique()} familii de șabloane")
    return events_df


if __name__ == "__main__":
    generate()