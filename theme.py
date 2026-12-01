"""
Tema vizuală: sticlă lichidă (panouri translucide, blur, reflexii) + neon cyberpunk
(grilă, linii de scanare, colțuri tăiate, text cu glitch).

Tot ce e vizual stă aici; app.py doar apelează funcțiile de mai jos.
Fonturile vin de la Google Fonts; fără internet, se folosesc fonturile sistemului.
"""
from __future__ import annotations

import html
import re

import streamlit as st

from config import settings
from config.calendar_utils import MONTHS_RO, WEEKDAYS_RO, to_date

CATEGORY_COLORS = {
    "test": "#05d9e8",
    "examen": "#ff2a6d",
    "proiect": "#f9f002",
    "administrativ": "#a78bfa",
    "vacanta": "#39ff88",
    "sesiune": "#ff9f1c",
    "personal": "#ff71ce",
    "extracurricular": "#4d8bff",
}

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@500;700;900&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&family=Chakra+Petch:wght@400;500;600;700&display=swap');

:root {
  --bg: #04050d;
  --cyan: #05d9e8;
  --magenta: #ff2a6d;
  --yellow: #f9f002;
  --violet: #a78bfa;
  --text: #e9ecff;
  --muted: #8b93b8;
  --glass: linear-gradient(135deg, rgba(255,255,255,0.10) 0%, rgba(255,255,255,0.035) 45%, rgba(255,255,255,0.06) 100%);
  --glass-strong: linear-gradient(135deg, rgba(255,255,255,0.16) 0%, rgba(255,255,255,0.05) 50%, rgba(255,255,255,0.09) 100%);
  --edge: rgba(255,255,255,0.14);
  --blur: blur(22px) saturate(180%);
  --radius: 22px;
  --display: 'Orbitron', 'Inter', system-ui, sans-serif;
  --body: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Inter', system-ui, sans-serif;
  --mono: 'JetBrains Mono', ui-monospace, 'SF Mono', Menlo, monospace;
}

/* ---------- fundal: aurore neon + grilă + linii de scanare ---------- */
html, body, [data-testid="stApp"] { background: var(--bg) !important; color: var(--text); font-family: var(--body); }
[data-testid="stApp"] { isolation: isolate; }
[data-testid="stApp"]::before {
  content: ""; position: fixed; inset: -20%; z-index: -1; pointer-events: none;
  background:
    radial-gradient(38% 42% at 12% 18%, rgba(255,42,109,0.30), transparent 70%),
    radial-gradient(34% 40% at 88% 78%, rgba(5,217,232,0.28), transparent 70%),
    radial-gradient(28% 30% at 70% 8%, rgba(167,139,250,0.22), transparent 70%),
    radial-gradient(22% 24% at 30% 92%, rgba(249,240,2,0.10), transparent 70%);
  filter: blur(10px);
  animation: aurora 26s ease-in-out infinite alternate;
}
[data-testid="stApp"]::after {
  content: ""; position: fixed; inset: 0; z-index: -1; pointer-events: none;
  background:
    repeating-linear-gradient(0deg, rgba(255,255,255,0.025) 0 1px, transparent 1px 3px),
    linear-gradient(rgba(5,217,232,0.06) 1px, transparent 1px) 0 0 / 56px 56px,
    linear-gradient(90deg, rgba(5,217,232,0.06) 1px, transparent 1px) 0 0 / 56px 56px;
  mask-image: radial-gradient(ellipse at center, black 35%, transparent 85%);
  -webkit-mask-image: radial-gradient(ellipse at center, black 35%, transparent 85%);
}
@keyframes aurora {
  0% { transform: translate3d(0,0,0) rotate(0deg); }
  50% { transform: translate3d(3%,-2%,0) rotate(6deg); }
  100% { transform: translate3d(-3%,3%,0) rotate(-4deg); }
}
[data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stHeader"] { background: transparent !important; }
[data-testid="stHeader"] { backdrop-filter: none; }
[data-testid="stMainBlockContainer"], .block-container { position: relative; z-index: 1; padding-top: 2.2rem; max-width: 1280px; }
[data-testid="stToolbar"] { opacity: .5; }

/* ---------- tipografie ---------- */
h1, h2, h3, h4 { font-family: var(--display) !important; letter-spacing: .06em; color: var(--text); }
h2 { font-size: 1.25rem !important; text-transform: uppercase; }
h3 { font-size: 1.0rem !important; text-transform: uppercase; color: var(--cyan) !important; }
p, li, label, span, div { font-family: var(--body); }
code { font-family: var(--mono) !important; color: var(--yellow) !important; background: rgba(249,240,2,0.07) !important; }
a { color: var(--cyan) !important; }

/* ---------- bara laterală de sticlă ---------- */
[data-testid="stSidebar"] { min-width: 300px !important; max-width: 340px !important; }
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, rgba(14,16,38,0.72), rgba(6,7,20,0.82)) !important;
  backdrop-filter: var(--blur); -webkit-backdrop-filter: var(--blur);
  border-right: 1px solid var(--edge);
  box-shadow: inset -1px 0 0 rgba(5,217,232,0.25), 12px 0 40px rgba(0,0,0,0.4);
}
[data-testid="stSidebar"] > div { background: transparent !important; }
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
  font-family: var(--mono); font-size: .68rem; letter-spacing: .18em; text-transform: uppercase; color: var(--muted);
}

/* navigația (radio) ca listă de sticlă */
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] { gap: 6px; }
[data-testid="stSidebar"] [data-testid="stRadio"] label {
  width: 100%; padding: 9px 12px; border-radius: 12px; border: 1px solid transparent;
  transition: all .18s ease; cursor: pointer; margin: 0;
}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover { background: rgba(255,255,255,0.06); border-color: var(--edge); }
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
  background: var(--glass-strong); border-color: rgba(5,217,232,0.55);
  box-shadow: inset 3px 0 0 var(--cyan), 0 0 18px rgba(5,217,232,0.18), inset 0 1px 0 rgba(255,255,255,0.18);
}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p { color: #fff; font-weight: 600; }
[data-testid="stSidebar"] [data-testid="stRadio"] label div:not([data-testid="stMarkdownContainer"]):not(:has([data-testid="stMarkdownContainer"])) { display: none !important; }
[data-testid="stSidebar"] [data-testid="stRadio"] label { display: flex; }
[data-testid="stRadio"] [role="radiogroup"][aria-orientation="horizontal"] label,
[data-testid="stRadio"] div[role="radiogroup"]:not([aria-orientation]) label { margin-right: 6px; }

/* ---------- câmpuri de formular ---------- */
[data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="textarea"] {
  background: rgba(255,255,255,0.05) !important; border-radius: 14px !important;
  border-color: rgba(255,255,255,0.14) !important; color: var(--text) !important;
  backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);
}
[data-baseweb="base-input"], [data-baseweb="input"] input, [data-baseweb="textarea"] textarea,
[data-baseweb="input"] > div, [data-baseweb="select"] input {
  background: transparent !important; backdrop-filter: none !important; color: var(--text) !important;
}
[data-baseweb="select"] > div:focus-within, [data-baseweb="input"]:focus-within, [data-baseweb="textarea"]:focus-within {
  border-color: var(--cyan) !important; box-shadow: 0 0 0 1px var(--cyan), 0 0 22px rgba(5,217,232,0.25) !important;
}
[data-baseweb="tag"] {
  background: rgba(5,217,232,0.12) !important; border: 1px solid rgba(5,217,232,0.45) !important;
  border-radius: 8px !important; color: var(--cyan) !important;
}
[data-baseweb="popover"] [role="listbox"], [data-baseweb="menu"] {
  background: rgba(12,14,34,0.92) !important; backdrop-filter: var(--blur); border: 1px solid var(--edge); border-radius: 14px;
}

/* ---------- butoane cu colțuri tăiate ---------- */
.stButton > button, .stFormSubmitButton > button, [data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-secondaryFormSubmit"] {
  font-family: var(--mono) !important; text-transform: uppercase; letter-spacing: .12em; font-size: .74rem !important;
  color: var(--text) !important; background: linear-gradient(135deg, rgba(5,217,232,0.16), rgba(255,42,109,0.12)) !important;
  border: 1px solid rgba(5,217,232,0.5) !important; border-radius: 0 !important;
  clip-path: polygon(10px 0, 100% 0, 100% calc(100% - 10px), calc(100% - 10px) 100%, 0 100%, 0 10px);
  padding: .55rem 1.1rem !important; transition: all .2s ease;
}
.stButton > button:hover, .stFormSubmitButton > button:hover {
  color: #04050d !important; background: var(--cyan) !important; box-shadow: 0 0 24px rgba(5,217,232,0.6);
}

/* ---------- expander, formular, tabel ---------- */
[data-testid="stExpander"] details, [data-testid="stForm"] {
  background: var(--glass); border: 1px solid var(--edge) !important; border-radius: var(--radius) !important;
  backdrop-filter: var(--blur); -webkit-backdrop-filter: var(--blur);
  box-shadow: inset 0 1px 0 rgba(255,255,255,0.18), 0 10px 40px rgba(0,0,0,0.35);
}
[data-testid="stExpander"] summary p { font-family: var(--mono); letter-spacing: .08em; }
[data-testid="stDataFrame"] { border-radius: 16px; overflow: hidden; border: 1px solid var(--edge); }
[data-testid="stCheckbox"] p, [data-testid="stToggle"] p { font-size: .88rem; }

/* ---------- chat ---------- */
[data-testid="stChatMessage"] {
  background: var(--glass); border: 1px solid var(--edge); border-radius: 20px 20px 20px 6px;
  backdrop-filter: var(--blur); -webkit-backdrop-filter: var(--blur);
  box-shadow: inset 0 1px 0 rgba(255,255,255,0.16), 0 8px 30px rgba(0,0,0,0.35);
  padding: 14px 16px; margin-bottom: 12px; max-width: 86%;
  animation: rise .35s ease both;
}
[data-testid="stChatMessage"]:has([aria-label="Chat message from user"]),
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
  margin-left: auto; flex-direction: row-reverse; text-align: left;
  border-radius: 20px 20px 6px 20px; border-color: rgba(255,42,109,0.45);
  background: linear-gradient(135deg, rgba(255,42,109,0.20), rgba(255,42,109,0.05));
  box-shadow: inset 0 1px 0 rgba(255,255,255,0.18), 0 0 26px rgba(255,42,109,0.15);
}
[data-testid="stChatMessage"]:has([aria-label="Chat message from assistant"]),
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {
  border-color: rgba(5,217,232,0.40);
  box-shadow: inset 3px 0 0 var(--cyan), inset 0 1px 0 rgba(255,255,255,0.16), 0 0 26px rgba(5,217,232,0.12);
}
[data-testid="stChatMessageAvatarCustom"] {
  width: 34px; height: 34px; display: grid; place-items: center; border-radius: 0 !important; border: none !important;
  clip-path: polygon(8px 0, 100% 0, 100% calc(100% - 8px), calc(100% - 8px) 100%, 0 100%, 0 8px);
}
[data-testid="stChatMessageAvatarCustom"] span { color: #04050d !important; }
[data-testid="stChatMessage"]:has([aria-label="Chat message from user"]) [data-testid="stChatMessageAvatarCustom"] {
  background: var(--magenta) !important; box-shadow: 0 0 16px var(--magenta);
}
[data-testid="stChatMessage"]:has([aria-label="Chat message from assistant"]) [data-testid="stChatMessageAvatarCustom"] {
  background: var(--cyan) !important; box-shadow: 0 0 16px var(--cyan);
}
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li { font-size: .95rem; line-height: 1.55; }
[data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] { background: transparent !important; }
[data-testid="stChatInput"] {
  background: rgba(10,12,30,0.72) !important; border: 1px solid rgba(5,217,232,0.45) !important; border-radius: 18px !important;
  backdrop-filter: var(--blur); -webkit-backdrop-filter: var(--blur);
  box-shadow: 0 0 0 1px rgba(5,217,232,0.15), 0 0 34px rgba(5,217,232,0.18), inset 0 1px 0 rgba(255,255,255,0.12);
}
[data-testid="stChatInput"] [data-baseweb="textarea"], [data-testid="stChatInput"] [data-baseweb="base-input"],
[data-testid="stChatInput"] > div {
  background: transparent !important; border: none !important; box-shadow: none !important; backdrop-filter: none !important;
}
[data-testid="stChatInput"] textarea { color: var(--text) !important; font-family: var(--body) !important; }
[data-testid="stChatInputSubmitButton"] { color: var(--cyan) !important; }

@keyframes rise { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }

/* ---------- componente proprii ---------- */
.glass {
  position: relative; background: var(--glass); border: 1px solid var(--edge); border-radius: var(--radius);
  backdrop-filter: var(--blur); -webkit-backdrop-filter: var(--blur);
  box-shadow: inset 0 1px 0 rgba(255,255,255,0.22), inset 0 -1px 0 rgba(255,255,255,0.04), 0 12px 40px rgba(0,0,0,0.40);
  overflow: hidden;
}
.glass::before {  /* reflexia de sticlă */
  content: ""; position: absolute; inset: 0; pointer-events: none; border-radius: inherit;
  background: radial-gradient(120% 60% at 0% 0%, rgba(255,255,255,0.18), transparent 45%),
              linear-gradient(180deg, rgba(255,255,255,0.06), transparent 30%);
}

/* hero */
.hero { padding: 26px 30px; margin-bottom: 22px; display: flex; justify-content: space-between; align-items: flex-end; gap: 20px; flex-wrap: wrap; }
.hero::after {
  content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 2px;
  background: linear-gradient(90deg, var(--magenta), var(--cyan) 50%, var(--yellow));
  box-shadow: 0 0 18px var(--cyan);
}
.kicker { font-family: var(--mono); font-size: .7rem; letter-spacing: .28em; text-transform: uppercase; color: var(--yellow); }
.kicker .dot { display: inline-block; width: 7px; height: 7px; border-radius: 50%; background: var(--yellow); margin-right: 8px; box-shadow: 0 0 10px var(--yellow); animation: pulse 1.6s infinite; }
.glitch {
  position: relative; display: inline-block; margin: 8px 0 4px; font-family: var(--display); font-weight: 900;
  font-size: clamp(1.6rem, 3.2vw, 2.6rem); letter-spacing: .08em; text-transform: uppercase; color: #fff;
  text-shadow: 0 0 18px rgba(5,217,232,0.55), 0 0 2px #fff;
}
.glitch::before, .glitch::after { content: attr(data-text); position: absolute; left: 0; top: 0; width: 100%; overflow: hidden; }
.glitch::before { color: var(--magenta); transform: translate(2px, 0); clip-path: inset(0 0 62% 0); animation: glitch 3.2s infinite steps(1); opacity: .8; }
.glitch::after { color: var(--cyan); transform: translate(-2px, 0); clip-path: inset(58% 0 0 0); animation: glitch 2.7s infinite reverse steps(1); opacity: .8; }
@keyframes glitch {
  0%, 88%, 100% { transform: translate(0,0); }
  89% { transform: translate(-3px, 1px); } 91% { transform: translate(3px, -1px); }
  93% { transform: translate(-2px, 0); } 95% { transform: translate(2px, 1px); }
}
@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: .35; } }
.hero-sub { color: var(--muted); font-size: .95rem; }
.hero-side { text-align: right; font-family: var(--mono); font-size: .78rem; color: var(--muted); line-height: 1.8; }
.hero-side b { color: var(--cyan); font-weight: 600; }

/* carduri de metrici */
.metrics { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 16px; margin: 0 0 22px; }
.metric { padding: 18px 20px; }
.metric .label { font-family: var(--mono); font-size: .66rem; letter-spacing: .2em; text-transform: uppercase; color: var(--muted); }
.metric .value { font-family: var(--display); font-weight: 700; font-size: 1.9rem; margin-top: 6px; color: var(--c, var(--cyan)); text-shadow: 0 0 16px var(--c, var(--cyan)); }
.metric .hint { font-size: .8rem; color: var(--muted); margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.metric .bar { position: absolute; left: 0; top: 0; bottom: 0; width: 3px; background: var(--c, var(--cyan)); box-shadow: 0 0 14px var(--c, var(--cyan)); }

/* titlu de secțiune */
.section { display: flex; align-items: center; gap: 12px; margin: 26px 0 14px; }
.section .t { font-family: var(--display); font-size: .95rem; letter-spacing: .16em; text-transform: uppercase; color: #fff; }
.section .line { flex: 1; height: 1px; background: linear-gradient(90deg, rgba(5,217,232,0.6), transparent); }
.section .tag { font-family: var(--mono); font-size: .68rem; color: var(--yellow); letter-spacing: .14em; }

/* chip de categorie */
.chip {
  display: inline-flex; align-items: center; gap: 6px; font-family: var(--mono); font-size: .66rem; letter-spacing: .14em;
  text-transform: uppercase; padding: 4px 10px; color: var(--c); white-space: nowrap; border: 1px solid var(--c);
  background: color-mix(in srgb, var(--c) 12%, transparent);
  clip-path: polygon(6px 0, 100% 0, 100% calc(100% - 6px), calc(100% - 6px) 100%, 0 100%, 0 6px);
}
.chip::before { content: ""; width: 6px; height: 6px; background: var(--c); box-shadow: 0 0 8px var(--c); }

/* cronologie de evenimente */
.month { font-family: var(--display); font-size: .8rem; letter-spacing: .3em; color: var(--muted); margin: 22px 0 10px 4px; text-transform: uppercase; }
.event { display: grid; grid-template-columns: 74px 1fr auto; gap: 18px; align-items: center; padding: 14px 18px; margin-bottom: 10px; transition: transform .18s ease, box-shadow .18s ease; }
.event:hover { transform: translateX(4px); box-shadow: inset 0 1px 0 rgba(255,255,255,0.22), 0 0 0 1px var(--c), 0 0 28px color-mix(in srgb, var(--c) 35%, transparent); }
.event .edge { position: absolute; left: 0; top: 12px; bottom: 12px; width: 3px; border-radius: 3px; background: var(--c); box-shadow: 0 0 12px var(--c); }
.date-box { text-align: center; border-right: 1px solid rgba(255,255,255,0.10); padding-right: 14px; }
.date-box .d { font-family: var(--display); font-weight: 700; font-size: 1.7rem; line-height: 1; color: #fff; }
.date-box .m { font-family: var(--mono); font-size: .62rem; letter-spacing: .2em; color: var(--c); text-transform: uppercase; margin-top: 4px; }
.date-box .w { font-size: .7rem; color: var(--muted); margin-top: 2px; }
.event .title { font-weight: 600; font-size: 1.0rem; color: #fff; }
.event .desc { color: var(--muted); font-size: .86rem; margin-top: 3px; }
.event .meta { font-family: var(--mono); font-size: .7rem; color: var(--muted); margin-top: 6px; letter-spacing: .04em; }
.event.marker { opacity: .62; }
.event.past { opacity: .45; }
.today-line { display: flex; align-items: center; gap: 10px; margin: 14px 0; font-family: var(--mono); font-size: .7rem; letter-spacing: .24em; color: var(--yellow); }
.today-line::before, .today-line::after { content: ""; flex: 1; height: 1px; background: var(--yellow); box-shadow: 0 0 10px var(--yellow); opacity: .7; }

/* avertizări / notificări */
.alert { padding: 16px 20px 16px 22px; margin-bottom: 12px; }
.alert .edge { position: absolute; left: 0; top: 0; bottom: 0; width: 4px; background: var(--c); box-shadow: 0 0 16px var(--c); }
.alert .head { display: flex; justify-content: space-between; align-items: center; gap: 12px; }
.alert .msg { font-weight: 600; color: #fff; }
.alert .rule { font-family: var(--mono); font-size: .72rem; color: var(--muted); margin-top: 8px; line-height: 1.5; }
.empty { padding: 34px; text-align: center; color: var(--muted); font-family: var(--mono); letter-spacing: .1em; }
.empty .big { font-family: var(--display); color: var(--cyan); font-size: 1.1rem; letter-spacing: .2em; margin-bottom: 6px; text-shadow: 0 0 14px var(--cyan); }

/* încărcare (gauge) */
.load { display: grid; grid-template-columns: 180px 1fr; gap: 26px; padding: 24px 28px; align-items: center; }
.ring { position: relative; width: 160px; height: 160px; }
.ring svg { transform: rotate(-90deg); filter: drop-shadow(0 0 10px var(--c)); }
.ring .center { position: absolute; inset: 0; display: grid; place-items: center; text-align: center; }
.ring .num { font-family: var(--display); font-size: 2.4rem; font-weight: 900; color: #fff; line-height: 1; }
.ring .unit { font-family: var(--mono); font-size: .62rem; letter-spacing: .2em; color: var(--muted); }
.load .label { font-family: var(--display); font-size: 1.05rem; letter-spacing: .08em; color: var(--c); text-shadow: 0 0 14px var(--c); text-transform: uppercase; }
.feat { display: grid; grid-template-columns: 170px 1fr 28px; gap: 10px; align-items: center; margin-top: 9px; font-size: .82rem; color: var(--muted); }
.feat .track { height: 6px; background: rgba(255,255,255,0.07); border-radius: 6px; overflow: hidden; }
.feat .fill { height: 100%; background: linear-gradient(90deg, var(--cyan), var(--magenta)); box-shadow: 0 0 10px var(--cyan); }
.feat .n { font-family: var(--mono); color: #fff; text-align: right; }

/* RI vs SV */
.versus { display: grid; grid-template-columns: 1fr 70px 1fr; gap: 0; align-items: stretch; margin: 10px 0 8px; }
.versus .side { padding: 22px 24px; }
.versus .vs { display: grid; place-items: center; font-family: var(--display); font-weight: 900; font-size: 1.3rem; color: var(--yellow); text-shadow: 0 0 16px var(--yellow); }
.versus .who { font-family: var(--mono); font-size: .7rem; letter-spacing: .2em; color: var(--muted); text-transform: uppercase; }
.versus .cat { font-family: var(--display); font-size: 1.5rem; font-weight: 700; margin: 10px 0 6px; color: var(--c); text-shadow: 0 0 16px var(--c); text-transform: uppercase; }
.versus .why { font-size: .82rem; color: var(--muted); font-family: var(--mono); }
table.neon { width: 100%; border-collapse: collapse; font-size: .88rem; }
table.neon th { font-family: var(--mono); font-size: .66rem; letter-spacing: .18em; text-transform: uppercase; color: var(--muted); text-align: left; padding: 12px 14px; border-bottom: 1px solid rgba(5,217,232,0.35); }
table.neon td { padding: 11px 14px; border-bottom: 1px solid rgba(255,255,255,0.06); color: var(--text); }
table.neon td.num { font-family: var(--mono); text-align: right; }
table.neon tr.best td { color: var(--yellow); text-shadow: 0 0 10px rgba(249,240,2,0.35); }
table.neon tr:hover td { background: rgba(5,217,232,0.05); }

/* sidebar: brand + profil */
.brand { display: flex; align-items: center; gap: 12px; padding: 4px 2px 18px; }
.brand .logo {
  width: 42px; height: 42px; display: grid; place-items: center; font-family: var(--display); font-weight: 900; color: #04050d;
  background: linear-gradient(135deg, var(--cyan), var(--magenta)); box-shadow: 0 0 22px rgba(5,217,232,0.5);
  clip-path: polygon(10px 0, 100% 0, 100% calc(100% - 10px), calc(100% - 10px) 100%, 0 100%, 0 10px);
}
.brand .name { font-family: var(--display); font-weight: 700; letter-spacing: .14em; font-size: .92rem; color: #fff; }
.brand .ver { font-family: var(--mono); font-size: .62rem; letter-spacing: .2em; color: var(--yellow); }
.profile { padding: 14px 16px; margin: 6px 0 16px; }
.profile .id { font-family: var(--display); font-size: 1.05rem; color: #fff; letter-spacing: .1em; }
.profile .row { font-size: .78rem; color: var(--muted); margin-top: 4px; }
.profile .row b { color: var(--cyan); font-weight: 600; font-family: var(--mono); }
.status { display: inline-flex; align-items: center; gap: 8px; font-family: var(--mono); font-size: .7rem; letter-spacing: .12em; padding: 6px 12px; border-radius: 999px; border: 1px solid var(--c); color: var(--c); background: color-mix(in srgb, var(--c) 10%, transparent); }
.status::before { content: ""; width: 7px; height: 7px; border-radius: 50%; background: var(--c); box-shadow: 0 0 10px var(--c); animation: pulse 1.6s infinite; }
.mode-note { font-family: var(--mono); font-size: .68rem; color: var(--muted); letter-spacing: .08em; margin: 2px 0 10px; }

@media (max-width: 760px) {
  .event { grid-template-columns: 60px 1fr; }
  .event .side-chip { display: none; }
  .load, .versus { grid-template-columns: 1fr; }
  .versus .vs { padding: 8px; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; }
}
"""


def _html(markup: str):
    """Trimite HTML compact (fără indentare, ca Markdown să nu-l ia drept cod)."""
    st.markdown(re.sub(r"\n\s*", "", markup), unsafe_allow_html=True)


def esc(text) -> str:
    return html.escape("" if text is None else str(text))


def color(category: str) -> str:
    return CATEGORY_COLORS.get(category, "#05d9e8")


def chip(category: str) -> str:
    return f'<span class="chip" style="--c:{color(category)}">{esc(settings.CATEGORY_LABELS[category])}</span>'


# --------------------------------------------------------------------- blocuri
def brand():
    _html("""
    <div class="brand"><div class="logo">C</div>
    <div><div class="name">CSIE // CALENDAR</div><div class="ver">SMART ACADEMIC · v1.0</div></div></div>
    """)


def profile_card(profile: dict):
    _html(f"""
    <div class="glass profile">
      <div class="kicker"><span class="dot"></span>autentificat</div>
      <div class="id">{esc(profile['student_id'])}</div>
      <div class="row">{esc(profile['specialization_name'])}</div>
      <div class="row">Anul <b>{profile['year_number']}</b> · Seria <b>{esc(profile['series'][3:])}</b></div>
      <div class="row">Grupa <b>{esc(profile['group'][3:])}</b></div>
    </div>
    """)


def hero(kicker: str, title: str, subtitle: str = "", side: str = ""):
    _html(f"""
    <div class="glass hero"><span class="shine"></span>
      <div>
        <div class="kicker"><span class="dot"></span><span class="type" style="--n:{len(kicker)}">{esc(kicker)}</span></div>
        <div class="glitch scramble" data-text="{esc(title)}">{esc(title)}</div>
        <div class="hero-sub">{subtitle}</div>
      </div>
      <div class="hero-side">{side}</div>
    </div>
    """)


def metrics(items: list):
    """items: listă de (etichetă, valoare, indiciu, culoare)."""
    cards = "".join(
        f'<div class="glass metric" style="--c:{c};--i:{i}"><div class="bar"></div><div class="label">{esc(l)}</div>'
        f'<div class="value">{esc(v)}</div><div class="hint">{esc(h)}</div></div>'
        for i, (l, v, h, c) in enumerate(items))
    _html(f'<div class="metrics">{cards}</div>')


def section(title: str, tag: str = ""):
    _html(f'<div class="section"><span class="t">{esc(title)}</span><span class="line"></span>'
          f'<span class="tag">{esc(tag)}</span></div>')


def empty(big: str, small: str):
    _html(f'<div class="glass empty"><div class="big">{esc(big)}</div>{esc(small)}</div>')


def timeline(events: list, today, limit: int = 120):
    """Evenimentele grupate pe luni, cu o linie „AZI” între trecut și viitor."""
    if not events:
        empty("NICIUN SEMNAL", "Nu există evenimente pentru filtrele alese.")
        return
    today = to_date(today)
    parts, current_month, today_drawn = [], None, False
    for i, e in enumerate(events[:limit]):
        day = to_date(e["date"])
        month = (day.year, day.month)
        if month != current_month:
            parts.append(f'<div class="month">{MONTHS_RO[day.month - 1]} {day.year}</div>')
            current_month = month
        if not today_drawn and day >= today:
            parts.append(f'<div class="today-line">AZI · {today:%d.%m.%Y}</div>')
            today_drawn = True
        classes = "glass event" + (" marker" if e.get("boundary") else "") + (" past" if day < today else "")
        meta = " · ".join(x for x in [e.get("subject_name") or "", e["event_id"]] if x)
        parts.append(f"""
        <div class="{classes}" style="--c:{color(e['category'])};--i:{min(i, 14)}"><span class="edge"></span><span class="beam"></span>
          <div class="date-box"><div class="d">{day.day:02d}</div>
            <div class="m">{MONTHS_RO[day.month - 1][:3]}</div><div class="w">{WEEKDAYS_RO[day.weekday()]}</div></div>
          <div><div class="title">{esc(e['title'])}</div><div class="desc">{esc(e['description'])}</div>
            <div class="meta">{esc(meta)}</div></div>
          <div class="side-chip">{chip(e['category'])}</div>
        </div>""")
    if not today_drawn:
        parts.append(f'<div class="today-line">AZI · {today:%d.%m.%Y}</div>')
    if len(events) > limit:
        parts.append(f'<div class="mode-note">...și încă {len(events) - limit} evenimente. Restrânge filtrele.</div>')
    _html("".join(parts))


def alert(message: str, detail: str, severity: str, tag: str = ""):
    c = "#ff2a6d" if severity == "ridicată" else "#f9f002" if severity == "medie" else "#05d9e8"
    label = tag or f"gravitate {severity}"
    _html(f"""
    <div class="glass alert" style="--c:{c}"><span class="edge"></span><span class="beam"></span>
      <div class="head"><div class="msg">{esc(message)}</div>
      <span class="chip" style="--c:{c}">{esc(label)}</span></div>
      <div class="rule">{esc(detail)}</div>
    </div>""")


def load_gauge(week: dict, max_tasks: int = 6):
    total = week["total_tasks"]
    c = "#39ff88" if total <= 1 else "#f9f002" if total <= 3 else "#ff2a6d"
    radius, stroke = 66, 12
    circumference = 2 * 3.14159 * radius
    filled = circumference * min(total / max_tasks, 1)
    names = {"n_exams": "Examene", "n_tests": "Teste", "n_projects": "Proiecte", "n_admin": "Administrative",
             "n_extracurricular": "Extracurriculare", "n_personal": "Personale",
             "n_days_with_events": "Zile ocupate", "max_events_per_day": "Maxim într-o zi"}
    arc = (f'<circle cx="80" cy="80" r="{radius}" stroke="{c}" stroke-width="{stroke}" fill="none" '
           f'stroke-linecap="round" class="arc" style="--len:{filled:.1f}" stroke-dasharray="{filled:.1f} {circumference:.1f}"/>') if total else ""
    peak = max(max(week["features"].values()), 1)
    bars = "".join(
        f'<div class="feat"><span>{names[k]}</span><div class="track"><div class="fill" '
        f'style="width:{v / peak * 100:.0f}%"></div></div><span class="n">{v}</span></div>'
        for k, v in week["features"].items())
    _html(f"""
    <div class="glass load" style="--c:{c}">
      <div class="ring">
        <svg width="160" height="160"><circle cx="80" cy="80" r="{radius}" stroke="rgba(255,255,255,0.08)"
          stroke-width="{stroke}" fill="none"/>{arc}</svg>
        <div class="center"><div><div class="num">{total}</div><div class="unit">SARCINI</div></div></div>
      </div>
      <div>
        <div class="kicker">cluster {week['cluster']} · k-means++</div>
        <div class="label">{esc(week['label'])}</div>
        <div class="hero-sub">Baseline (praguri): {esc(week['baseline_label'])} · {to_date(week['week_start']):%d.%m} - {to_date(week['week_end']):%d.%m.%Y}</div>
        {bars}
      </div>
    </div>""")


def versus(rules_cat: str, rules_why: str, ml_cat: str, ml_name: str):
    _html(f"""
    <div class="versus">
      <div class="glass side" style="--c:{color(rules_cat)}"><div class="who">Simbolic · reguli RI</div>
        <div class="cat">{esc(settings.CATEGORY_LABELS[rules_cat])}</div><div class="why">{esc(rules_why)}</div></div>
      <div class="vs">VS</div>
      <div class="glass side" style="--c:{color(ml_cat) if ml_cat else '#8b93b8'}"><div class="who">Învățare · SV</div>
        <div class="cat">{esc(settings.CATEGORY_LABELS.get(ml_cat, '-'))}</div><div class="why">{esc(ml_name)}</div></div>
    </div>""")


def table(df, highlight_col: str | None = None):
    best = df[highlight_col].astype(float).idxmax() if highlight_col else None
    head = "".join(f"<th>{esc(c)}</th>" for c in df.columns)
    rows = []
    for i, row in df.iterrows():
        cells = "".join(
            f'<td class="num">{float(v):.3f}</td>' if _is_number(v) else f"<td>{esc(v)}</td>" for v in row)
        rows.append(f'<tr class="{"best" if i == best else ""}" style="--r:{len(rows)}">{cells}</tr>')
    _html(f'<div class="glass" style="padding:6px 8px"><table class="neon"><thead><tr>{head}</tr></thead>'
          f'<tbody>{"".join(rows)}</tbody></table></div>')


def _is_number(value) -> bool:
    try:
        float(value)
        return not isinstance(value, bool)
    except (TypeError, ValueError):
        return False


def status(text: str, ok: bool):
    c = "#39ff88" if ok else "#f9f002"
    _html(f'<span class="status" style="--c:{c}">{esc(text)}</span>')


def note(text: str):
    _html(f'<div class="mode-note">{esc(text)}</div>')


# =============================================================================
# ANIMAȚII: tranziții de pagină, intrări, hover unic pe fiecare tip de chenar
# Animațiile de intrare rulează sub clasa .enter, pe care scriptul fx() o
# repornește la fiecare schimbare de tab.
# =============================================================================
CSS_FX = """
@property --ang { syntax: '<angle>'; inherits: false; initial-value: 0deg; }
::selection { background: rgba(255,42,109,0.45); color: #fff; }
input, textarea { caret-color: var(--cyan) !important; }

/* elementele tehnice (overlay, script) nu ocupă loc în pagină */
[data-testid="stElementContainer"]:has(.px), .element-container:has(.px),
[data-testid="stElementContainer"]:has(iframe[height="0"]), .element-container:has(iframe[height="0"]) {
  position: absolute !important; width: 0 !important; height: 0 !important; margin: 0 !important; overflow: visible !important;
}

/* ---------- tranziția de pagină ---------- */
.px { position: fixed; inset: 0; z-index: 99; pointer-events: none; opacity: 0; visibility: hidden; }
.enter .px { animation: pxLife 1.05s ease-out both; }
.px-bg { position: absolute; inset: 0; background: rgba(4,5,13,0.94); }
.px-bar { position: absolute; left: -5%; right: -5%; height: 12.5%; top: calc(var(--b) * 12.5%); }
.enter .px-bar { animation: pxBar .55s steps(4) both; animation-delay: calc(var(--b) * 35ms); }
.px-scan { position: absolute; left: 0; right: 0; height: 2px; top: 0; background: var(--cyan);
  box-shadow: 0 0 18px var(--cyan), 0 0 40px var(--cyan); }
.enter .px-scan { animation: pxScan .75s cubic-bezier(.6,0,.4,1) both .1s; }
.px-text { position: absolute; left: 50%; top: 46%; transform: translate(-50%, -50%); text-align: center; white-space: nowrap; }
.px-tag { font-family: var(--mono); font-size: .72rem; letter-spacing: .4em; color: var(--yellow); text-transform: uppercase; }
.px-title { font-family: var(--display); font-weight: 900; font-size: clamp(1.4rem, 3vw, 2.4rem); letter-spacing: .14em;
  text-transform: uppercase; color: #fff; margin: 10px 0; text-shadow: 3px 0 var(--magenta), -3px 0 var(--cyan), 0 0 24px var(--cyan); }
.px-log { font-family: var(--mono); font-size: .7rem; letter-spacing: .2em; color: var(--cyan); }
.enter .px-text { animation: pxText .8s steps(5) both; }
.enter .px-log { animation: typingW .5s steps(30) both .25s; overflow: hidden; display: inline-block; }
@keyframes pxLife { 0% { opacity: 1; visibility: visible; } 52% { opacity: 1; } 100% { opacity: 0; visibility: hidden; } }
@keyframes pxBar {
  0% { transform: translateX(var(--x)); background: rgba(255,42,109,0.26); }
  25% { transform: translateX(calc(var(--x) * -1)); background: rgba(5,217,232,0.20); }
  50% { transform: translateX(calc(var(--x) * .4)); background: rgba(249,240,2,0.07); }
  100% { transform: translateX(0); background: transparent; }
}
@keyframes pxScan { from { top: 0; } to { top: 100%; } }
@keyframes pxText {
  0% { opacity: 0; transform: translate(-50%, -50%) skewX(-30deg) scaleX(1.4); filter: blur(6px); }
  40% { opacity: 1; transform: translate(-47%, -50%) skewX(12deg); filter: blur(0); }
  70% { transform: translate(-52%, -50%) skewX(-4deg); }
  100% { opacity: 1; transform: translate(-50%, -50%); }
}
@keyframes typingW { from { max-width: 0; } to { max-width: 40em; } }

/* ---------- animații de intrare (text și chenare) ---------- */
.metrics { perspective: 1000px; }
.enter .hero { animation: heroIn .75s cubic-bezier(.2,.8,.2,1) backwards .45s; }
.enter .kicker .type { animation: typing .8s steps(var(--n)) backwards .6s; }
.kicker .type { display: inline-block; overflow: hidden; white-space: nowrap; vertical-align: bottom;
  width: calc(var(--n) * (1ch + .28em)); }
.enter .metric { animation: metricIn .6s cubic-bezier(.2,.8,.2,1) backwards; animation-delay: calc(.55s + var(--i) * 90ms); }
.enter .metric .value { animation: valueIn .7s steps(6) backwards; animation-delay: calc(.7s + var(--i) * 90ms); }
.enter .section .t { animation: ignite 1.1s linear backwards .6s; }
.enter .section .line { animation: lineIn .8s ease-out backwards .65s; transform-origin: left; }
.enter .month { animation: monthIn .7s ease-out backwards .6s; }
.enter .event { animation: eventIn .55s cubic-bezier(.2,.8,.2,1) backwards; animation-delay: calc(.6s + var(--i) * 45ms); }
.enter .today-line { animation: ignite .9s linear backwards .7s; }
.enter .alert { animation: alertIn .55s cubic-bezier(.2,.8,.2,1) backwards .6s; }
.enter .feat .fill { animation: fillIn .9s cubic-bezier(.2,.8,.2,1) backwards .8s; transform-origin: left; }
.enter .ring .arc { animation: drawArc 1.2s cubic-bezier(.2,.8,.2,1) backwards .7s; }
.enter .versus .side:first-child { animation: sideInL .7s cubic-bezier(.2,.8,.2,1) backwards .6s; }
.enter .versus .side:last-child { animation: sideInR .7s cubic-bezier(.2,.8,.2,1) backwards .6s; }
.enter .versus .vs { animation: vsIn .6s steps(4) backwards .9s; }
.enter table.neon tbody tr { animation: rowIn .45s ease-out backwards; animation-delay: calc(.8s + var(--r, 0) * 70ms); }
.enter .empty { animation: heroIn .6s ease-out backwards .6s; }
.enter .chat-head { animation: heroIn .75s cubic-bezier(.2,.8,.2,1) backwards .45s; }
.profile { animation: heroIn .7s ease-out backwards .2s; }

@keyframes heroIn { 0% { opacity: 0; transform: translateY(16px) scale(.985); filter: blur(8px); } 60% { opacity: 1; filter: blur(0); } }
@keyframes typing { from { width: 0; } }
@keyframes metricIn { from { opacity: 0; transform: translateY(22px) rotateX(28deg); } }
@keyframes valueIn {
  0% { opacity: 0; transform: skewX(-25deg); text-shadow: 6px 0 var(--magenta), -6px 0 var(--cyan); filter: blur(4px); }
  50% { opacity: 1; transform: skewX(12deg); text-shadow: -4px 0 var(--magenta), 4px 0 var(--cyan); }
}
@keyframes ignite { 0% { opacity: 0; } 8% { opacity: 1; } 16% { opacity: .15; } 26% { opacity: 1; } 34% { opacity: .3; } 50%, 100% { opacity: 1; } }
@keyframes lineIn { from { transform: scaleX(0); } }
@keyframes monthIn { from { opacity: 0; letter-spacing: .9em; } }
@keyframes eventIn { from { opacity: 0; transform: translateX(-28px) skewX(-6deg); filter: blur(3px); } }
@keyframes alertIn { 0% { opacity: 0; transform: translateX(46px) skewX(-10deg); } 70% { transform: translateX(-5px); } }
@keyframes fillIn { from { transform: scaleX(0); } }
@keyframes drawArc { from { stroke-dashoffset: var(--len); } }
@keyframes sideInL { from { opacity: 0; transform: rotateY(40deg) translateX(-30px); } }
@keyframes sideInR { from { opacity: 0; transform: rotateY(-40deg) translateX(30px); } }
@keyframes vsIn { 0% { opacity: 0; transform: scale(2.4); } 50% { opacity: 1; transform: scale(.8); } }
@keyframes rowIn { from { opacity: 0; transform: translateX(-14px); } }

/* ---------- hover unic, pe fiecare tip de chenar ---------- */
@keyframes rgbJitter {
  0% { text-shadow: 2px 0 var(--magenta), -2px 0 var(--cyan); transform: translate(0, 0); }
  33% { text-shadow: -3px 0 var(--magenta), 3px 0 var(--cyan); transform: translate(1px, -1px); }
  66% { text-shadow: 0 0 18px var(--c, var(--cyan)); transform: translate(-1px, 1px); }
  100% { text-shadow: 2px 0 var(--magenta), -2px 0 var(--cyan); transform: translate(0, 0); }
}
@keyframes flicker { 0%, 100% { opacity: 1; } 20% { opacity: .25; } 40% { opacity: 1; } 60% { opacity: .55; } }
@keyframes spinAng { to { --ang: 360deg; } }

/* 1. metrici: ridicare + chenar de lumină care se rotește + cifre cu glitch RGB */
.metric { transition: transform .3s cubic-bezier(.2,.8,.2,1), box-shadow .3s; }
.metric::after {
  content: ""; position: absolute; inset: 0; border-radius: inherit; padding: 1.5px; pointer-events: none; opacity: 0;
  background: conic-gradient(from var(--ang), transparent 0 62%, var(--c) 80%, #fff 84%, transparent 90%);
  -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0); -webkit-mask-composite: xor;
  mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0); mask-composite: exclude; transition: opacity .25s;
}
.metric:hover { transform: translateY(-7px) scale(1.025);
  box-shadow: inset 0 1px 0 rgba(255,255,255,0.25), 0 22px 48px color-mix(in srgb, var(--c) 28%, transparent); }
.metric:hover::after { opacity: 1; animation: spinAng 1.6s linear infinite; }
.metric:hover .value { animation: rgbJitter .45s steps(3) infinite; }

/* 2. evenimente: fascicul de scanare orizontal + data cu aberație cromatică */
.event .beam { position: absolute; top: 0; bottom: 0; width: 35%; left: -45%; pointer-events: none; transform: skewX(-20deg);
  background: linear-gradient(90deg, transparent, color-mix(in srgb, var(--c) 26%, transparent), transparent); }
.event:hover .beam { animation: beamX .75s ease-out; }
.event:hover .date-box .d { animation: rgbJitter .4s steps(2) 2; }
.event:hover .chip { animation: flicker .5s steps(2) 1; }
.event:hover { opacity: 1; }
.event:hover .title { color: var(--c); text-shadow: 0 0 14px color-mix(in srgb, var(--c) 60%, transparent); transition: color .2s; }
@keyframes beamX { to { left: 120%; } }

/* 3. hero: reflexie holografică + glitch intensificat */
.hero .shine { position: absolute; inset: -60% -20%; pointer-events: none; transform: translateX(-70%) rotate(8deg);
  background: linear-gradient(115deg, transparent 38%, rgba(255,255,255,0.10) 46%, rgba(5,217,232,0.16) 50%,
              rgba(255,42,109,0.14) 54%, transparent 62%); }
.hero:hover .shine { animation: holo 1.3s cubic-bezier(.4,0,.2,1); }
.hero:hover .glitch::before { animation-duration: .45s; opacity: 1; }
.hero:hover .glitch::after { animation-duration: .38s; opacity: 1; }
@keyframes holo { to { transform: translateX(70%) rotate(8deg); } }

/* 4. avertizări: zguduitură de alarmă + scanare verticală + margine care pâlpâie */
.alert .beam { position: absolute; left: 0; right: 0; height: 40%; top: -45%; pointer-events: none;
  background: linear-gradient(180deg, transparent, color-mix(in srgb, var(--c) 20%, transparent), transparent); }
.alert:hover { animation: jolt .32s steps(3); }
.alert:hover .beam { animation: beamY .7s ease-out; }
.alert:hover .edge { width: 7px; animation: flicker .35s steps(2) infinite; }
@keyframes jolt { 0% { transform: translate(-3px, 1px); } 33% { transform: translate(3px, -1px); } 66% { transform: translate(-1px, 0); } 100% { transform: none; } }
@keyframes beamY { to { top: 110%; } }

/* 5. profil: hologramă cu linie de scanare */
.profile::after { content: ""; position: absolute; left: 0; right: 0; top: 0; height: 2px; opacity: 0; pointer-events: none;
  background: var(--cyan); box-shadow: 0 0 14px var(--cyan); }
.profile:hover::after { opacity: .9; animation: scanY 1.3s linear infinite; }
.profile:hover .id { animation: flicker .9s steps(2) infinite; color: var(--cyan); }
@keyframes scanY { from { top: 0; } to { top: 100%; } }

/* 6. RI vs SV: înclinare 3D + VS pulsează */
.versus { perspective: 1000px; }
.versus .side { transition: transform .45s cubic-bezier(.2,.8,.2,1), box-shadow .45s; }
.versus .side:first-child:hover { transform: rotateY(9deg) translateZ(14px); box-shadow: 0 0 40px color-mix(in srgb, var(--c) 30%, transparent); }
.versus .side:last-child:hover { transform: rotateY(-9deg) translateZ(14px); box-shadow: 0 0 40px color-mix(in srgb, var(--c) 30%, transparent); }
.versus:hover .vs { animation: vsPulse .55s ease-in-out infinite alternate; }
@keyframes vsPulse { from { transform: scale(1) rotate(0); } to { transform: scale(1.3) rotate(-8deg); text-shadow: 3px 0 var(--magenta), -3px 0 var(--cyan); } }

/* 7. tabel: rândul alunecă, cu bară neon la stânga */
table.neon tbody tr td { transition: transform .25s, background .25s; }
table.neon tbody tr:hover td { transform: translateX(6px); background: rgba(5,217,232,0.07); }
table.neon tbody tr:hover td:first-child { box-shadow: inset 3px 0 0 var(--cyan); }

/* 8. încărcare: inelul se rotește, cifra tremură */
.load .ring svg { transition: transform .9s cubic-bezier(.2,.8,.2,1); }
.load:hover .ring svg { transform: rotate(270deg); }
.load:hover .num { animation: rgbJitter .4s steps(2) infinite; }
.load:hover .feat .fill { filter: brightness(1.4); }

/* 9. stări goale */
.empty:hover .big { animation: flicker .7s steps(2) infinite; }

/* 10. butoane: text cu glitch */
.stButton > button:hover, .stFormSubmitButton > button:hover { animation: btnGlitch .35s steps(2) 2; }
@keyframes btnGlitch {
  0% { text-shadow: 2px 0 var(--magenta), -2px 0 var(--cyan); letter-spacing: .16em; }
  50% { text-shadow: -2px 0 var(--magenta), 2px 0 var(--cyan); letter-spacing: .1em; }
}

/* 11. navigare: textul alunecă, cu aberație cromatică */
[data-testid="stSidebar"] [data-testid="stRadio"] label p { transition: transform .2s, text-shadow .2s; }
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover p { transform: translateX(6px); text-shadow: -1px 0 var(--magenta), 1px 0 var(--cyan); }

/* 12. câmpuri: lumina pulsează cât timp scrii */
[data-baseweb="input"]:focus-within, [data-baseweb="textarea"]:focus-within { animation: focusPulse 1.8s ease-in-out infinite; }
@keyframes focusPulse { 0%, 100% { box-shadow: 0 0 0 1px var(--cyan), 0 0 16px rgba(5,217,232,0.2); }
                        50% { box-shadow: 0 0 0 1px var(--magenta), 0 0 30px rgba(255,42,109,0.3); } }
[data-testid="stChatInput"]:focus-within { animation: focusPulse 2.2s ease-in-out infinite; }

/* =================== ASISTENTUL ORA =================== */
.ora .ora-eye { transform-box: fill-box; transform-origin: center; animation: oraBlink 4.6s infinite; }
.ora .ora-scan { animation: oraScan 2.2s linear infinite; }
.ora .ora-tuft { animation: oraTuft 2.8s ease-in-out infinite; }
.ora .ora-hex { stroke-dasharray: 18 6; animation: oraHex 6s linear infinite; }
.ora .ora-core { transform-box: fill-box; transform-origin: center; animation: oraCore 1.8s ease-in-out infinite; }
.ora.thinking .ora-eyes { animation: oraLook 1.1s ease-in-out infinite; }
.ora.thinking .ora-eye { fill: #f9f002; }
@keyframes oraBlink { 0%, 93%, 100% { transform: scaleY(1); } 96% { transform: scaleY(.12); } }
@keyframes oraScan { from { transform: translateY(0); } to { transform: translateY(22px); } }
@keyframes oraTuft { 0%, 100% { opacity: .85; } 50% { opacity: 1; filter: drop-shadow(0 0 6px #ff2a6d); } }
@keyframes oraHex { to { stroke-dashoffset: -240; } }
@keyframes oraCore { 0%, 100% { transform: scale(1); opacity: .8; } 50% { transform: scale(1.35); opacity: 1; } }
@keyframes oraLook { 0%, 100% { transform: translateX(-5px); } 50% { transform: translateX(5px); } }
@keyframes oraFloat { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-7px); } }

.chat-head { display: grid; grid-template-columns: 124px 1fr auto; gap: 24px; align-items: center; padding: 22px 28px; margin-bottom: 18px; }
.chat-head::after { content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 2px;
  background: linear-gradient(90deg, var(--cyan), var(--magenta)); box-shadow: 0 0 16px var(--cyan); }
.chat-head .ora { width: 116px; height: 116px; filter: drop-shadow(0 0 20px rgba(5,217,232,0.45)); animation: oraFloat 4.2s ease-in-out infinite; }
.chat-head:hover .ora { animation: oraFloat .9s ease-in-out infinite; filter: drop-shadow(0 0 30px rgba(255,42,109,0.6)); }
.chat-head .name { font-family: var(--display); font-weight: 900; font-size: 2.3rem; letter-spacing: .2em; color: #fff; line-height: 1;
  text-shadow: 3px 0 var(--magenta), -3px 0 var(--cyan), 0 0 22px rgba(5,217,232,0.6); }
.chat-head .role { font-family: 'Chakra Petch', var(--body); font-size: 1.02rem; color: #c9cff0; margin-top: 8px; }
.chat-head .caps { font-family: var(--mono); font-size: .68rem; letter-spacing: .18em; color: var(--muted); margin-top: 10px; text-transform: uppercase; }
.chat-head .caps b { color: var(--yellow); font-weight: 600; }

.chat-log { display: flex; flex-direction: column; gap: 16px; margin: 6px 0 18px; font-family: 'Chakra Petch', var(--body); }
.msg { display: flex; align-items: flex-end; gap: 12px; max-width: 84%; animation: msgIn .45s cubic-bezier(.2,.8,.2,1) backwards; }
.msg.me { margin-left: auto; flex-direction: row-reverse; }
.msg .ava { flex: 0 0 54px; }
.msg .ava .ora { width: 54px; height: 54px; filter: drop-shadow(0 0 10px rgba(5,217,232,0.5)); }
.me-ava { flex: 0 0 40px; width: 40px; height: 40px; display: grid; place-items: center; font-family: var(--display); font-weight: 700;
  font-size: .72rem; letter-spacing: .08em; color: #04050d; background: linear-gradient(135deg, var(--magenta), #ff71ce);
  clip-path: polygon(25% 0, 75% 0, 100% 50%, 75% 100%, 25% 100%, 0 50%); box-shadow: 0 0 18px var(--magenta); }
.bubble { position: relative; padding: 12px 18px 14px; border-radius: 18px 18px 18px 4px; font-size: 1.0rem; line-height: 1.6;
  letter-spacing: .015em; color: #eef1ff; font-weight: 500;
  background: linear-gradient(135deg, rgba(5,217,232,0.13), rgba(255,255,255,0.03));
  border: 1px solid rgba(5,217,232,0.40); backdrop-filter: var(--blur); -webkit-backdrop-filter: var(--blur);
  box-shadow: inset 3px 0 0 var(--cyan), inset 0 1px 0 rgba(255,255,255,0.18), 0 0 26px rgba(5,217,232,0.12);
  transition: transform .25s, box-shadow .25s; }
.msg.me .bubble { border-radius: 18px 18px 4px 18px; border-color: rgba(255,42,109,0.50);
  background: linear-gradient(135deg, rgba(255,42,109,0.22), rgba(255,42,109,0.05));
  box-shadow: inset -3px 0 0 var(--magenta), inset 0 1px 0 rgba(255,255,255,0.18), 0 0 26px rgba(255,42,109,0.15); }
.bubble .who { font-family: var(--mono); font-size: .62rem; letter-spacing: .24em; text-transform: uppercase; color: var(--cyan); margin-bottom: 6px; }
.msg.me .bubble .who { color: #ff8db1; text-align: right; }
.bubble b { color: var(--yellow); font-weight: 600; }
.bubble .li { padding-left: 18px; position: relative; }
.bubble .li::before { content: "▸"; position: absolute; left: 2px; color: var(--cyan); text-shadow: 0 0 8px var(--cyan); }
.msg.bot .bubble:hover { transform: translateX(4px);
  box-shadow: inset 3px 0 0 var(--cyan), inset 0 1px 0 rgba(255,255,255,0.2), 0 0 42px rgba(5,217,232,0.32); }
.msg.me .bubble:hover { transform: translateX(-4px) rotate(-.4deg);
  box-shadow: inset -3px 0 0 var(--magenta), 0 0 42px rgba(255,42,109,0.35); }
.msg:hover .ava .ora .ora-eyes { animation: oraLook .9s ease-in-out 1; }

/* textul nou al asistentului apare linie cu linie, ca un terminal care decodează */
.msg.fresh .ln { animation: decodeLine .55s steps(14) backwards; animation-delay: calc(.15s + var(--d) * 110ms); }
.msg.fresh .ln:last-child::after { content: "▌"; color: var(--cyan); margin-left: 3px; animation: caret .9s steps(1) infinite; }
@keyframes decodeLine {
  0% { opacity: 1; clip-path: inset(0 100% 0 0); text-shadow: 3px 0 var(--magenta), -3px 0 var(--cyan); }
  100% { opacity: 1; clip-path: inset(0 0 0 0); }
}
@keyframes caret { 50% { opacity: 0; } }
@keyframes msgIn { from { opacity: 0; transform: translateY(14px) scale(.98); filter: blur(4px); } }
.dots { display: inline-flex; gap: 5px; margin-right: 10px; vertical-align: middle; }
.dots i { width: 7px; height: 7px; background: var(--yellow); box-shadow: 0 0 8px var(--yellow); animation: dot 1s ease-in-out infinite; }
.dots i:nth-child(2) { animation-delay: .15s; } .dots i:nth-child(3) { animation-delay: .3s; }
@keyframes dot { 0%, 100% { transform: translateY(0); opacity: .4; } 50% { transform: translateY(-6px); opacity: 1; } }

@media (max-width: 760px) { .chat-head { grid-template-columns: 80px 1fr; } .chat-head .ora { width: 76px; height: 76px; } .msg { max-width: 100%; } }
"""


def inject():
    st.markdown(f"<style>{CSS}{CSS_FX}</style>", unsafe_allow_html=True)


FX_SCRIPT = r"""
<script>
(function () {
  var P = window.parent, D = P.document;
  if (P.__csieFx) return;
  P.__csieFx = true;
  var CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#$%&@<>/[]=+";
  var timers = new P.Map();

  // titlurile se „decodează” din caractere aleatoare (modificăm doar nodul de text existent)
  function scramble(el) {
    var node = null;
    for (var i = 0; i < el.childNodes.length; i++) { if (el.childNodes[i].nodeType === 3) { node = el.childNodes[i]; break; } }
    if (!node) return;
    if (timers.has(el)) P.clearInterval(timers.get(el));
    var frame = 0, total = 20;
    var id = P.setInterval(function () {
      var target = el.getAttribute("data-text") || "";
      var out = "";
      for (var k = 0; k < target.length; k++) {
        var ch = target[k];
        out += (ch === " " || k < (frame / total) * target.length) ? ch : CHARS[Math.floor(Math.random() * CHARS.length)];
      }
      node.nodeValue = out;
      if (++frame > total) { P.clearInterval(id); timers.delete(el); node.nodeValue = target; }
    }, 38);
    timers.set(el, id);
  }

  // repornește animațiile de intrare la fiecare schimbare de tab
  function replay() {
    var main = D.querySelector('[data-testid="stMainBlockContainer"]') || D.querySelector(".block-container");
    if (!main) return;
    main.classList.remove("enter");
    void main.offsetWidth;
    main.classList.add("enter");
    P.setTimeout(function () { D.querySelectorAll(".scramble").forEach(scramble); }, 480);
  }

  var last = null;
  function check() {
    var marker = D.querySelector(".px[data-page]");
    if (!marker) return;
    var key = marker.getAttribute("data-page");
    if (key !== last) { last = key; replay(); }
  }
  new P.MutationObserver(check).observe(D.body, { subtree: true, childList: true, attributes: true, attributeFilter: ["data-page"] });
  check();
})();
</script>
"""


def fx():
    """Scriptul care pornește tranzițiile. Rulează o singură dată pe sesiune (iframe invizibil)."""
    import streamlit.components.v1 as components
    components.html(FX_SCRIPT, height=0)


def page_transition(key: str, label: str):
    offsets = [-14, 20, -8, 26, -22, 10, -16, 6]
    bars = "".join(f'<span class="px-bar" style="--b:{i};--x:{x}%"></span>' for i, x in enumerate(offsets))
    _html(f'<div class="px" data-page="{esc(key)}" aria-hidden="true"><div class="px-bg"></div>{bars}'
          f'<div class="px-scan"></div><div class="px-text"><div class="px-tag">◢ acces autorizat ◣</div>'
          f'<div class="px-title">{esc(label)}</div><div class="px-log">nod CSIE · sincronizare calendar · OK</div>'
          f'</div></div>')


# --------------------------------------------------------------- personajul ORA
def ora(size: int = 46, thinking: bool = False) -> str:
    """ORA: bufniță-robot (bufnița = studiu, noaptea = neon). Numele vine de la „oră”."""
    cls = "ora thinking" if thinking else "ora"
    return (
        f'<svg class="{cls}" viewBox="0 0 120 120" width="{size}" height="{size}" xmlns="http://www.w3.org/2000/svg">'
        '<defs><linearGradient id="oraBody" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#232a66"/>'
        '<stop offset="1" stop-color="#080a1a"/></linearGradient>'
        '<linearGradient id="oraEdge" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#05d9e8"/>'
        '<stop offset=".55" stop-color="#a78bfa"/><stop offset="1" stop-color="#ff2a6d"/></linearGradient>'
        '<clipPath id="oraVisor"><rect x="26" y="46" width="68" height="24" rx="12"/></clipPath></defs>'
        '<polygon class="ora-hex" points="60,4 108,32 108,88 60,116 12,88 12,32" fill="rgba(5,217,232,0.05)" '
        'stroke="url(#oraEdge)" stroke-width="2.5"/>'
        '<path class="ora-tuft" d="M31 42 L23 13 L48 31 Z" fill="#ff2a6d"/>'
        '<path class="ora-tuft" d="M89 42 L97 13 L72 31 Z" fill="#ff2a6d"/>'
        '<path d="M24 46 Q24 29 44 29 L76 29 Q96 29 96 46 L96 77 Q96 99 60 101 Q24 99 24 77 Z" fill="url(#oraBody)" '
        'stroke="rgba(255,255,255,0.28)" stroke-width="1.5"/>'
        '<path d="M34 34 L52 34" stroke="rgba(255,255,255,0.35)" stroke-width="2" stroke-linecap="round"/>'
        '<rect x="26" y="46" width="68" height="24" rx="12" fill="#03040b" stroke="url(#oraEdge)" stroke-width="2"/>'
        '<g class="ora-eyes"><rect class="ora-eye" x="35" y="52" width="17" height="12" rx="6" fill="#05d9e8"/>'
        '<rect class="ora-eye" x="68" y="52" width="17" height="12" rx="6" fill="#05d9e8"/></g>'
        '<g clip-path="url(#oraVisor)"><rect class="ora-scan" x="26" y="46" width="68" height="3" '
        'fill="rgba(255,255,255,0.55)"/></g>'
        '<path d="M55.5 74 L64.5 74 L60 82 Z" fill="#f9f002"/>'
        '<path d="M38 89 L50 89 L54 93 L66 93 L70 89 L82 89" stroke="#05d9e8" stroke-width="1.6" fill="none" opacity=".75"/>'
        '<circle class="ora-core" cx="60" cy="93" r="2.6" fill="#f9f002"/>'
        '</svg>')


def chat_header(llm_on: bool, model: str):
    status = (f'<span class="status" style="--c:#39ff88">LLM LOCAL · {esc(model)}</span>' if llm_on
              else '<span class="status" style="--c:#f9f002">MOD REGULI · OLLAMA OPRIT</span>')
    _html(f"""
    <div class="glass chat-head">
      {ora(116)}
      <div><div class="kicker"><span class="dot"></span><span class="type" style="--n:24">asistent · doar citire</span></div>
        <div class="name glitch scramble" data-text="ORA">ORA</div>
        <div class="role">Asistentul calendarului tău. Întreabă-mă în română, eu caut în calendar.</div>
        <div class="caps">examene · termene · vacanțe · <b>conflicte</b> · încărcare</div></div>
      <div>{status}</div>
    </div>""")


CALLSIGN_WORDS = ["NOVA", "AXON", "VEGA", "ORION", "NEXUS", "PIXEL", "KAIRO", "ZENITH", "ECHO", "FLUX",
                  "ION", "LYNX", "QUASAR", "RAVEN", "SYNTH", "TITAN", "VOLT", "ZEPHYR", "CIPHER", "HELIX"]


def callsign(student_id: str) -> str:
    """Nume de cod futurist pentru student, mereu același pentru același ID (ex. ST_0001 -> AXON-001)."""
    digits = "".join(ch for ch in str(student_id) if ch.isdigit()) or "0"
    number = int(digits)
    return f"{CALLSIGN_WORDS[number % len(CALLSIGN_WORDS)]}-{number:03d}"


def _answer_lines(text: str) -> str:
    lines = []
    for i, raw in enumerate(l for l in str(text).split("\n") if l.strip()):
        line = esc(raw.strip())
        line = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", line)
        if line.startswith("- "):
            lines.append(f'<div class="ln li" style="--d:{i}">{line[2:]}</div>')
        else:
            lines.append(f'<div class="ln" style="--d:{i}">{line}</div>')
    return "".join(lines)


def chat_log_html(history: list, student_id: str, welcome: str = "", fresh: bool = False,
                  thinking: bool = False) -> str:
    parts = []
    if welcome and not history:
        parts.append(f'<div class="msg bot"><div class="ava">{ora(46)}</div><div class="bubble">'
                     f'<div class="who">ORA</div><div class="txt">{_answer_lines(welcome)}</div></div></div>')
    for i, m in enumerate(history):
        is_last = i == len(history) - 1
        if m["role"] == "user":
            parts.append(f'<div class="msg me"><div class="me-ava">{esc(callsign(student_id)[:2])}</div>'
                         f'<div class="bubble"><div class="who">{esc(callsign(student_id))}</div>'
                         f'<div class="txt">{esc(m["content"])}</div></div></div>')
        else:
            cls = "msg bot fresh" if (fresh and is_last) else "msg bot"
            parts.append(f'<div class="{cls}"><div class="ava">{ora(46)}</div><div class="bubble">'
                         f'<div class="who">ORA</div><div class="txt">{_answer_lines(m["content"])}</div></div></div>')
    if thinking:
        parts.append(f'<div class="msg bot"><div class="ava">{ora(46, thinking=True)}</div><div class="bubble">'
                     f'<div class="who">ORA · procesez</div><div class="txt"><span class="dots"><i></i><i></i><i></i></span>'
                     f'caut în calendar...</div></div></div>')
    return f'<div class="chat-log">{"".join(parts)}</div>'