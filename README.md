# Smart Academic Calendar · CSIE

Calendar academic inteligent pentru studenții de licență de la CSIE (ASE București), anul universitar 2026-2027.

Aplicația pornește de la calendarul oficial ASE, care e greu de citit, și arată fiecărui student doar ce îl privește: testele, examenele și proiectele grupei lui, vacanțele, sesiunile și evenimentele personale. Îl avertizează când are două examene în aceeași zi, îi arată cât de încărcată e fiecare săptămână și îi răspunde la întrebări în limba română prin asistentul ORA.

Proiect de seminar la Fundamentele Inteligenței Artificiale (FIA). Rulează **integral local**, pe calculatorul tău, fără cont și fără server.

---

## Cuprins

1. [Ce face aplicația](#1-ce-face-aplicația)
2. [Ce trebuie să instalezi](#2-ce-trebuie-să-instalezi)
3. [Instalare pas cu pas](#3-instalare-pas-cu-pas)
4. [Pornirea aplicației, de fiecare dată](#4-pornirea-aplicației-de-fiecare-dată)
5. [Tutorial: cum folosești aplicația](#5-tutorial-cum-folosești-aplicația)
6. [Asistentul ORA cu LLM local (opțional)](#6-asistentul-ora-cu-llm-local-opțional)
7. [Probleme frecvente și soluții](#7-probleme-frecvente-și-soluții)
8. [Cum e construit proiectul](#8-cum-e-construit-proiectul)
9. [Rezultate](#9-rezultate)
10. [Echipa](#10-echipa)

---

## 1. Ce face aplicația

| Funcție | Ce vede studentul | Model de IA folosit |
| --- | --- | --- |
| Calendar personalizat | Doar evenimentele grupei, seriei, anului și specializării lui | KG, graf de cunoștințe |
| Avertizări | Două examene în aceeași zi, termen mâine, zi aglomerată, test în vacanță | RI, reguli DACĂ-ATUNCI |
| Clasificare automată | Categoria unui eveniment (test, examen, proiect...) din titlu și descriere | SV (Naive Bayes, k-NN, Decision Tree) comparat cu RI |
| Încărcare academică | Cât de plină e fiecare săptămână | KM, K-means |
| Asistentul ORA | Răspunsuri în română: „Ce examene am în ianuarie?” | GE, LLM local (sau mod pe reguli) |
| Notificări | Cu 7 zile și cu o zi înaintea fiecărui eveniment | - |

Datele despre studenți și profesori sunt **sintetice** (inventate, fără date personale reale). Calendarul oficial e preluat din Hotărârea Senatului ASE nr. 90/24.06.2026.

---

## 2. Ce trebuie să instalezi

### Obligatoriu

| Program | De ce îți trebuie | De unde |
| --- | --- | --- |
| **Python 3.10, 3.11 sau 3.12** (merge și 3.9) | Limbajul în care e scris proiectul | https://www.python.org/downloads/ |
| **Visual Studio Code** | Editorul în care deschizi proiectul și ai terminalul | https://code.visualstudio.com/ |

### Extensii VS Code

Le instalezi din VS Code: bara din stânga, iconița cu pătrățele (Extensions), sau `Cmd+Shift+X` pe Mac și `Ctrl+Shift+X` pe Windows. Cauți numele și apeși **Install**.

| Extensie | Obligatorie? | La ce folosește |
| --- | --- | --- |
| **Python** (Microsoft) | Da | Rulează și înțelege codul Python. Instalează automat și Pylance și Python Debugger |
| **Pylance** (Microsoft) | Vine cu Python | Colorează codul și arată erorile |
| **Python Debugger** (Microsoft) | Vine cu Python | Butoanele din meniul Run and Debug |
| Rainbow CSV | Nu | Face fișierele de date `.csv` ușor de citit |
| Even Better TOML | Nu | Colorează fișierul de setări `.streamlit/config.toml` |

### Opțional

| Program | De ce | De unde |
| --- | --- | --- |
| **Ollama** | Ca asistentul ORA să folosească un LLM real. Fără el, ORA merge pe reguli | https://ollama.com/download |
| Conexiune la internet la prima pornire | Pentru fonturile futuriste. Fără internet, aplicația folosește fonturile sistemului | - |

Bibliotecile Python (pandas, scikit-learn, streamlit etc.) **nu** le instalezi de mână: se instalează toate cu o singură comandă, la pasul 3.

### Cerințe minime de calculator

- Windows 10/11, macOS 11 sau mai nou, ori Linux
- 4 GB RAM (8 GB dacă folosești Ollama)
- Aproximativ 1 GB liber (plus 5 GB pentru modelul Ollama, dacă îl folosești)

---

## 3. Instalare pas cu pas

Instalarea se face **o singură dată**. Durează în jur de 5 minute.

### Pasul 1. Instalează Python

**Windows**
1. Descarcă Python de pe https://www.python.org/downloads/
2. Pornește instalarea și **bifează căsuța „Add python.exe to PATH”** din primul ecran. E foarte important.
3. Apasă **Install Now**.

**macOS**
1. Descarcă Python de pe https://www.python.org/downloads/ și instalează-l ca pe orice aplicație.
2. Pe Mac, comanda se numește `python3`, nu `python`. Folosește `python3` peste tot unde scrie `python` până activezi mediul virtual (pasul 4).

**Verificare.** Deschide un terminal și scrie:

```bash
python --version      # Windows
python3 --version     # macOS / Linux
```

Trebuie să vezi ceva de genul `Python 3.12.4`.

### Pasul 2. Dezarhivează și deschide proiectul în VS Code

1. Dezarhivează arhiva proiectului într-un loc ușor de găsit, de exemplu în Documente.
2. Deschide VS Code, apoi **File > Open Folder** și alege folderul `smart-academic-calendar`.
3. Verifică: în lista de fișiere din stânga trebuie să vezi direct `run_pipeline.py`, `requirements.txt`, `web_app`, `config` etc. Dacă vezi doar un alt folder în care stau acestea, ai deschis folderul greșit: deschide-l pe cel din interior.

> **Sfat:** evită spațiile și diacriticele în numele folderelor (ex. `Proiecte FIA`). Merge și așa, dar comenzile din terminal devin mai încurcate.

### Pasul 3. Deschide terminalul din VS Code

Meniul **Terminal > New Terminal**, sau tastele `` Ctrl+` `` (Ctrl și tasta de sub Esc).

Jos apare o fereastră în care scrii comenzi. Terminalul e deja în folderul proiectului.

> **Ce e terminalul?** E locul unde îi dai calculatorului comenzi scrise. Scrii comanda, apeși **Enter** și aștepți să termine. Când apare din nou rândul cu numele folderului, poți scrie următoarea comandă.

### Pasul 4. Creează mediul virtual

Mediul virtual e un folder (`.venv`) în care se instalează bibliotecile proiectului, separat de restul calculatorului. Așa nu strici nimic altceva.

**Windows**
```bash
python -m venv .venv
.venv\Scripts\activate
```

**macOS / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

Prima comandă creează mediul, a doua îl **activează**. Când e activ, la începutul rândului din terminal apare `(.venv)`.

> De aici încolo, cu `(.venv)` activ, comanda e `python` pe toate sistemele, inclusiv pe Mac.

### Pasul 5. Instalează bibliotecile

```bash
python -m pip install -r requirements.txt
```

Comanda citește lista din `requirements.txt` și instalează tot ce trebuie. Durează 1-3 minute. La final trebuie să scrie `Successfully installed ...`.

### Pasul 6. Generează datele și antrenează modelele

```bash
python run_pipeline.py
```

Comanda face, pe rând:
1. structura academică: 6 specializări, 26 de serii, 52 de grupe, 156 de studenți și 30 de profesori sintetici
2. cele 43 de evenimente oficiale ASE
3. cele 800 de evenimente sintetice: teste, examene, proiecte, personale și extracurriculare
4. curățarea datelor
5. analiza exploratorie și graficele (în `docs/figures`)
6. antrenarea modelelor de clasificare și clusterizare

Durează aproximativ 30 de secunde. La final scrie `Gata în ... s.` Mesajul „Matplotlib is building the font cache” e normal la prima rulare.

### Pasul 7. Pornește aplicația

```bash
streamlit run web_app/app.py
```

Se deschide singur browserul, la adresa **http://localhost:8501**. Dacă nu se deschide, copiezi adresa în browser.

Prima dată, Streamlit te poate întreba de o adresă de e-mail. Apeși **Enter** și treci mai departe.

### Pasul 8. Selectează Python-ul din .venv în VS Code

Fără pasul ăsta, VS Code poate sublinia cu galben importurile, chiar dacă aplicația merge.

1. `Cmd+Shift+P` (Mac) sau `Ctrl+Shift+P` (Windows)
2. Scrii **Python: Select Interpreter** și apeși Enter
3. Alegi varianta care conține **`.venv`**

---

## 4. Pornirea aplicației, de fiecare dată

După prima instalare, îți ajung **două comenzi**, din terminalul VS Code:

**Windows**
```bash
.venv\Scripts\activate
streamlit run web_app/app.py
```

**macOS / Linux**
```bash
source .venv/bin/activate
streamlit run web_app/app.py
```

**Oprirea aplicației:** dai click în terminal și apeși `Ctrl+C`.

### Varianta fără comenzi: butoanele din VS Code

În bara din stânga, iconița cu ▷ și gândăcel (**Run and Debug**). Sus alegi din listă:

| Configurație | Ce face |
| --- | --- |
| 1. Pipeline complet (date + modele) | Echivalentul `python run_pipeline.py` |
| 2. Aplicația web (Streamlit) | Pornește site-ul |
| 3. Teste (pytest) | Rulează testele automate |

Apoi apeși butonul verde ▷.

### Comenzi utile

| Comandă | Ce face |
| --- | --- |
| `python run_pipeline.py` | Regenerează toate datele și modelele. O rulezi când se schimbă codul de date |
| `python run_pipeline.py --data-only` | Doar datele, fără antrenarea modelelor |
| `pytest` | Rulează cele 33 de teste. Trebuie să scrie `33 passed` |
| `streamlit run web_app/app.py --server.port 8502` | Pornește aplicația pe alt port, dacă 8501 e ocupat |
| `deactivate` | Iese din mediul virtual |

---

## 5. Tutorial: cum folosești aplicația

### 5.1. Bara din stânga

| Element | Ce face |
| --- | --- |
| **Rol** | Student, Profesor sau Administrator. Funcțiile complete sunt la Student |
| **Data de azi (simulare)** | Ziua „de azi” pentru aplicație. O poți muta oriunde în anul universitar, ca să vezi cum arată calendarul înainte de sesiune, în vacanță etc. |
| **Profil student** | Alegi unul dintre cei 156 de studenți sintetici. Cartonașul de dedesubt arată specializarea, anul, seria și grupa |
| **Navigare** | Paginile aplicației |

La fiecare schimbare de pagină rulează o scurtă animație de tranziție, apoi pagina se construiește bucată cu bucată.

### 5.2. Calendarul meu

- **Cele 4 carduri de sus:** următorul eveniment, termenele din următoarele 7 zile, următorul examen și numărul de avertizări.
- **Filtrele:** categorii (test, examen, proiect...), interval (de azi înainte, săptămâna asta, luna asta, tot anul) și afișare **Cronologie** (carduri) sau **Tabel**.
- **Comutatorul „Arată începuturile și sfârșiturile de perioade”** ascunde sau arată marcajele vacanțelor și sesiunilor.
- **Linia galbenă „AZI”** desparte trecutul de viitor.
- **„De ce văd acest eveniment?”** (jos): alegi un eveniment și vezi drumul din graful de cunoștințe (student > grupă > serie > eveniment) și demonstrația pas cu pas prin reguli.

### 5.3. Asistent (ORA)

ORA e asistentul conversațional: o bufniță-robot care caută în calendarul tău. Poate doar să citească, nu modifică nimic.

1. Dacă vrei să începi repede, apeși pe una dintre cele 4 întrebări sugerate.
2. Sau scrii jos, în bara de chat, și apeși Enter.

Exemple de întrebări:

| Întrebare | Ce răspunde |
| --- | --- |
| Ce examene am în ianuarie? | Lista examenelor din ianuarie |
| și în februarie? | Ține minte că vorbeați despre examene și caută în februarie |
| Ce termene am săptămâna asta? | Teste, examene, proiecte din săptămâna curentă |
| Ce am mâine? / Ce am pe 10.12? | Evenimentele dintr-o zi |
| Când începe vacanța? | Toate vacanțele, cu datele de început și de sfârșit |
| Când e sesiunea? | Perioadele de sesiune |
| Am conflicte? | Avertizările din următoarele 60 de zile |
| Cât de încărcată e săptămâna viitoare? | Clusterul K-means și numărul de sarcini |
| Care e următorul examen? | Doar primul examen care urmează |
| Șterge testul de mâine | Îți spune politicos că are doar acces de citire |

**Modul de lucru** (sub titlu):
- **Automat:** folosește LLM-ul dacă Ollama rulează, altfel regulile.
- **LLM local:** doar LLM (vezi secțiunea 6).
- **Reguli:** fără LLM. Înțelege întrebările de mai sus, e rapid și merge oriunde.

Butonul **Conversație nouă** șterge istoricul.

### 5.4. Avertizări

Situațiile problematice găsite de sistemul de reguli, fiecare cu regula care a declanșat-o:
- **roșu, gravitate ridicată:** două examene în aceeași zi, termen mâine
- **galben, gravitate medie:** test și examen în aceeași zi, zi cu 3 sau mai multe sarcini, test în vacanță

Comutatorul **„Doar de azi înainte”** din stânga arată și avertizările din trecut.

### 5.5. Încărcare academică

- **Cercul:** numărul de sarcini din săptămâna curentă și interpretarea clusterului K-means.
- **Barele:** câte examene, teste, proiecte etc. are săptămâna.
- **Graficul:** toate săptămânile anului, colorate după cluster. Linia galbenă punctată e săptămâna curentă.

### 5.6. Notificări

Notificările din platformă de azi și cele programate în următoarele 7 zile. Fiecare eveniment primește o notificare cu 7 zile înainte și una cu o zi înainte. Trimiterea pe e-mail e doar programată, nu se trimite efectiv (ar avea nevoie de un server de e-mail).

### 5.7. Evenimente personale

- Completezi **Titlu**, **Data** și, dacă vrei, **Descriere**, apoi apeși **Adaugă în calendar**.
- Evenimentul apare imediat în calendar și îl găsește și ORA.
- Din lista de dedesubt îl poți **modifica** sau **șterge**.

Evenimentele se salvează în `data/app/user_events.csv`, doar pe calculatorul tău.

### 5.8. Clasificare (RI vs SV)

Scrii titlul și descrierea unui eveniment și vezi ce categorie îi dau cele două abordări:
- **stânga:** regulile simbolice, cu cuvintele-cheie găsite
- **dreapta:** modelul învățat din date (k-NN)

Dedesubt e tabelul cu rezultatele tuturor metodelor pe același set de testare. Rândul galben e cel mai bun.

Încearcă: `Hackathon de securitate` sau `Predarea aplicației la Baze de date`.

### 5.9. Profesor și Administrator

- **Profesor:** alegi un cadru didactic și vezi evenimentele introduse de el (teste, examene, proiecte).
- **Administrator:** numărul de evenimente, distribuția pe categorii și raportul de curățare a datelor.

### 5.10. Scenariu gata făcut pentru demonstrație

1. Rol **Student**, profil **ST_0007**, data **20.01.2027** (cu 5 zile înainte de sesiunea de iarnă).
2. **Calendarul meu:** se văd examenele din sesiune.
3. **Avertizări:** apare un conflict real, două examene pe 29.01.2027 (Algebră liniară și Microeconomie).
4. **Asistent:** întreabă „Ce examene am în ianuarie?”, apoi „și în februarie?” (arată că ține minte contextul), apoi „Am conflicte?”.
5. **Încărcare academică:** arată săptămânile din sesiune.
6. **Clasificare:** scrie „Parțial la Econometrie” și arată că ambele abordări spun „Test”.

---

## 6. Asistentul ORA cu LLM local (opțional)

Fără Ollama, ORA răspunde în modul pe reguli. Cu Ollama, folosește un model de limbaj care rulează **pe calculatorul tău** (nimic nu pleacă pe internet după descărcarea modelului).

1. Instalează Ollama de pe https://ollama.com/download și pornește aplicația Ollama.
2. În terminal, o singură dată (descarcă aproximativ 4,7 GB):
   ```bash
   ollama pull qwen2.5:7b
   ```
3. Verifică:
   ```bash
   ollama list
   ```
   Trebuie să apară `qwen2.5:7b`.
4. Reîncarcă pagina Asistent. Sus trebuie să scrie **LLM LOCAL · qwen2.5:7b**, cu bulină verde.

Pe un calculator mai slab, poți folosi un model mai mic: `ollama pull qwen2.5:3b`, apoi schimbi în `config/settings.py` linia `OLLAMA_MODEL = "qwen2.5:3b"`.

Cum funcționează: LLM-ul nu are acces direct la date. Primește doar 5 funcții Python (caută evenimente, termene, perioade, avertizări, încărcare), le apelează și răspunde numai pe baza rezultatelor. Identitatea studentului vine din aplicație, nu din ce scrie utilizatorul.

---

## 7. Probleme frecvente și soluții

| Mesaj sau problemă | Cauza | Soluția |
| --- | --- | --- |
| `pip: command not found` | pip nu e în sistem sau mediul virtual nu e activ | Activează `.venv` (pasul 4) și folosește `python -m pip install -r requirements.txt` |
| `python: command not found` (Mac) | Pe Mac comanda e `python3` | Folosește `python3` până activezi `.venv` |
| `'python' is not recognized` (Windows) | Python nu e în PATH | Reinstalează Python și bifează „Add python.exe to PATH”. Sau folosește `py` în loc de `python` |
| Windows: `running scripts is disabled on this system` la activare | PowerShell blochează scripturile | Rulează o dată `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, răspunde `Y`, apoi activează din nou |
| `ModuleNotFoundError: No module named 'pandas'` (sau altă bibliotecă) | Bibliotecile nu sunt instalate în mediul activ | Verifică `(.venv)` la începutul rândului, apoi pasul 5 |
| `ModuleNotFoundError: No module named 'config'` | Comanda e rulată din alt folder | Rulează comenzile din folderul principal, cel cu `run_pipeline.py` |
| Pe pagină: „Sistem neinițializat” | Datele și modelele nu au fost generate | `python run_pipeline.py` |
| `Port 8501 is already in use` | Aplicația rulează deja în alt terminal | Închide celălalt terminal sau `streamlit run web_app/app.py --server.port 8502` |
| Importuri subliniate cu galben în VS Code | VS Code nu folosește Python-ul din `.venv` | Pasul 8: Python: Select Interpreter, varianta cu `.venv` |
| Calea cu spații dă eroare în terminal | Terminalul taie calea la primul spațiu | Pune calea între ghilimele: `cd "/Users/nume/Proiecte FIA/smart-academic-calendar"` |
| Titlurile nu au fontul futurist | Fonturile vin de pe internet | Conectează-te la internet și reîncarcă pagina |
| ORA scrie „Ollama oprit” deși l-ai instalat | Aplicația Ollama nu e pornită sau modelul lipsește | Pornește Ollama și verifică `ollama list` |
| Vreau să șterg evenimentele personale adăugate | - | Șterge fișierele `data/app/user_events.csv` și `data/app/user_targets.csv` |
| Am modificat codul și nu se vede nimic | Aplicația ține unele module în memorie | `Ctrl+C` în terminal, apoi pornește din nou aplicația |

---

## 8. Cum e construit proiectul

### Tehnologii

Python, pandas, scikit-learn (clasificare, K-means), networkx (graful de cunoștințe), matplotlib și Altair (grafice), Streamlit (interfața web), Ollama (LLM local), pytest (teste).

### Structura folderelor

```
smart-academic-calendar/
├── run_pipeline.py              rulează tot: date, curățare, grafice, modele
├── requirements.txt             lista bibliotecilor
├── .streamlit/config.toml       tema întunecată a aplicației
├── .vscode/                     setări VS Code și butoanele din Run and Debug
├── config/
│   ├── settings.py              toate constantele: anul, perioadele ASE, zilele libere, categoriile, seed 42
│   └── calendar_utils.py        funcții pentru date calendaristice și fișiere CSV
├── scripts/                     generarea și curățarea datelor
│   ├── build_reference_data.py          specializări, serii, grupe, studenți, profesori, discipline
│   ├── build_official_events.py         calendarul oficial ASE
│   ├── generate_academic_events.py      500 de teste, examene, proiecte
│   ├── generate_personal_extracurricular_events.py   300 de evenimente personale și extracurriculare
│   ├── merge_and_clean.py               reunirea și curățarea tuturor datelor
│   ├── build_ml_datasets.py             seturile pentru clasificare și clusterizare
│   ├── build_data_dictionary.py         dicționarul de date
│   └── eda.py                           analiza exploratorie și grafice
├── ai_models/                   cele 5 modele de IA
│   ├── knowledge_graph.py       KG: cine ce evenimente vede
│   ├── rule_engine.py           RI: reguli, înlănțuire înainte și înapoi, avertizări
│   ├── classification.py        SV: Naive Bayes, k-NN, Decision Tree vs reguli vs baseline
│   ├── clustering.py            KM: K-means, random vs k-means++
│   └── chatbot.py               GE: asistentul ORA
├── web_app/
│   ├── app.py                   paginile aplicației
│   ├── backend.py               leagă modelele între ele
│   ├── notifications.py         notificările
│   └── theme.py                 designul: sticlă, neon, animații, personajul ORA
├── data/
│   ├── reference/               structura academică
│   ├── raw/                     datele brute
│   ├── processed/               datele curate, seturile ML, modelele antrenate
│   └── app/                     evenimentele adăugate din aplicație
├── docs/
│   ├── figures/                 graficele analizei exploratorii
│   └── results/                 metricile modelelor (CSV și PNG)
└── tests/                       33 de teste automate
```

### Fluxul datelor

```
calendarul oficial ASE + date sintetice
        ↓  scripts/  (generare, curățare)
data/processed/all_events.csv
        ↓
KG (cine vede ce) → RI (avertizări) → KM (încărcare) → ORA (răspunsuri)
                         SV (clasificare) ⇄ RI (comparație)
        ↓
web_app/app.py  (interfața din browser)
```

### Decizii importante

- **Fără scurgere de date între antrenare și testare:** descrierile din aceeași familie de șabloane ajung toate fie la antrenare, fie la testare.
- **Numele disciplinelor sunt mascate** înainte de clasificare, pentru că aceeași disciplină are teste, examene și proiecte.
- **Modelul final SV se alege după validarea încrucișată**, nu după setul de testare.
- **Vacanțele și sesiunile nu se numără ca sarcini** la calculul încărcării.
- **Reproductibil:** seed 42 peste tot, deci aceleași date și aceleași rezultate la fiecare rulare.

---

## 9. Rezultate

Date sintetice, seed 42. Se regenerează cu `python run_pipeline.py`.

**Clasificarea evenimentelor (197 de evenimente de test, aceleași pentru toate metodele)**

| Metodă | Acuratețe | Precizie medie | Sensibilitate medie |
| --- | --- | --- | --- |
| Baseline (categoria majoritară) | 0.31 | 0.04 | 0.13 |
| Reguli RI | 0.97 | 0.98 | 0.98 |
| Naive Bayes | 0.52 | 0.66 | 0.69 |
| k-NN (ales la validare) | 0.55 | 0.64 | 0.71 |
| Decision Tree | 0.49 | 0.67 | 0.58 |

**Clusterizarea încărcării (6708 săptămâni student, 156 studenți × 43 săptămâni)**

- Metoda Elbow sugerează k=4, metoda Silhouette k=6 (scor 0.86). Modelul final folosește k=6.
- K-means++ față de inițializarea aleatoare (30 de rulări): inerție medie 12936 vs 23057, Silhouette 0.85 vs 0.71, 3.2 vs 4.8 iterații.
- 64% din săptămâni nu au nicio sarcină. Clusterele separă săptămânile după **tipul** sarcinii (examene, teste, proiecte), nu pe trei niveluri de încărcare.

**Limite asumate**

- Regulile RI au fost scrise cu același vocabular folosit la generarea textelor, deci scorul lor e optimist.
- Modelele SV sunt testate pe formulări pe care nu le-au văzut niciodată, de aici scorurile mai mici.
- Categoriile administrativ, sesiune și vacanță au sub 30 de exemple.
- Toate concluziile sunt despre date simulate, nu despre studenți reali.

---

## 10. Echipa

| Membru | Responsabilitate |
| --- | --- |
| Persoana 1 | Structura academică, calendarul oficial ASE, KG, RI |
| Persoana 2 | Generatorul de evenimente academice, curățarea datelor, seturile ML, analiza exploratorie, SV, KM |
| Persoana 3 | Evenimente personale și extracurriculare, asistentul ORA (GE), notificări |

Proiect de seminar · Fundamentele Inteligenței Artificiale · ASE București, CSIE · 2026-2027
