"""
Backend: coordonează modulele (KG, RI, SV, KM, notificări) și gestionează
evenimentele personale adăugate de studenți din aplicație.

Identitatea studentului vine din sesiunea de autentificare a aplicației,
niciodată de la LLM.
"""
from datetime import timedelta

import pandas as pd

from ai_models.classification import classify_event
from ai_models.clustering import get_weekly_features, is_task, predict_workload
from ai_models.knowledge_graph import KnowledgeGraph, load_events
from ai_models.rule_engine import classify_by_rules, detect_conflicts
from config import settings
from config.calendar_utils import all_week_mondays, read_csv, to_date, week_monday, write_csv
from web_app.notifications import schedule_notifications

USER_EVENTS = settings.APP_DATA_DIR / "user_events.csv"
USER_TARGETS = settings.APP_DATA_DIR / "user_targets.csv"
DEADLINE_CATEGORIES = ["test", "examen", "proiect", "administrativ"]


class CalendarService:
    def __init__(self):
        self.reload()

    def reload(self):
        self.kg = KnowledgeGraph(*load_events())

    # ------------------------------------------------------------ studenți
    def student_ids(self) -> list:
        return sorted(n for n, d in self.kg.graph.nodes(data=True) if d["type"] == "student")

    def profile(self, student_id) -> dict:
        return self.kg.student_profile(student_id)

    # ------------------------------------------------------------ evenimente
    def events(self, student_id, start=None, end=None, categories=None) -> list:
        return self.kg.get_student_events(student_id, start, end, categories)

    def upcoming(self, student_id, today, days=7, categories=None) -> list:
        today = to_date(today)
        events = self.events(student_id, today, today + timedelta(days=days), categories or DEADLINE_CATEGORIES)
        return [e for e in events if not e.get("boundary")]

    def periods(self, student_id, kind=None) -> list:
        """Vacanțele/sesiunile studentului, reconstruite din perechile start-end (period_id)."""
        found = {}
        for e in self.events(student_id):
            if not e.get("period_id"):
                continue
            if kind and e["category"] != kind:
                continue
            p = found.setdefault(e["period_id"], {"period_id": e["period_id"], "category": e["category"]})
            name = e["title"].split(": ", 1)[-1]
            p["name"] = name
            if e.get("boundary") in ("start", None):
                p["start"] = e["date"]
            if e.get("boundary") in ("end", None):
                p["end"] = e["date"]
        return sorted(found.values(), key=lambda p: p.get("start", ""))

    def warnings(self, student_id, today, start=None, end=None) -> list:
        events = self.events(student_id, start, end)
        return detect_conflicts(events, today=today, year=self.profile(student_id)["year_number"])

    def explain(self, student_id, event_id) -> list:
        return self.kg.explain_relevance(student_id, event_id)

    # ------------------------------------------------------------ încărcare (KM)
    def workload(self, student_id, day) -> dict:
        monday = week_monday(day)
        features = get_weekly_features(self.events(student_id), monday)
        result = predict_workload(features)
        result["week_start"] = monday.isoformat()
        result["week_end"] = (monday + timedelta(days=6)).isoformat()
        return result

    def workload_series(self, student_id) -> pd.DataFrame:
        events = self.events(student_id)
        rows = []
        for monday in all_week_mondays():
            features = get_weekly_features(events, monday)
            prediction = predict_workload(features)
            rows.append({"week_id": monday, "total_tasks": prediction["total_tasks"],
                         "cluster": prediction["cluster"], "label": prediction["label"]})
        return pd.DataFrame(rows)

    # ------------------------------------------------------------ notificări
    def notifications(self, student_id, today, horizon_days=7) -> list:
        today = to_date(today)
        result = []
        for e in self.events(student_id, today, today + timedelta(days=max(settings.NOTIFICATION_DAYS_BEFORE))):
            for n in schedule_notifications(e, [student_id]):
                if n["channel"] == "platform" and today <= to_date(n["notify_date"]) <= today + timedelta(days=horizon_days):
                    result.append(n)
        return sorted(result, key=lambda n: n["notify_date"])

    # ------------------------------------------------------------ clasificare
    @staticmethod
    def classify(title, description) -> dict:
        rules_category, matched = classify_by_rules(title, description, explain=True)
        try:
            ml_category = classify_event(title, description)
        except FileNotFoundError:
            ml_category = None
        return {"rules": rules_category, "rules_keywords": matched, "ml": ml_category}

    # ------------------------------------------------------------ evenimente personale
    def _user_tables(self):
        if USER_EVENTS.exists():
            return read_csv(USER_EVENTS), read_csv(USER_TARGETS)
        return pd.DataFrame(columns=["event_id"]), pd.DataFrame(columns=["event_id", "target_type", "target_id"])

    def _next_personal_id(self):
        ids = [e for e in self.kg.events if e.startswith("PER_")]
        numbers = [int(e.split("_")[1]) for e in ids if e.split("_")[1].isdigit()]
        return f"PER_{max(numbers, default=0) + 1:04d}"

    def add_personal_event(self, student_id, title, description, day) -> str:
        events, targets = self._user_tables()
        event_id = self._next_personal_id()
        row = {"event_id": event_id, "title": title.strip(), "description": description.strip() or title.strip(),
               "category": "personal", "subject_id": None, "date": to_date(day).isoformat(),
               "source": "student", "created_by": student_id, "is_synthetic": False, "period_id": None,
               "boundary": None, "template_id": None, "source_ref": "aplicație"}
        events = pd.concat([events, pd.DataFrame([row])], ignore_index=True)
        targets = pd.concat([targets, pd.DataFrame([{"event_id": event_id, "target_type": "student",
                                                     "target_id": student_id}])], ignore_index=True)
        write_csv(events, USER_EVENTS)
        write_csv(targets, USER_TARGETS)
        self.reload()
        return event_id

    def update_personal_event(self, student_id, event_id, title, description, day) -> bool:
        events, targets = self._user_tables()
        mask = (events["event_id"] == event_id) & (events["created_by"] == student_id)
        if not mask.any():
            return False
        events.loc[mask, ["title", "description", "date"]] = [title.strip(), description.strip(),
                                                              to_date(day).isoformat()]
        write_csv(events, USER_EVENTS)
        self.reload()
        return True

    def delete_personal_event(self, student_id, event_id) -> bool:
        events, targets = self._user_tables()
        mask = (events["event_id"] == event_id) & (events["created_by"] == student_id)
        if not mask.any():
            return False
        write_csv(events[~mask], USER_EVENTS)
        write_csv(targets[targets["event_id"] != event_id], USER_TARGETS)
        self.reload()
        return True

    def own_personal_events(self, student_id) -> list:
        events, _ = self._user_tables()
        if events.empty:
            return []
        return events[events["created_by"] == student_id].sort_values("date").to_dict("records")


_SERVICE = None


def get_service() -> CalendarService:
    global _SERVICE
    if _SERVICE is None:
        _SERVICE = CalendarService()
    return _SERVICE


__all__ = ["CalendarService", "get_service", "is_task"]