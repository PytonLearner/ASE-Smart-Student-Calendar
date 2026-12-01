"""Verificări pentru caracteristicile KM, baseline și interpretarea temporală a asistentului."""
from datetime import date

from ai_models.chatbot import detect_intent, parse_time_range
from ai_models.clustering import baseline_label, get_weekly_features


def e(event_id, category, day, boundary=None):
    return {"event_id": event_id, "category": category, "date": day, "boundary": boundary}


def test_caracteristici_saptamanale():
    events = [e("1", "examen", "2027-01-25"), e("2", "examen", "2027-01-25"), e("3", "proiect", "2027-01-27"),
              e("4", "sesiune", "2027-01-25", "start"), e("5", "personal", "2027-02-01")]
    f = get_weekly_features(events, "2027-01-25")
    assert f["n_exams"] == 2 and f["n_projects"] == 1 and f["n_personal"] == 0
    assert f["n_days_with_events"] == 2 and f["max_events_per_day"] == 2


def test_saptamana_fara_evenimente():
    f = get_weekly_features([], "2026-12-28")
    assert all(v == 0 for v in f.values())


def test_baseline_praguri():
    zero = get_weekly_features([], "2026-12-28")
    assert baseline_label(zero) == "redusa"
    assert baseline_label({**zero, "n_tests": 2, "n_projects": 1}) == "moderata"
    assert baseline_label({**zero, "n_exams": 4}) == "ridicata"


def test_referinte_temporale():
    today = date(2026, 12, 1)   # marți
    assert parse_time_range("ce am maine", today) == (date(2026, 12, 2), date(2026, 12, 2))
    assert parse_time_range("saptamana viitoare", today) == (date(2026, 12, 7), date(2026, 12, 13))
    assert parse_time_range("examene in ianuarie", today) == (date(2027, 1, 1), date(2027, 1, 31))
    assert parse_time_range("ce am pe 10.12", today) == (date(2026, 12, 10), date(2026, 12, 10))
    assert parse_time_range("urmatoarele 5 zile", today) == (date(2026, 12, 1), date(2026, 12, 6))


def test_intentii():
    assert detect_intent("ce examene am") == ("events", "examen")
    assert detect_intent("cand incepe vacanta") == ("periods", "vacanta")
    assert detect_intent("am conflicte") == ("warnings", None)
    assert detect_intent("sterge testul") == ("readonly", None)