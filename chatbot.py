"""
PERSOANA 3 - Perspectiva GE: asistent conversațional în limba română.

Arhitectură: un singur LLM conectat la funcții Python prin function calling.
Rulează LOCAL, prin Ollama (https://ollama.com), modelul din settings.OLLAMA_MODEL.

Reguli:
- răspunsuri exclusiv factuale, din rezultatele funcțiilor (nu inventează);
- doar citire: asistentul nu poate modifica datele;
- identitatea studentului vine din sesiunea aplicației, nu de la LLM;
- păstrează contextul conversației (istoric + ultima intenție).

Dacă Ollama nu rulează, asistentul folosește un mod de rezervă bazat pe reguli
(detectează intenția și referințele temporale), ca demonstrația să meargă oricum.
"""
import json
import re
from datetime import date, timedelta

from config import settings
from config.calendar_utils import MONTHS_RO, format_date_ro, strip_diacritics, to_date

# ---------------------------------------------------------------------------
# Funcțiile (tools) puse la dispoziția LLM-ului
# ---------------------------------------------------------------------------
TOOLS = [
    {"type": "function", "function": {
        "name": "search_events",
        "description": "Caută evenimentele din calendarul studentului într-un interval, opțional pe o categorie.",
        "parameters": {"type": "object", "properties": {
            "start_date": {"type": "string", "description": "Data de început, YYYY-MM-DD"},
            "end_date": {"type": "string", "description": "Data de sfârșit, YYYY-MM-DD"},
            "category": {"type": "string", "enum": settings.CATEGORIES,
                         "description": "Categoria evenimentelor (opțional)"}},
            "required": ["start_date", "end_date"]}}},
    {"type": "function", "function": {
        "name": "upcoming_deadlines",
        "description": "Termenele (teste, examene, proiecte, termene administrative) din următoarele N zile.",
        "parameters": {"type": "object", "properties": {
            "days": {"type": "integer", "description": "Numărul de zile de la azi"}},
            "required": ["days"]}}},
    {"type": "function", "function": {
        "name": "academic_periods",
        "description": "Vacanțele, sesiunile și zilele libere ale studentului, cu data de început și de sfârșit.",
        "parameters": {"type": "object", "properties": {
            "kind": {"type": "string", "enum": ["vacanta", "sesiune", "toate"]}},
            "required": ["kind"]}}},
    {"type": "function", "function": {
        "name": "get_warnings",
        "description": "Avertizările: examene în aceeași zi, termene de mâine, zile aglomerate, anomalii.",
        "parameters": {"type": "object", "properties": {
            "start_date": {"type": "string", "description": "YYYY-MM-DD (opțional)"},
            "end_date": {"type": "string", "description": "YYYY-MM-DD (opțional)"}}}}},
    {"type": "function", "function": {
        "name": "weekly_workload",
        "description": "Nivelul de încărcare academică (cluster K-means) al săptămânii care conține data dată.",
        "parameters": {"type": "object", "properties": {
            "date": {"type": "string", "description": "O zi din săptămână, YYYY-MM-DD"}},
            "required": ["date"]}}},
]


def _event_view(e: dict) -> dict:
    return {"data": e["date"], "zi": format_date_ro(e["date"]), "titlu": e["title"],
            "categorie": settings.CATEGORY_LABELS[e["category"]], "descriere": e["description"],
            "disciplina": e.get("subject_name")}


def execute_tool(name: str, args: dict, student_id: str, today: date, service) -> dict:
    """Execută o funcție în numele studentului autentificat. Nicio funcție nu modifică datele."""
    args = args or {}
    if name == "search_events":
        category = args.get("category")
        events = service.events(student_id, args.get("start_date"), args.get("end_date"),
                                [category] if category else None)
        return {"interval": [args.get("start_date"), args.get("end_date")], "numar": len(events),
                "evenimente": [_event_view(e) for e in events]}
    if name == "upcoming_deadlines":
        days = int(args.get("days", 7))
        events = service.upcoming(student_id, today, days)
        return {"de_la": today.isoformat(), "zile": days, "numar": len(events),
                "termene": [_event_view(e) for e in events]}
    if name == "academic_periods":
        kind = args.get("kind", "toate")
        periods = service.periods(student_id, None if kind == "toate" else kind)
        result = {"perioade": [{"nume": p["name"], "inceput": p.get("start"), "sfarsit": p.get("end")}
                               for p in periods if p["category"] in ("vacanta", "sesiune")]}
        if kind in ("vacanta", "toate"):
            result["zile_libere"] = [_event_view(e) for e in service.events(student_id, categories=["vacanta"])
                                     if not e.get("period_id")]
        return result
    if name == "get_warnings":
        warnings = service.warnings(student_id, today, args.get("start_date"), args.get("end_date"))
        return {"numar": len(warnings), "avertizari": [{"gravitate": w["severity"], "mesaj": w["message"],
                                                        "regula": w["explanation"]} for w in warnings]}
    if name == "weekly_workload":
        w = service.workload(student_id, args.get("date") or today.isoformat())
        return {"saptamana": [w["week_start"], w["week_end"]], "cluster": w["cluster"],
                "interpretare": w["label"], "total_sarcini": w["total_tasks"], "detalii": w["features"]}
    return {"eroare": f"Funcție necunoscută: {name}"}


# ---------------------------------------------------------------------------
# Modul LLM (Ollama)
# ---------------------------------------------------------------------------
def system_prompt(profile: dict, today: date) -> str:
    return (
        "Ești asistentul calendarului academic pentru studenții CSIE (ASE București). "
        "Răspunzi DOAR în limba română, scurt și clar. "
        f"Azi este {format_date_ro(today)} ({today.isoformat()}). "
        f"Studentul autentificat: {profile['student_id']}, {profile['specialization_name']}, "
        f"anul {profile['year_number']}, grupa {profile['group']}. "
        "Pentru orice informație despre calendar apelezi funcțiile disponibile; transformi singur "
        "referințele temporale (mâine, săptămâna viitoare, în decembrie) în date YYYY-MM-DD. "
        "Folosești exclusiv informațiile întoarse de funcții. Dacă nu găsești nimic, spui asta. "
        "Nu inventa evenimente, date sau note. Nu poți adăuga, modifica sau șterge evenimente; "
        "dacă ți se cere, explici că asistentul are doar acces de citire."
    )


def ollama_available() -> bool:
    try:
        import ollama
        ollama.Client(host=settings.OLLAMA_HOST, timeout=2).list()
        return True
    except Exception:
        return False


def _chat_llm(question, student_id, today, history, service) -> str:
    import ollama
    client = ollama.Client(host=settings.OLLAMA_HOST, timeout=120)
    messages = [{"role": "system", "content": system_prompt(service.profile(student_id), today)}]
    messages += history[-10:]
    messages.append({"role": "user", "content": question})
    for _ in range(settings.CHAT_MAX_TOOL_ROUNDS + 1):
        response = client.chat(model=settings.OLLAMA_MODEL, messages=messages, tools=TOOLS,
                               options={"temperature": 0})
        message = response.message
        if not message.tool_calls:
            return message.content or "Nu am găsit un răspuns."
        messages.append(message)
        for call in message.tool_calls:
            result = execute_tool(call.function.name, dict(call.function.arguments), student_id, today, service)
            messages.append({"role": "tool", "content": json.dumps(result, ensure_ascii=False),
                             "tool_name": call.function.name})
    return "Nu am reușit să formulez un răspuns. Încearcă o întrebare mai simplă."


# ---------------------------------------------------------------------------
# Modul de rezervă, bazat pe reguli (fără LLM)
# ---------------------------------------------------------------------------
CATEGORY_WORDS = [
    ("examen", ["examen", "examene", "examenul", "examenele"]),
    ("test", ["test", "teste", "testul", "partial", "partiale", "partialul", "lucrare"]),
    ("proiect", ["proiect", "proiecte", "proiectul", "predare", "tema", "teme"]),
    ("extracurricular", ["extracurricular", "hackathon", "workshop", "conferint", "voluntariat"]),
    ("personal", ["personal", "personale"]),
    ("administrativ", ["administrativ"]),
]


def _month_range(month: int):
    year = settings.CALENDAR_START.year if month >= 9 else settings.CALENDAR_START.year + 1
    start = date(year, month, 1)
    end = (date(year + (month == 12), month % 12 + 1, 1)) - timedelta(days=1)
    return start, end


def parse_time_range(q: str, today: date):
    """Interpretează referințele temporale din întrebare (text normalizat, fără diacritice)."""
    monday = today - timedelta(days=today.weekday())
    if "poimaine" in q:
        d = today + timedelta(days=2)
        return d, d
    if re.search(r"\bmaine\b", q):
        d = today + timedelta(days=1)
        return d, d
    if re.search(r"\b(azi|astazi)\b", q):
        return today, today
    if re.search(r"saptamana (viitoare|urmatoare)", q):
        return monday + timedelta(days=7), monday + timedelta(days=13)
    if re.search(r"saptamana (asta|aceasta|curenta)|saptamana asta", q):
        return monday, monday + timedelta(days=6)
    m = re.search(r"urmatoarele (\d+) zile", q)
    if m:
        return today, today + timedelta(days=int(m.group(1)))
    if re.search(r"luna (viitoare|urmatoare)", q):
        nxt = (today.replace(day=1) + timedelta(days=32)).replace(day=1)
        return _month_range(nxt.month)
    if re.search(r"luna (asta|aceasta|curenta)", q):
        return _month_range(today.month)
    for i, name in enumerate(MONTHS_RO, start=1):
        if re.search(rf"\b{strip_diacritics(name)}\b", q):
            return _month_range(i)
    m = re.search(r"\b(\d{1,2})[./](\d{1,2})(?:[./](\d{4}))?\b", q)
    if m:
        dd, mm = int(m.group(1)), int(m.group(2))
        yyyy = int(m.group(3)) if m.group(3) else _month_range(mm)[0].year
        try:
            d = date(yyyy, mm, dd)
            return d, d
        except ValueError:
            pass
    return None


def detect_intent(q: str):
    if re.search(r"\b(salut|buna|hello|hei|ajutor|ce poti|ce stii)\b", q):
        return "help", None
    if re.search(r"(adauga|sterge|modifica|schimba|muta)\b", q):
        return "readonly", None
    if re.search(r"(conflict|suprapun|avertiz|aceeasi zi|urgent|problem)", q):
        return "warnings", None
    if re.search(r"(incarc|aglomerat|ocupat|cat de plin|cat de greu)", q):
        return "workload", None
    if "vacant" in q or "zi libera" in q or "zile libere" in q:
        return "periods", "vacanta"
    if "sesiun" in q and not re.search(r"examen", q):
        return "periods", "sesiune"
    if re.search(r"(termen|deadline|de predat|de dat)", q):
        return "deadlines", None
    for category, words in CATEGORY_WORDS:
        if any(re.search(rf"\b{w}", q) for w in words):
            return "events", category
    if re.search(r"(ce am|ce evenimente|program|calendar)", q):
        return "events", None
    return None, None


def _format_events(events, empty_text, limit=15):
    if not events:
        return empty_text
    lines = [f"- {format_date_ro(e['date'])}: {e['title']} ({settings.CATEGORY_LABELS[e['category']]})"
             for e in events[:limit]]
    more = f"\n...și încă {len(events) - limit}." if len(events) > limit else ""
    return "\n".join(lines) + more


def _range_text(rng):
    start, end = rng
    if start == end:
        return format_date_ro(start)
    return f"{start.strftime('%d.%m.%Y')} - {end.strftime('%d.%m.%Y')}"


def _chat_rules(question, student_id, today, state, service) -> str:
    q = strip_diacritics(question.lower())
    intent, arg = detect_intent(q)
    time_range = parse_time_range(q, today)
    follow_up = bool(re.match(r"^\s*(si|dar|iar)\b", q))

    # Context: o întrebare de tipul "și săptămâna viitoare?" reia intenția anterioară
    if intent is None and (time_range or follow_up) and state.get("intent"):
        intent, arg = state["intent"], state.get("arg")
    if time_range is None and follow_up and state.get("range"):
        time_range = state["range"]
    if intent is None:
        return ("Nu sunt sigur ce cauți. Poți întreba, de exemplu: „Ce examene am în ianuarie?”, "
                "„Ce termene am săptămâna asta?”, „Când începe vacanța?”, „Am conflicte?” sau "
                "„Cât de încărcată e săptămâna viitoare?”")
    state.update({"intent": intent, "arg": arg, "range": time_range})

    if intent == "help":
        return ("Salut! Pot căuta în calendarul tău examene, teste, proiecte, vacanțe și sesiuni, "
                "termenele apropiate, conflictele din aceeași zi și nivelul de încărcare al unei săptămâni.")
    if intent == "readonly":
        return ("Am doar acces de citire, nu pot modifica evenimente. "
                "Evenimentele personale le poți adăuga din pagina „Evenimente personale”.")
    if intent == "warnings":
        start, end = time_range or (today, today + timedelta(days=60))
        res = execute_tool("get_warnings", {"start_date": start.isoformat(), "end_date": end.isoformat()},
                           student_id, today, service)
        if not res["numar"]:
            return f"Nu am găsit avertizări în intervalul {_range_text((start, end))}."
        lines = [f"- [{w['gravitate']}] {w['mesaj']}" for w in res["avertizari"][:10]]
        return f"Am găsit {res['numar']} avertizări ({_range_text((start, end))}):\n" + "\n".join(lines)
    if intent == "workload":
        day = (time_range or (today, today))[0]
        res = execute_tool("weekly_workload", {"date": day.isoformat()}, student_id, today, service)
        start, end = to_date(res["saptamana"][0]), to_date(res["saptamana"][1])
        return (f"Săptămâna {_range_text((start, end))}: {res['interpretare']} "
                f"({res['total_sarcini']} sarcini, cluster {res['cluster']}).")
    if intent == "periods":
        res = execute_tool("academic_periods", {"kind": arg}, student_id, today, service)
        periods = [p for p in res["perioade"] if not time_range or (
            p["sfarsit"] and to_date(p["sfarsit"]) >= time_range[0] and to_date(p["inceput"]) <= time_range[1])]
        upcoming = [p for p in periods if p["sfarsit"] and to_date(p["sfarsit"]) >= today]
        shown = upcoming or periods
        if not shown:
            return "Nu am găsit perioade de acest tip în calendarul tău."
        lines = [f"- {p['nume']}: {to_date(p['inceput']).strftime('%d.%m.%Y')} - "
                 f"{to_date(p['sfarsit']).strftime('%d.%m.%Y')}" for p in shown]
        return "Perioadele din calendarul tău:\n" + "\n".join(lines)
    if intent == "deadlines":
        start, end = time_range or (today, today + timedelta(days=7))
        events = [e for e in service.events(student_id, start, end, ["test", "examen", "proiect", "administrativ"])
                  if not e.get("boundary")]
        return f"Termenele tale ({_range_text((start, end))}):\n" + _format_events(
            events, "Nu ai termene în acest interval.")
    # intent == "events"
    categories = [arg] if arg else None
    if time_range is None:
        start, end = today, settings.CALENDAR_END
        events = service.events(student_id, start, end, categories)
        events = [e for e in events if not e.get("boundary")]
        if re.search(r"\b(urmator|urmatorul|urmatoarea|primul|prima|cand)\b", q):
            events = events[:1]
            return _format_events(events, "Nu mai ai evenimente de acest tip anul acesta.")
        label = settings.CATEGORY_LABELS[arg].lower() + "e" if arg else "evenimente"
        return f"Următoarele {label} din calendarul tău:\n" + _format_events(events, "Nu am găsit nimic.")
    events = [e for e in service.events(student_id, *time_range, categories) if not e.get("boundary")]
    what = settings.CATEGORY_LABELS[arg].lower() if arg else "evenimente"
    return f"Rezultate ({what}, {_range_text(time_range)}):\n" + _format_events(
        events, "Nu ai nimic de acest tip în intervalul cerut.")


# ---------------------------------------------------------------------------
# Funcția comună din convenție
# ---------------------------------------------------------------------------
def chat(question: str, user: dict, context: dict) -> str:
    """
    question: întrebarea în limba română
    user:     {"student_id": ..., "role": "student"}  (din sesiunea aplicației)
    context:  {"history": [...], "state": {...}, "today": date, "service": CalendarService,
               "mode": "auto" | "llm" | "rules"}
    """
    if user.get("role") != "student":
        return "Asistentul este disponibil momentan doar pentru studenți."
    student_id = user["student_id"]
    today = to_date(context.get("today") or date.today())
    service = context["service"]
    history = context.setdefault("history", [])
    state = context.setdefault("state", {})
    mode = context.get("mode", "auto")

    use_llm = mode == "llm" or (mode == "auto" and ollama_available())
    if use_llm:
        try:
            answer = _chat_llm(question, student_id, today, history, service)
            context["last_mode"] = "llm"
        except Exception as exc:     # modelul lipsește, timeout etc.
            answer = _chat_rules(question, student_id, today, state, service)
            context["last_mode"] = f"reguli (LLM indisponibil: {type(exc).__name__})"
    else:
        answer = _chat_rules(question, student_id, today, state, service)
        context["last_mode"] = "reguli"

    history.append({"role": "user", "content": question})
    history.append({"role": "assistant", "content": answer})
    return answer