"""
PERSOANA 1 - F1 Knowledge Graph (KG).

Graful reprezintă relațiile dintre studenți, grupe, serii, specializare-an
(cohort), ani de studiu, specializări, discipline și evenimente.

Relații (muchii orientate):
    student  --belongs_to-->  group
    group    --part_of----->  series
    series   --part_of----->  cohort
    cohort   --part_of----->  specialization
    cohort   --part_of----->  year
    specialization --part_of--> CSIE (nodul "all")
    year     --part_of----->  CSIE
    event    --targets----->  oricare dintre nodurile de mai sus
    event    --about------->  subject
    subject  --taught_in--->  cohort
    teacher  --teaches----->  subject

Interogare: evenimentele relevante pentru un student sunt cele care vizează
studentul sau oricare nod la care acesta ajunge urmând muchiile part_of.

Versiune funcțională; persoana 1 o poate extinde (ex. rdflib/SPARQL).
"""
from functools import lru_cache

import networkx as nx
import pandas as pd

from config import settings
from config.calendar_utils import read_csv, to_date

STRUCTURE_RELATIONS = {"belongs_to", "part_of"}


class KnowledgeGraph:
    def __init__(self, events: pd.DataFrame, targets: pd.DataFrame, reference_dir=settings.REFERENCE_DIR):
        self.graph = nx.DiGraph()
        self.events = {}
        self._build_structure(reference_dir)
        self.add_events(events, targets)

    # ------------------------------------------------------------------ build
    def _node(self, node_id, node_type, **attrs):
        self.graph.add_node(node_id, type=node_type, **attrs)

    def _edge(self, source, target, relation):
        self.graph.add_edge(source, target, relation=relation)

    def _build_structure(self, ref):
        self._node(settings.FACULTY, "all", name="Facultatea de Cibernetică, Statistică și Informatică Economică")
        for year in settings.STUDY_YEARS:
            self._node(f"Y{year}", "year", year=year)
            self._edge(f"Y{year}", settings.FACULTY, "part_of")

        for r in read_csv(ref / "specializations.csv").to_dict("records"):
            self._node(r["specialization_id"], "specialization", name=r["name"])
            self._edge(r["specialization_id"], settings.FACULTY, "part_of")
        for r in read_csv(ref / "cohorts.csv").to_dict("records"):
            self._node(r["cohort_id"], "cohort", year=int(r["year"]), specialization=r["specialization_id"])
            self._edge(r["cohort_id"], r["specialization_id"], "part_of")
            self._edge(r["cohort_id"], f"Y{r['year']}", "part_of")
        for r in read_csv(ref / "series.csv").to_dict("records"):
            self._node(r["series_id"], "series")
            self._edge(r["series_id"], r["cohort_id"], "part_of")
        for r in read_csv(ref / "groups.csv").to_dict("records"):
            self._node(r["group_id"], "group")
            self._edge(r["group_id"], r["series_id"], "part_of")
        for r in read_csv(ref / "students.csv").to_dict("records"):
            self._node(r["student_id"], "student")
            self._edge(r["student_id"], r["group_id"], "belongs_to")
        for r in read_csv(ref / "subjects.csv").to_dict("records"):
            self._node(r["subject_id"], "subject", name=r["name"], semester=int(r["semester"]),
                       assessment_type=r["assessment_type"])
            self._edge(r["subject_id"], r["cohort_id"], "taught_in")
        for r in read_csv(ref / "teachers.csv").to_dict("records"):
            self._node(r["teacher_id"], "teacher", name=r["display_name"])
        for r in read_csv(ref / "teacher_assignments.csv").to_dict("records"):
            self._edge(r["teacher_id"], r["subject_id"], "teaches")

    def add_events(self, events: pd.DataFrame, targets: pd.DataFrame):
        for r in events.to_dict("records"):
            self.events[r["event_id"]] = r
            self._node(r["event_id"], "event", category=r["category"], date=r["date"])
            if r.get("subject_id") and r["subject_id"] in self.graph:
                self._edge(r["event_id"], r["subject_id"], "about")
        for r in targets.to_dict("records"):
            if r["event_id"] in self.events and r["target_id"] in self.graph:
                self._edge(r["event_id"], r["target_id"], "targets")

    # ------------------------------------------------------------------ query
    def ancestors_of(self, node_id) -> set:
        """Nodurile structurale la care ajunge un student/grupă (grupă, serie, cohort, an...)."""
        reached, stack = {node_id}, [node_id]
        while stack:
            current = stack.pop()
            for _, nxt, data in self.graph.out_edges(current, data=True):
                if data["relation"] in STRUCTURE_RELATIONS and nxt not in reached:
                    reached.add(nxt)
                    stack.append(nxt)
        return reached

    def student_profile(self, student_id) -> dict:
        if student_id not in self.graph or self.graph.nodes[student_id]["type"] != "student":
            raise KeyError(f"Student necunoscut: {student_id}")
        profile = {"student_id": student_id}
        for node in self.ancestors_of(student_id):
            node_type = self.graph.nodes[node]["type"]
            if node_type in ("group", "series", "cohort", "specialization", "year"):
                profile[node_type] = node
        profile["year_number"] = self.graph.nodes[profile["cohort"]]["year"]
        profile["specialization_name"] = self.graph.nodes[profile["specialization"]]["name"]
        return profile

    def get_student_events(self, student_id, start=None, end=None, categories=None) -> list:
        """Lista evenimentelor autorizate pentru student, sortată după dată."""
        scope = self.ancestors_of(student_id)
        found = set()
        for node in scope:
            for event_id, _, data in self.graph.in_edges(node, data=True):
                if data["relation"] == "targets":
                    found.add(event_id)
        result = []
        for event_id in found:
            event = dict(self.events[event_id])
            day = to_date(event["date"])
            if start and day < to_date(start):
                continue
            if end and day > to_date(end):
                continue
            if categories and event["category"] not in categories:
                continue
            subject = event.get("subject_id")
            event["subject_name"] = self.graph.nodes[subject]["name"] if subject in self.graph else None
            result.append(event)
        return sorted(result, key=lambda e: (e["date"], e["event_id"]))

    def explain_relevance(self, student_id, event_id) -> list:
        """Drumul din graf care justifică de ce evenimentul apare la student."""
        scope = self.ancestors_of(student_id)
        for _, target, data in self.graph.out_edges(event_id, data=True):
            if data["relation"] == "targets" and target in scope:
                path = nx.shortest_path(self.graph, student_id, target)
                return path + [event_id]
        return []

    def students_of(self, node_id) -> list:
        """Toți studenții care aparțin unui nod (grupă, serie, cohort, an, CSIE)."""
        return sorted(n for n, d in self.graph.nodes(data=True)
                      if d["type"] == "student" and node_id in self.ancestors_of(n))


def load_events(processed_dir=settings.PROCESSED_DIR, include_app_events=True):
    events = read_csv(processed_dir / "all_events.csv")
    targets = read_csv(processed_dir / "all_event_targets.csv")
    if include_app_events:
        app_events = settings.APP_DATA_DIR / "user_events.csv"
        app_targets = settings.APP_DATA_DIR / "user_targets.csv"
        if app_events.exists() and app_targets.exists():
            events = pd.concat([events, read_csv(app_events)], ignore_index=True)
            targets = pd.concat([targets, read_csv(app_targets)], ignore_index=True)
    return events, targets


@lru_cache(maxsize=1)
def get_graph() -> KnowledgeGraph:
    return KnowledgeGraph(*load_events())


def get_student_events(student_id, start=None, end=None, categories=None) -> list:
    """Funcția comună din convenție (secțiunea 9): student_id -> evenimente autorizate."""
    return get_graph().get_student_events(student_id, start, end, categories)