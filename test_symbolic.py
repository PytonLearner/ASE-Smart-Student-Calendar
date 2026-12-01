"""
Cazuri de testare pentru modelele simbolice (F2):
- KG: liste prestabilite de evenimente relevante pentru fiecare profil;
- RI: cazuri în care se cunosc avertizările și concluziile care trebuie generate.
"""
import pandas as pd
import pytest

from ai_models.knowledge_graph import KnowledgeGraph
from ai_models.rule_engine import (calendar_by_rules, classify_by_rules, detect_conflicts,
                                   prove_in_calendar)
from config import settings
from config.calendar_utils import read_csv


def ev(event_id, category, day, **extra):
    return {"event_id": event_id, "title": f"{category} {event_id}", "description": "", "category": category,
            "date": day, "boundary": extra.get("boundary"), "period_id": extra.get("period_id"),
            "subject_id": None, "source": "teacher", "created_by": "TE_0001", "is_synthetic": True,
            "template_id": None, "source_ref": None}


@pytest.fixture(scope="module")
def mini_kg():
    """Graf cu evenimente controlate, peste structura academică reală."""
    events = pd.DataFrame([ev("T_SERIE", "test", "2026-11-10"), ev("T_GRUPA", "proiect", "2026-11-11"),
                           ev("T_AN3", "administrativ", "2026-11-12"), ev("T_COHORT", "test", "2026-11-13"),
                           ev("T_PERSONAL", "personal", "2026-11-14"), ev("T_TOTI", "administrativ", "2026-11-16")])
    targets = pd.DataFrame([
        {"event_id": "T_SERIE", "target_type": "series", "target_id": "SR_IA_1_A"},
        {"event_id": "T_GRUPA", "target_type": "group", "target_id": "GR_IA_1_A_02"},
        {"event_id": "T_AN3", "target_type": "year", "target_id": "Y3"},
        {"event_id": "T_COHORT", "target_type": "cohort", "target_id": "IE_1"},
        {"event_id": "T_PERSONAL", "target_type": "student", "target_id": "ST_0001"},
        {"event_id": "T_TOTI", "target_type": "all", "target_id": "CSIE"},
    ])
    return KnowledgeGraph(events, targets)


def _first_student(group_id):
    students = read_csv(settings.REFERENCE_DIR / "students.csv")
    return students.loc[students["group_id"] == group_id, "student_id"].iloc[0]


@pytest.mark.parametrize("group_id, expected", [
    ("GR_IA_1_A_01", {"T_SERIE", "T_TOTI"}),
    ("GR_IA_1_A_02", {"T_SERIE", "T_GRUPA", "T_TOTI"}),
    ("GR_IA_1_B_01", {"T_TOTI"}),
    ("GR_IE_1_B_02", {"T_COHORT", "T_TOTI"}),
    ("GR_CE_3_A_01", {"T_AN3", "T_TOTI"}),
])
def test_kg_liste_prestabilite(mini_kg, group_id, expected):
    student = _first_student(group_id)
    assert {e["event_id"] for e in mini_kg.get_student_events(student)} == expected


def test_kg_eveniment_personal_doar_la_student(mini_kg):
    assert "T_PERSONAL" in {e["event_id"] for e in mini_kg.get_student_events("ST_0001")}
    assert "T_PERSONAL" not in {e["event_id"] for e in mini_kg.get_student_events("ST_0002")}


def test_kg_si_inlantuirea_inainte_dau_acelasi_rezultat(kg):
    for student in ["ST_0001", "ST_0050", "ST_0100", "ST_0156"]:
        assert {e["event_id"] for e in kg.get_student_events(student)} == calendar_by_rules(kg, student)


def test_inlantuirea_inapoi(mini_kg):
    student = _first_student("GR_IA_1_A_01")
    proof = prove_in_calendar(mini_kg, student, "T_SERIE")
    assert proof is not None
    assert ("regula", "R2_student_in_grupa", ("in_calendar", "T_SERIE", student)) in proof
    assert prove_in_calendar(mini_kg, student, "T_COHORT") is None


def rules_fired(events, today="2026-11-01", year=1):
    return {w["rule"] for w in detect_conflicts(events, today=today, year=year)}


def test_doua_examene_aceeasi_zi():
    assert rules_fired([ev("A", "examen", "2027-01-27"), ev("B", "examen", "2027-01-27")]) == \
        {"W1_doua_examene_aceeasi_zi"}


def test_test_si_examen_aceeasi_zi():
    assert rules_fired([ev("A", "test", "2026-11-10"), ev("B", "examen", "2026-11-10")]) == \
        {"W2_evaluari_aceeasi_zi"}


def test_termen_maine_urgent():
    assert "W3_termen_maine" in rules_fired([ev("A", "proiect", "2026-11-02")], today="2026-11-01")
    assert "W3_termen_maine" not in rules_fired([ev("A", "proiect", "2026-11-03")], today="2026-11-01")


def test_test_in_vacanta():
    assert rules_fired([ev("A", "test", "2026-12-28")]) == {"W4_test_in_vacanta"}


def test_zi_aglomerata():
    fired = rules_fired([ev("A", "proiect", "2026-11-10"), ev("B", "proiect", "2026-11-10"),
                         ev("C", "personal", "2026-11-10")])
    assert fired == {"W5_zi_aglomerata"}


def test_marcajele_de_perioada_nu_sunt_sarcini():
    events = [ev("A", "sesiune", "2027-01-25", boundary="start", period_id="P"),
              ev("B", "examen", "2027-01-25"), ev("C", "vacanta", "2027-01-25")]
    assert rules_fired(events) == set()


@pytest.mark.parametrize("title, description, expected", [
    ("Parțial la Baze de date", "capitolele 1-3", "test"),
    ("Examen Econometrie", "toată materia", "examen"),
    ("Predarea proiectului", "se încarcă codul sursă", "proiect"),
    ("Început: Vacanța de iarnă", "", "vacanta"),
    ("Sfârșit: Sesiunea de iarnă", "", "sesiune"),
    ("Hackathon studențesc", "competiție de programare", "extracurricular"),
    ("Plată chirie", "", "personal"),
])
def test_clasificare_prin_reguli(title, description, expected):
    assert classify_by_rules(title, description) == expected