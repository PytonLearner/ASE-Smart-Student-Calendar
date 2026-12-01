"""Funcții mici, comune, pentru lucrul cu date calendaristice și fișiere CSV."""
from __future__ import annotations
import unicodedata
from datetime import date, datetime, timedelta

import pandas as pd

from config import settings

WEEKDAYS_RO = ["luni", "marți", "miercuri", "joi", "vineri", "sâmbătă", "duminică"]
MONTHS_RO = ["ianuarie", "februarie", "martie", "aprilie", "mai", "iunie", "iulie",
             "august", "septembrie", "octombrie", "noiembrie", "decembrie"]


def to_date(value) -> date:
    """Transformă str 'YYYY-MM-DD', datetime sau date într-un obiect date."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()


def date_range(start: date, end: date):
    """Toate zilele dintre start și end, inclusiv capetele."""
    current = start
    while current <= end:
        yield current
        current += timedelta(days=1)


def is_eligible_academic_day(day: date) -> bool:
    """Luni-sâmbătă și nu este zi liberă din graficul didactic."""
    return day.weekday() in settings.ELIGIBLE_WEEKDAYS and day not in settings.HOLIDAYS


def eligible_days(intervals) -> list:
    """Zilele eligibile din una sau mai multe perioade (start, end)."""
    days = []
    for start, end in intervals:
        days.extend(d for d in date_range(start, end) if is_eligible_academic_day(d))
    return days


def week_monday(day) -> date:
    """Identificatorul săptămânii = data zilei de luni."""
    day = to_date(day)
    return day - timedelta(days=day.weekday())


def all_week_mondays(start: date = settings.CALENDAR_START, end: date = settings.CALENDAR_END) -> list:
    mondays = []
    current = week_monday(start)
    while current <= end:
        mondays.append(current)
        current += timedelta(days=7)
    return mondays


def format_date_ro(day) -> str:
    day = to_date(day)
    return f"{WEEKDAYS_RO[day.weekday()]}, {day.strftime('%d.%m.%Y')}"


def strip_diacritics(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", str(text))
    return "".join(ch for ch in normalized if not unicodedata.combining(ch))


def periods_for_year(year: int, category: str | None = None) -> list:
    """Perioadele oficiale care se aplică unui an de studiu."""
    return [p for p in settings.ACADEMIC_PERIODS
            if year in p["years"] and (category is None or p["category"] == category)]


def is_in_vacation(day, year: int | None = None) -> bool:
    day = to_date(day)
    for p in settings.ACADEMIC_PERIODS:
        if p["category"] != "vacanta":
            continue
        if year is not None and year not in p["years"]:
            continue
        if p["start"] <= day <= p["end"]:
            return True
    return False


STOPWORDS = {"de", "și", "în", "pentru", "a", "al", "ale", "la", "the", "of", "and"}
ROMAN = {"I", "II", "III"}


def abbreviation(name: str) -> str:
    """Ex.: 'Fundamentele Inteligenței Artificiale' -> 'FIA'."""
    letters, suffix = "", ""
    for token in name.replace("-", " ").split():
        if token in ROMAN:
            suffix = " " + token
        elif token.isupper():
            letters += token
        elif len(token) >= 3 and token.lower() not in STOPWORDS:
            letters += token[0].upper()
    if len(letters) < 2 and not suffix:
        return name          # disciplină dintr-un singur cuvânt: păstrăm denumirea
    return letters + suffix


def read_csv(path) -> pd.DataFrame:
    """Citește CSV-ul cu toți identificatorii ca String și celulele goale ca None."""
    df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")
    return df.replace({"": None})


def write_csv(df: pd.DataFrame, path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8")