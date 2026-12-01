"""
Interfața web locală (Streamlit) - Smart Academic Calendar CSIE.

Pornire:  streamlit run web_app/app.py
Necesită: python run_pipeline.py rulat o dată înainte.

Designul (sticlă lichidă + neon) stă în web_app/theme.py și .streamlit/config.toml.
Autentificarea reală ține de F4; aici utilizatorul își alege profilul sintetic.
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

sys.path.append(str(Path(__file__).resolve().parent.parent))
from ai_models.chatbot import chat, ollama_available  # noqa: E402
from ai_models.classification import get_model as get_classifier  # noqa: E402
from ai_models.rule_engine import prove_in_calendar  # noqa: E402
from config import settings  # noqa: E402
from config.calendar_utils import MONTHS_RO, WEEKDAYS_RO, read_csv, to_date  # noqa: E402
from web_app import theme as ui  # noqa: E402
from web_app.backend import CalendarService  # noqa: E402
from web_app.notifications import notification_text  # noqa: E402

st.set_page_config(page_title="CSIE // Smart Calendar", page_icon="◢", layout="wide")
ui.inject()
ui.fx()

REQUIRED = [settings.PROCESSED_DIR / "all_events.csv", settings.MODELS_DIR / "workload_kmeans.joblib",
            settings.MODELS_DIR / "event_classifier.joblib"]
if not all(p.exists() for p in REQUIRED):
    ui.empty("SISTEM NEINIȚIALIZAT", "Rulează mai întâi în terminal:  python run_pipeline.py")
    st.stop()


@st.cache_resource
def get_service():
    return CalendarService()


service = get_service()
NAV = ["Calendarul meu", "Asistent", "Avertizări", "Încărcare academică", "Notificări",
       "Evenimente personale", "Clasificare (RI vs SV)"]
NAV_ICONS = {"Calendarul meu": "◈", "Asistent": "◉", "Avertizări": "△", "Încărcare academică": "▤",
             "Notificări": "◎", "Evenimente personale": "✚", "Clasificare (RI vs SV)": "⇄"}


def pretty_day(day) -> str:
    day = to_date(day)
    return f"{WEEKDAYS_RO[day.weekday()]} {day.day} {MONTHS_RO[day.month - 1]}"


def events_table(events):
    return pd.DataFrame([{
        "Data": e["date"], "Categorie": settings.CATEGORY_LABELS[e["category"]], "Titlu": e["title"],
        "Descriere": e["description"], "Disciplină": e.get("subject_name") or "", "ID": e["event_id"],
    } for e in events])


# =================================================================== SIDEBAR
with st.sidebar:
    ui.brand()
    role = st.selectbox("Rol", ["Student", "Profesor", "Administrator"])
    default_today = date.today() if settings.CALENDAR_START <= date.today() <= settings.CALENDAR_END \
        else date(2026, 12, 1)
    today = st.date_input("Data de azi (simulare)", default_today, min_value=settings.CALENDAR_START,
                          max_value=settings.CALENDAR_END, format="DD.MM.YYYY")

# ================================================================== PROFESOR
if role == "Profesor":
    teachers = read_csv(settings.REFERENCE_DIR / "teachers.csv").set_index("teacher_id")["display_name"]
    with st.sidebar:
        teacher_id = st.selectbox("Profil", teachers.index, format_func=lambda t: f"{t} · {teachers[t]}")
    ui.page_transition(f"prof:{teacher_id}", "Panou profesor")
    own = sorted((e for e in service.kg.events.values() if e.get("created_by") == teacher_id),
                 key=lambda e: e["date"])
    for e in own:
        subject = e.get("subject_id")
        e["subject_name"] = service.kg.graph.nodes[subject]["name"] if subject in service.kg.graph else None
    ui.hero("panou cadru didactic", teacher_id, f"{teachers[teacher_id]} · {len(own)} evenimente introduse",
            f"<b>{today:%d.%m.%Y}</b><br>rol: profesor")
    ui.metrics([(settings.CATEGORY_LABELS[c], sum(e["category"] == c for e in own), "evenimente", ui.color(c))
                for c in ("test", "examen", "proiect")])
    ui.section("Evenimentele mele", f"{len(own)} total")
    ui.timeline(own, today)
    ui.note("Adăugarea evenimentelor pentru grupe și serii din interfață e planificată pentru F4.")
    st.stop()

# ============================================================= ADMINISTRATOR
if role == "Administrator":
    ui.page_transition("admin", "Panou administrator")
    report = json.loads((settings.PROCESSED_DIR / "cleaning_report.json").read_text(encoding="utf-8"))
    out = report["output"]
    ui.hero("panou administrator", "Control", "Calendarul oficial ASE, datele echipei și raportul de curățare",
            f"<b>{today:%d.%m.%Y}</b><br>rol: administrator")
    ui.metrics([("Evenimente", out["events"], "după curățare", "#05d9e8"),
                ("Oficiale", out["official"], "HS ASE 90/2026", "#39ff88"),
                ("Sintetice", out["synthetic"], "seed 42", "#ff2a6d"),
                ("Eliminate", out["removed_total"], "la curățare", "#f9f002")])
    ui.section("Evenimente pe categorii")
    cats = pd.DataFrame({"categorie": [settings.CATEGORY_LABELS[c] for c in out["by_category"]],
                         "n": list(out["by_category"].values()),
                         "culoare": [ui.color(c) for c in out["by_category"]]})
    chart = alt.Chart(cats).mark_bar(cornerRadiusEnd=6, height=18).encode(
        x=alt.X("n:Q", title=None), y=alt.Y("categorie:N", sort="-x", title=None),
        color=alt.Color("culoare:N", scale=None), tooltip=["categorie", "n"])
    st.altair_chart(chart.configure(background="transparent").configure_view(stroke=None)
                    .configure_axis(labelColor="#8b93b8", gridColor="#ffffff14", domain=False, tickColor="#ffffff14"),
                    use_container_width=True)
    ui.section("Raportul de curățare")
    st.json(report, expanded=False)
    ui.note("Gestionarea conturilor și a calendarului oficial din interfață e planificată pentru F4.")
    st.stop()

# =================================================================== STUDENT
with st.sidebar:
    student_id = st.selectbox("Profil student", service.student_ids(),
                              format_func=lambda s: f"{s} · {service.profile(s)['group'][3:]}")
    profile = service.profile(student_id)
    ui.profile_card(profile)
    page = st.radio("Navigare", NAV, format_func=lambda p: f"{NAV_ICONS[p]}  {p}")

ui.page_transition(f"{student_id}:{page}", page)
week = service.workload(student_id, today)
side = (f"<b>{pretty_day(today)}</b><br>săpt. {to_date(week['week_start']):%d.%m} - "
        f"{to_date(week['week_end']):%d.%m}<br>{ui.esc(profile['group'][3:])}")

# ------------------------------------------------------------------ CALENDAR
if page == "Calendarul meu":
    all_events = service.events(student_id)
    upcoming = [e for e in all_events if to_date(e["date"]) >= today and not e.get("boundary")]
    next_exam = next((e for e in upcoming if e["category"] == "examen"), None)
    next_event = upcoming[0] if upcoming else None
    warnings = service.warnings(student_id, today, today)

    ui.hero("calendar personalizat", "Calendarul meu",
            f"{ui.esc(profile['specialization_name'])} · anul {profile['year_number']}", side)
    ui.metrics([
        ("Următorul", to_date(next_event["date"]).strftime("%d.%m") if next_event else "-",
         next_event["title"] if next_event else "nimic programat", "#05d9e8"),
        ("Termene · 7 zile", len(service.upcoming(student_id, today, 7)), "teste, examene, proiecte", "#f9f002"),
        ("Următorul examen", to_date(next_exam["date"]).strftime("%d.%m") if next_exam else "-",
         next_exam["title"] if next_exam else "niciun examen", "#ff2a6d"),
        ("Avertizări", len(warnings), "conflicte și termene urgente", "#a78bfa"),
    ])

    f1, f2, f3 = st.columns([3, 2, 2])
    cats = f1.multiselect("Categorii", settings.CATEGORIES, default=settings.CATEGORIES,
                          format_func=lambda c: settings.CATEGORY_LABELS[c])
    period = f2.selectbox("Interval", ["De azi înainte", "Săptămâna asta", "Luna asta", "Tot anul"])
    view = f3.radio("Afișare", ["Cronologie", "Tabel"], horizontal=True)
    show_markers = st.toggle("Arată începuturile și sfârșiturile de perioade (vacanțe, sesiuni)", value=True)

    filtered = [e for e in all_events if e["category"] in cats and (show_markers or not e.get("boundary"))]
    if period == "De azi înainte":
        filtered = [e for e in filtered if to_date(e["date"]) >= today]
    elif period == "Săptămâna asta":
        filtered = [e for e in filtered if week["week_start"] <= e["date"] <= week["week_end"]]
    elif period == "Luna asta":
        filtered = [e for e in filtered if (to_date(e["date"]).year, to_date(e["date"]).month)
                    == (today.year, today.month)]

    ui.section("Evenimente", f"{len(filtered)} rezultate")
    if view == "Cronologie":
        ui.timeline(filtered, today)
    elif filtered:
        st.dataframe(events_table(filtered), hide_index=True, use_container_width=True, height=460)
    else:
        ui.empty("NICIUN SEMNAL", "Nu există evenimente pentru filtrele alese.")

    if filtered:
        with st.expander("◇  De ce văd acest eveniment?  ·  graf de cunoștințe + înlănțuire înapoi"):
            chosen = st.selectbox("Eveniment", [e["event_id"] for e in filtered],
                                  format_func=lambda i: f"{i} · {service.kg.events[i]['title']}")
            st.markdown("**Drumul în graf:**  " + "  →  ".join(f"`{n}`" for n in service.explain(student_id, chosen)))
            proof = prove_in_calendar(service.kg, student_id, chosen)
            if proof:
                lines = [f"{'FAPT ' if s[0] == 'fapt' else 'REGULĂ'}  {s[1] if s[0] == 'fapt' else s[1] + '  ⇒  ' + str(s[2])}"
                         for s in proof]
                st.code("\n".join(lines), language=None)

# ------------------------------------------------------------------ ASISTENT
elif page == "Asistent":
    llm_on = ollama_available()
    ui.chat_header(llm_on, settings.OLLAMA_MODEL)
    mode = st.radio("Mod", ["auto", "llm", "rules"], horizontal=True, label_visibility="collapsed",
                    format_func={"auto": "Automat", "llm": "LLM local", "rules": "Reguli"}.get)

    key = f"chat_{student_id}"
    if key not in st.session_state:
        st.session_state[key] = {"history": [], "state": {}}
    ctx = st.session_state[key]
    ctx.update({"service": service, "today": today, "mode": mode})
    welcome = (f"Salut, **{ui.callsign(student_id)}**! Sunt ORA și văd calendarul grupei {profile['group'][3:]}.\n"
               "Te ajut cu examene, termene, vacanțe, conflicte și încărcarea săptămânii. Ce vrei să afli?")

    pending = None
    if not ctx["history"]:
        ui.section("Încearcă", "sugestii")
        suggestions = ["Ce examene am în ianuarie?", "Ce termene am săptămâna asta?",
                       "Când începe vacanța?", "Am conflicte?"]
        for col, text in zip(st.columns(len(suggestions)), suggestions):
            if col.button(text, use_container_width=True):
                pending = text
    else:
        ui.section("Conversație", "contextul se păstrează")

    log = st.empty()
    question = st.chat_input("Scrie-i lui ORA... ex.: Ce am săptămâna viitoare?") or pending
    if question:
        preview = ctx["history"] + [{"role": "user", "content": question}]
        log.markdown(ui.chat_log_html(preview, student_id, thinking=True), unsafe_allow_html=True)
        answer = chat(question, {"student_id": student_id, "role": "student"}, ctx)
        log.markdown(ui.chat_log_html(ctx["history"], student_id, fresh=True), unsafe_allow_html=True)
        ui.note(f"mod folosit: {ctx.get('last_mode')}")
    else:
        log.markdown(ui.chat_log_html(ctx["history"], student_id, welcome=welcome), unsafe_allow_html=True)
    if ctx["history"] and st.button("↺  Conversație nouă"):
        st.session_state[key] = {"history": [], "state": {}}
        st.rerun()

# ---------------------------------------------------------------- AVERTIZĂRI
elif page == "Avertizări":
    only_future = st.sidebar.toggle("Doar de azi înainte", value=True)
    warnings = service.warnings(student_id, today, today if only_future else None)
    high = sum(w["severity"] == "ridicată" for w in warnings)
    ui.hero("sistem de reguli · înlănțuire înainte", "Avertizări",
            "Examene în aceeași zi, termene de mâine, zile aglomerate, anomalii.", side)
    ui.metrics([("Total", len(warnings), "avertizări active", "#a78bfa"),
                ("Ridicate", high, "necesită atenție", "#ff2a6d"),
                ("Medii", len(warnings) - high, "de verificat", "#f9f002")])
    ui.section("Semnale", "reguli DACĂ-ATUNCI")
    if not warnings:
        ui.empty("TOTUL E CURAT", "Nicio avertizare în intervalul ales.")
    for w in warnings:
        ui.alert(w["message"], f"{w['rule']} · {w['explanation']}", w["severity"])

# ----------------------------------------------------------------- ÎNCĂRCARE
elif page == "Încărcare academică":
    ui.hero("analiză k-means · săptămânal", "Încărcare",
            "Cât de plină e săptămâna, după evenimentele din calendar.", side)
    ui.load_gauge(week)
    series = service.workload_series(student_id)
    series["curenta"] = series["week_id"] == to_date(week["week_start"])
    series["săptămâna"] = series["week_id"].apply(lambda d: d.strftime("%d.%m.%Y"))
    series["eticheta"] = series["week_id"].apply(lambda d: d.strftime("%d.%m"))
    ui.section("Tot anul universitar", f"{len(series)} săptămâni")
    palette = ["#3a3f63", "#05d9e8", "#f9f002", "#ff2a6d", "#a78bfa", "#39ff88", "#ff9f1c", "#4d8bff"]
    labels = sorted(series["label"].unique(), key=lambda l: (l != "săptămână fără sarcini", l))
    bars = alt.Chart(series).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4, opacity=0.9).encode(
        x=alt.X("eticheta:O", title=None, sort=None, axis=alt.Axis(labelAngle=-50, labelOverlap="greedy")),
        y=alt.Y("total_tasks:Q", title="sarcini", axis=alt.Axis(tickMinStep=1)),
        color=alt.Color("label:N", title=None, scale=alt.Scale(domain=labels, range=palette[:len(labels)]),
                        legend=alt.Legend(orient="bottom", columns=2, labelColor="#c9cff0", labelLimit=320)),
        tooltip=["săptămâna", "total_tasks", "label"])
    now = alt.Chart(series[series["curenta"]]).mark_rule(color="#f9f002", strokeWidth=2, strokeDash=[4, 3]).encode(
        x=alt.X("eticheta:O", sort=None))
    st.altair_chart((bars + now).properties(height=280).configure(background="transparent")
                    .configure_view(stroke=None)
                    .configure_axis(labelColor="#8b93b8", titleColor="#8b93b8", gridColor="#ffffff10",
                                    domain=False, tickColor="#ffffff10"), use_container_width=True)
    ui.note("Linia galbenă = săptămâna curentă. K-means descrie încărcarea din calendar, "
            "nu stresul sau dificultatea disciplinelor.")

# ---------------------------------------------------------------- NOTIFICĂRI
elif page == "Notificări":
    items = service.notifications(student_id, today)
    today_items = [n for n in items if n["notify_date"] == today.isoformat()]
    ui.hero("în platformă · e-mail programat", "Notificări",
            "Cu 7 zile și cu o zi înaintea fiecărui eveniment.", side)
    ui.metrics([("Azi", len(today_items), "notificări de citit", "#05d9e8"),
                ("Următoarele 7 zile", len(items), "programate", "#a78bfa")])
    ui.section("Azi")
    if not today_items:
        ui.empty("LINIȘTE", "Nicio notificare azi.")
    for n in today_items:
        ui.alert(notification_text(n), f"eveniment pe {pretty_day(n['event_date'])}", "info",
                 tag="mâine" if n["days_before"] == 1 else "peste 7 zile")
    ui.section("Programate", "următoarele 7 zile")
    for n in items:
        if n not in today_items:
            ui.alert(n["title"], f"se trimite {pretty_day(n['notify_date'])} · eveniment {pretty_day(n['event_date'])}",
                     "info", tag=f"cu {n['days_before']} zile înainte")
    ui.note("Trimiterea efectivă a e-mailurilor ține de F4; local se programează doar.")

# ------------------------------------------------------- EVENIMENTE PERSONALE
elif page == "Evenimente personale":
    ui.hero("spațiul tău", "Evenimente personale", "Le vezi doar tu. Apar automat în calendar și în asistent.", side)
    with st.form("add_event", clear_on_submit=True):
        ui.section("Eveniment nou")
        c1, c2 = st.columns([3, 1])
        title = c1.text_input("Titlu", placeholder="ex.: Antrenament la sală")
        day = c2.date_input("Data", today, format="DD.MM.YYYY")
        description = st.text_area("Descriere", placeholder="opțional", height=80)
        if st.form_submit_button("✚  Adaugă în calendar") and title.strip():
            event_id = service.add_personal_event(student_id, title, description, day)
            st.toast(f"Am adăugat {event_id}", icon="✅")
    own = service.own_personal_events(student_id)
    ui.section("Adăugate din aplicație", f"{len(own)} evenimente")
    if not own:
        ui.empty("NIMIC ÎNCĂ", "Evenimentele pe care le adaugi apar aici.")
    for e in own:
        with st.expander(f"{to_date(e['date']):%d.%m.%Y}  ·  {e['title']}"):
            c1, c2 = st.columns([3, 1])
            new_title = c1.text_input("Titlu", e["title"], key=f"t_{e['event_id']}")
            new_day = c2.date_input("Data", to_date(e["date"]), key=f"z_{e['event_id']}", format="DD.MM.YYYY")
            new_desc = st.text_area("Descriere", e["description"], key=f"d_{e['event_id']}", height=80)
            b1, b2, _ = st.columns([1, 1, 3])
            if b1.button("Salvează", key=f"s_{e['event_id']}", use_container_width=True):
                service.update_personal_event(student_id, e["event_id"], new_title, new_desc, new_day)
                st.rerun()
            if b2.button("Șterge", key=f"x_{e['event_id']}", use_container_width=True):
                service.delete_personal_event(student_id, e["event_id"])
                st.rerun()

# --------------------------------------------------------------- CLASIFICARE
elif page == "Clasificare (RI vs SV)":
    ui.hero("comparație simbolic vs. învățare", "RI vs SV",
            "Aceeași întrebare, două abordări: reguli scrise de om și model antrenat pe date.", side)
    c1, c2 = st.columns([2, 3])
    title = c1.text_input("Titlul evenimentului", "Parțial la Baze de date")
    description = c2.text_input("Descriere", "Subiecte din primele trei capitole.")
    if title:
        result = service.classify(title, description)
        why = ", ".join(k for words in result["rules_keywords"].values() for k in words) or "niciun cuvânt-cheie"
        ui.versus(result["rules"], f"cuvinte-cheie: {why}", result["ml"], f"model: {get_classifier()['name']}")
    results = settings.RESULTS_DIR / "classification" / "test_results.csv"
    if results.exists():
        ui.section("Setul de testare", "aceleași evenimente pentru toate metodele")
        df = read_csv(results).rename(columns={"method": "Metodă", "accuracy": "Acuratețe",
                                               "precision_macro": "Precizie (medie)",
                                               "recall_macro": "Sensibilitate (medie)"})
        ui.table(df, highlight_col="Sensibilitate (medie)")
        ui.note("Rândul galben = cea mai mare sensibilitate medie pe setul de testare.")