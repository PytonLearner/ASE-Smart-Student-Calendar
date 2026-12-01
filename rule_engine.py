from __future__ import annotations
"""
PERSOANA 1 - F1 Reguli și inferență (RI): reguli DACĂ-ATUNCI, înlănțuire
înainte (forward chaining) și înapoi (backward chaining).

Faptele sunt tupluri, ex. ("targets", "ACA_0001", "SR_IA_1_A").
Variabilele din reguli încep cu "?", ex. ("belongs_to", "?s", "?g").

Conține trei utilizări:
1. calendar_by_rules()   - ce evenimente apar în calendarul unui student (înainte);
2. prove_in_calendar()   - demonstrează DE CE un eveniment apare la student (înapoi);
3. detect_conflicts()    - avertizări: examene în aceeași zi, termen mâine,
                           test în vacanță, concentrarea evenimentelor într-o zi;
4. classify_by_rules()   - clasificarea simbolică pe bază de cuvinte-cheie
                           (comparată obligatoriu cu SV, persoana 2).

Fără ore: nu detectăm suprapuneri orare, ci posibile conflicte și concentrarea
evenimentelor în aceeași zi.

Versiune funcțională; persoana 1 o poate extinde.
"""
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import timedelta
from itertools import combinations
from typing import Callable


from config.calendar_utils import format_date_ro, is_in_vacation, strip_diacritics, to_date


# ---------------------------------------------------------------------------
# Motor generic de inferență
# ---------------------------------------------------------------------------
@dataclass
class Rule:
    name: str
    conditions: list            # DACĂ: listă de tipare
    conclusion: tuple           # ATUNCI: un tipar
    explanation: str = ""
    where: Callable | None = field(default=None, repr=False)   # filtru suplimentar pe legături


def is_var(term) -> bool:
    return isinstance(term, str) and term.startswith("?")


def unify(pattern, fact, bindings):
    if len(pattern) != len(fact):
        return None
    result = dict(bindings)
    for p, f in zip(pattern, fact):
        if is_var(p):
            if p in result and result[p] != f:
                return None
            result[p] = f
        elif p != f:
            return None
    return result


def substitute(pattern, bindings):
    return tuple(bindings.get(t, t) if is_var(t) else t for t in pattern)


class FactBase:
    def __init__(self, facts=()):
        self.facts = set()
        self.by_predicate = defaultdict(set)
        for fact in facts:
            self.add(fact)

    def add(self, fact) -> bool:
        if fact in self.facts:
            return False
        self.facts.add(fact)
        self.by_predicate[fact[0]].add(fact)
        return True

    def match(self, pattern, bindings):
        for fact in self.by_predicate.get(pattern[0], ()):
            result = unify(pattern, fact, bindings)
            if result is not None:
                yield result

    def query(self, predicate):
        return sorted(self.by_predicate.get(predicate, ()))


def _match_all(conditions, facts: FactBase, bindings):
    if not conditions:
        yield bindings
        return
    for result in facts.match(conditions[0], bindings):
        yield from _match_all(conditions[1:], facts, result)


def forward_chain(facts: FactBase, rules: list, max_iterations=50):
    """Aplică regulile până nu mai apar fapte noi. Întoarce urma inferențelor."""
    trace = []
    for _ in range(max_iterations):
        new_facts = []
        for rule in rules:
            for bindings in _match_all(rule.conditions, facts, {}):
                if rule.where and not rule.where(bindings):
                    continue
                conclusion = substitute(rule.conclusion, bindings)
                if conclusion not in facts.facts:
                    new_facts.append((conclusion, rule, bindings))
        added = False
        for conclusion, rule, bindings in new_facts:
            if facts.add(conclusion):
                trace.append({"rule": rule.name, "fact": conclusion,
                              "premises": [substitute(c, bindings) for c in rule.conditions]})
                added = True
        if not added:
            break
    return facts, trace


def backward_chain(goal, facts: FactBase, rules: list, depth=12, bindings=None):
    """
    Demonstrează un scop pornind de la concluzie spre fapte (înlănțuire înapoi).
    Generează perechi (legături, demonstrație), unde demonstrația e o listă de pași.
    """
    bindings = bindings or {}
    goal = substitute(goal, bindings)
    for result in facts.match(goal, bindings):
        yield result, [("fapt", substitute(goal, result))]
    if depth == 0:
        return
    for rule in rules:
        renamed = {v: f"{v}_{depth}" for c in rule.conditions + [rule.conclusion] for v in c if is_var(v)}
        head = tuple(renamed.get(t, t) for t in rule.conclusion)
        body = [tuple(renamed.get(t, t) for t in c) for c in rule.conditions]
        start = unify(head, goal, bindings) if len(head) == len(goal) else None
        if start is None:
            continue
        yield from _prove_body(body, facts, rules, depth - 1, start, rule, goal)


def _prove_body(body, facts, rules, depth, bindings, rule, goal, proof=None):
    proof = proof or []
    if not body:
        yield bindings, proof + [("regula", rule.name, substitute(goal, bindings))]
        return
    for result, sub_proof in backward_chain(body[0], facts, rules, depth, bindings):
        yield from _prove_body(body[1:], facts, rules, depth, result, rule, goal, proof + sub_proof)


# ---------------------------------------------------------------------------
# 1-2. Relevanța evenimentelor pentru student
# ---------------------------------------------------------------------------
RELEVANCE_RULES = [
    Rule("R1_propagare_in_jos",
         [("targets", "?e", "?x"), ("part_of", "?y", "?x")], ("targets", "?e", "?y"),
         "DACĂ un eveniment vizează o structură (ex. seria), ATUNCI vizează și componentele ei (grupele)."),
    Rule("R2_student_in_grupa",
         [("targets", "?e", "?g"), ("belongs_to", "?s", "?g")], ("in_calendar", "?e", "?s"),
         "DACĂ studentul aparține unei grupe vizate de un eveniment, ATUNCI evenimentul apare în calendarul său."),
    Rule("R3_eveniment_personal",
         [("targets", "?e", "?s"), ("is_student", "?s")], ("in_calendar", "?e", "?s"),
         "DACĂ evenimentul vizează direct studentul, ATUNCI apare în calendarul său."),
]


def _structure_facts(kg, student_id):
    """Faptele structurale ale studentului, extrase din graful de cunoștințe."""
    facts = [("is_student", student_id)]
    for node in kg.ancestors_of(student_id):
        for _, parent, data in kg.graph.out_edges(node, data=True):
            if data["relation"] in ("belongs_to", "part_of"):
                facts.append((data["relation"], node, parent))
    return facts


def _target_facts(kg):
    return [("targets", e, t) for e, t, d in kg.graph.edges(data=True) if d["relation"] == "targets"]


def calendar_by_rules(kg, student_id) -> set:
    facts = FactBase(_structure_facts(kg, student_id) + _target_facts(kg))
    facts, _ = forward_chain(facts, RELEVANCE_RULES)
    return {f[1] for f in facts.query("in_calendar") if f[2] == student_id}


def prove_in_calendar(kg, student_id, event_id):
    """Înlănțuire înapoi: scopul in_calendar(event, student). Întoarce demonstrația sau None."""
    facts = FactBase(_structure_facts(kg, student_id) +
                     [f for f in _target_facts(kg) if f[1] == event_id])
    for _, proof in backward_chain(("in_calendar", event_id, student_id), facts, RELEVANCE_RULES):
        return proof
    return None


# ---------------------------------------------------------------------------
# 3. Avertizări și situații problematice
# ---------------------------------------------------------------------------
DEADLINE_CATEGORIES = {"test", "examen", "proiect", "administrativ"}
EVALUATION_CATEGORIES = {"test", "examen"}
BUSY_DAY_THRESHOLD = 3

WARNING_RULES = [
    Rule("W1_doua_examene_aceeasi_zi",
         [("category", "?a", "examen"), ("category", "?b", "examen"), ("same_day", "?a", "?b")],
         ("warning", "exam_conflict", "?a", "?b"),
         "DACĂ două examene sunt programate în aceeași zi, ATUNCI studentul primește o avertizare."),
    Rule("W2_evaluari_aceeasi_zi",
         [("is_evaluation", "?a"), ("is_evaluation", "?b"), ("same_day", "?a", "?b")],
         ("warning", "possible_conflict", "?a", "?b"),
         "DACĂ două evaluări (test/examen) cad în aceeași zi, ATUNCI se semnalează un posibil conflict.",
         where=None),
    Rule("W3_termen_maine",
         [("is_deadline", "?e"), ("due_tomorrow", "?e")], ("urgent", "?e"),
         "DACĂ un termen este mâine, ATUNCI evenimentul este considerat urgent."),
    Rule("W4_test_in_vacanta",
         [("category", "?e", "test"), ("in_vacation", "?e")], ("anomaly", "test_in_vacation", "?e"),
         "DACĂ un test este programat în timpul unei vacanțe, ATUNCI se semnalează o posibilă anomalie."),
    Rule("W5_zi_aglomerata",
         [("busy_day", "?d")], ("warning", "concentration", "?d"),
         f"DACĂ într-o zi sunt cel puțin {BUSY_DAY_THRESHOLD} sarcini, ATUNCI se semnalează concentrarea lor."),
]


def _event_facts(events, today, year=None):
    tasks = [e for e in events if e["category"] not in ("vacanta", "sesiune") and not e.get("boundary")]
    facts = []
    by_day = defaultdict(list)
    tomorrow = today + timedelta(days=1) if today else None
    for e in tasks:
        day = to_date(e["date"])
        by_day[day].append(e["event_id"])
        facts.append(("category", e["event_id"], e["category"]))
        if e["category"] in DEADLINE_CATEGORIES:
            facts.append(("is_deadline", e["event_id"]))
        if e["category"] in EVALUATION_CATEGORIES:
            facts.append(("is_evaluation", e["event_id"]))
        if tomorrow and day == tomorrow:
            facts.append(("due_tomorrow", e["event_id"]))
        if is_in_vacation(day, year):
            facts.append(("in_vacation", e["event_id"]))
    for day, ids in by_day.items():
        for a, b in combinations(sorted(ids), 2):
            facts.append(("same_day", a, b))
        if len(ids) >= BUSY_DAY_THRESHOLD:
            facts.append(("busy_day", day.isoformat()))
    return facts


def detect_conflicts(events: list, today=None, year=None) -> list:
    """Funcția comună din convenție: lista evenimentelor -> lista avertizărilor (cu explicație)."""
    today = to_date(today) if today else None
    by_id = {e["event_id"]: e for e in events}
    facts, trace = forward_chain(FactBase(_event_facts(events, today, year)), WARNING_RULES)
    explanations = {r.name: r.explanation for r in WARNING_RULES}
    warnings = []
    exam_pairs = {(f[2], f[3]) for f in facts.query("warning") if f[1] == "exam_conflict"}

    for step in trace:
        fact, rule = step["fact"], step["rule"]
        if fact[0] == "warning" and fact[1] == "exam_conflict":
            a, b = by_id[fact[2]], by_id[fact[3]]
            warnings.append(_w("ridicată", f"Două examene în aceeași zi ({format_date_ro(a['date'])}): "
                                           f"{a['title']} și {b['title']}.", [a, b], rule, explanations))
        elif fact[0] == "warning" and fact[1] == "possible_conflict":
            if (fact[2], fact[3]) in exam_pairs:
                continue          # deja acoperit de W1, mai specific
            a, b = by_id[fact[2]], by_id[fact[3]]
            warnings.append(_w("medie", f"Două evaluări în aceeași zi ({format_date_ro(a['date'])}): "
                                        f"{a['title']} și {b['title']}.", [a, b], rule, explanations))
        elif fact[0] == "urgent":
            e = by_id[fact[1]]
            warnings.append(_w("ridicată", f"Urgent, termen mâine: {e['title']}.", [e], rule, explanations))
        elif fact[0] == "anomaly":
            e = by_id[fact[2]]
            warnings.append(_w("medie", f"Posibilă anomalie: testul „{e['title']}” este în vacanță "
                                        f"({format_date_ro(e['date'])}).", [e], rule, explanations))
        elif fact[0] == "warning" and fact[1] == "concentration":
            day = fact[2]
            same = [e for e in events if e["date"] == day and e["category"] not in ("vacanta", "sesiune")
                    and not e.get("boundary")]
            warnings.append(_w("medie", f"Zi aglomerată ({format_date_ro(day)}): {len(same)} sarcini.",
                               same, rule, explanations))
    order = {"ridicată": 0, "medie": 1}
    return sorted(warnings, key=lambda w: (order[w["severity"]], w["date"]))


def _w(severity, message, events, rule, explanations):
    return {"severity": severity, "message": message, "event_ids": [e["event_id"] for e in events],
            "date": min(e["date"] for e in events), "rule": rule, "explanation": explanations[rule]}


# ---------------------------------------------------------------------------
# 4. Clasificarea simbolică (reguli lexicale)
# Cuvintele-cheie provin din vocabularul domeniului (deciziile echipei),
# NU din setul de testare. Textul e normalizat: litere mici, fără diacritice.
# ---------------------------------------------------------------------------
LEXICAL_RULES = {
    "examen": ["examen", "evaluare finala", "evaluarea finala", "proba scrisa", "evaluare de semestru",
               "evaluarea de semestru", "oral", "licenta", "nota finala"],
    "test": ["partial", "evaluare intermediara", "evaluarea intermediara", "verificare pe parcurs",
             "verificarea pe parcurs", "lucrare scrisa", "test", "quiz", "seminar"],
    "proiect": ["proiect", "aplicatie", "aplicatiei", "cod sursa", "codul sursa", "raport", "prezentare",
                "prezentarea", "livrabil", "documentatie", "tema", "demo"],
    "sesiune": ["sesiune", "sesiunea", "reprogramare", "restanta"],
    "vacanta": ["vacanta", "zi libera", "sarbatoare", "liber"],
    "administrativ": ["activitate didactica", "festivitate", "bobocului", "inscriere", "taxa",
                      "secretariat", "cerere", "carnet"],
    "extracurricular": ["hackathon", "workshop", "atelier", "conferinta", "voluntariat", "targ",
                        "competitie", "turneu", "club", "webinar", "concurs"],
    "personal": ["ziua lui", "aniversare", "chirie", "intretinere", "cumparaturi", "acasa", "sala",
                 "alergare", "prieten", "programare la", "abonament", "cina", "iesire"],
}
# Rezolvarea conflictelor: la punctaj egal câștigă categoria mai specifică
PRIORITY = ["examen", "test", "proiect", "sesiune", "vacanta", "administrativ", "extracurricular", "personal"]
DEFAULT_CATEGORY = "personal"


def classify_by_rules(title: str, description: str = "", explain: bool = False):
    """
    DACĂ textul conține un cuvânt-cheie al categoriei C, ATUNCI C primește puncte
    (2 în titlu, 1 în descriere). Se alege categoria cu cele mai multe puncte.
    """
    title_n = f" {strip_diacritics(title).lower()} "
    desc_n = f" {strip_diacritics(description or '').lower()} "
    scores, matched = defaultdict(int), defaultdict(list)
    for category, keywords in LEXICAL_RULES.items():
        for kw in keywords:
            if kw in title_n:
                scores[category] += 2
                matched[category].append(kw)
            elif kw in desc_n:
                scores[category] += 1
                matched[category].append(kw)
    if scores:
        best = max(scores.values())
        category = next(c for c in PRIORITY if scores.get(c) == best)
    else:
        category = DEFAULT_CATEGORY
    if explain:
        return category, dict(matched)
    return category