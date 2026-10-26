# Erinnerungen

Meine Projekterinnerungen. Laufend gepflegt — neuestes oben.
Hier landet: Kontext, offene Parameter, getroffene Entscheidungen,
Bezugspunkte, nächste Schritte. (Dauerkriterien & Fakten gehören hier,
nicht in eine Task-Liste.)

---

## 2026-10-26 · Stack-Berechnung: Membranfestigkeit, Luftgemisch, Gasverteilung (FluidX3D), Surrogat Flugbetrieb

**UEBERGABE (Stand 26.10. 13:50):** Alles gerechnet, Bericht 09a/09b/09c geschrieben (75 S.).
- **Neu 13:50 – Firmenvortrag statt LinkedIn:** „Anwendung von KI an einem Beispiel“, 45 min + Fragerunde, Zielgruppe
  Techniker/Ingenieure Mechanik. Alle Themen gleich wichtig, nur mechanikgerecht formuliert (Surrogat = Kennfeld,
  behinderte Quelldehnung, Shakedown/Einspielen); Recherche, Optimierungsschleife und Prompt-Beispiele ausdrücklich gewünscht.
  Slides-Artifact https://claude.ai/artifact/MsLuhUusjW4Dqtn1WFwVpT (31 Folien, Sprechernotizen; privat → Share-Menü). Quellen `bericht/vortrag/project/`.
  Überarbeitet nach User: keine Zeitangaben; KI rechnet nicht selbst, sie schreibt Code, der rechnet; PI erklären
  (frei verfügbarer Terminal-Agent wie Claude Code, Qwen 3.5 27B lokal über Ollama); Ablauf als Kette Recherche →
  Dokumente → offene Fragen → Blender-Modell zum Verstehen → 1. Berechnung (Verständnis) → Modell anpassen →
  2. Berechnung mit Optimierung → Bericht; KI = Schnittstelle Mensch ↔ Werkzeuge, beide nutzen sich gegenseitig;
  Erfahrungen merkt sich die KI, indem sie sie in Dateien auf den Rechner schreibt.
  Offen: [Datum] Titelfolie, Symbole Folie 26–28 prüfen, Einstiegsfolie an Firma anpassen.
- **Neu 12:40:** Surrogat je Variante + Verbrauchsmission alt/neu (B-BZ-015, `surrogat.py verbrauch`); Montage/Transport/
  Einbau im Stack-FEM (B-BZ-014: harter Stoß ~200 g aus 30 cm, Lagefehler 0,5 mm → Stangen lose; Polster ≥ 30 mm, Fest/Los).
- **v2 optimierte Zelle:** `cad/bz_stack.py --variante=v2` → `cad/v2/` (Z-Anordnung, Zone 25 mm, Subgasket, Befeuchter,
  Kühler 560×440). Vergleich `sim/vergleich/vergleich_alt_neu.py` → B-BZ-013, Bericht 09b.
- **Stackmechanik:** `sim/stack_mechanik/stack_fem.py` (Fluglasten B-BZ-011, Vorspannung Temperatur/Feuchte B-BZ-012).
  Kernaussagen: Fluglasten für Membran egal; Resonanz 67/78 Hz nahe Propeller; Vorspannung +19 %/−3 %; fest-feste
  Lagerung = Schwachstelle Gehäuse (18 kN) → Fest-/Loslager + Tellerfedern.
- **Lessons Learned:** `LESSONS_LEARNED.md` + Bericht 09c.
- Offen: Tellerfedern im FEM, Schwingung/Lagerung, Subgasket-Kantenmodell, Befeuchter/Kühler-Masse, LinkedIn 5 (alt/neu).
- Lehre: Membran-Bilder immer mit Schnittlage/Einspannung zeigen; vor jedem FEM-Ergebnis Handrechnung.

**User-Auftrag (wörtlich sinngemäß):** Wasserstoffzelle berechnen und analysieren — Festigkeit (Membran), Temperatur
des Luftgemisches, Verteilung des Gasgemisches; FluidX3D fürs Gas; Lauf dokumentieren; PI als Assistent; Erinnerungen
und Skills für PI/Hermes. Nachgeschoben: Surrogat mit Leistung, H₂-Verbrauch, Flughöhe, Temperatur, Abwärme und
Membranfestigkeit (Flugzeug!); Bilder/Videos zwischendurch; Bericht in `bericht/`; LinkedIn-Artikel.
Danach: Variante v2 mit den Erkenntnissen, alt gegen neu im Bericht mit Bildern; Luftlöcher/harte Landungen im FEM;
Vorspannung der Verschraubung unter Temperatur (Gehäuse, verspannte Komponenten); Lessons Learned;
Surrogat alt gegen neu für den Verbrauch; Kräfte bei Montage, Transport und Einbau.

**Gebaut (Details `sim/LAUFPROTOKOLL.md`, Skill `cae/brennstoffzelle-sim`, FluidX3D-Regeln Skill `cae/fluidx3d-lbm`):**
- `sim/betriebspunkt/` 0D (Polarisation kalibriert 0,72 V @ 1 A/cm², ISA-Höhe, π_max 4, Luftkette, Feuchte).
- `sim/membran/` 2D-FEM orthotrop (eigener Löser) + Elmer-Gegenrechnung (+6 %). NR-211 fließt (Ausnutzung 3,5), verstärkt Shakedown.
- `sim/gas/` FluidX3D: Platte (A = CAD U-Anordnung max/min 2,15; B = Z 1,17; C = Z + 25-mm-Zone 1,07),
  Einzelkanal Re 291 (fRe +2,4 %, Nu 4,2, Luft nach 21 mm auf 95 % Stacktemperatur).
- `sim/surrogat/` GP über (P_el, Höhe, ΔT_ISA, T_Stack, r.F.) → H₂, Abwärme, Kühlluft, Membran.

**Sicherung:** Git-Repo, privat auf GitHub https://github.com/ThomasSchmiegelt/wasserstoff (Branch main).
Nicht enthalten (`.gitignore`): `.venv/`, rohe FluidX3D-Felder `*.bin` (1,2 GB, reproduzierbar), FluidX3D-`bin/`,
LaTeX-Zwischendateien in `bericht/build/` und `entwurf/`. Lauf-Logs in `sim/` sind Belege und bleiben drin.

**Entscheidungen:** Plattenläufe nur als Re-Leiter (reale Re auf 0,1-mm-Gitter instabil); Einzelkanal fein bei realer Re.
Membranwerte = Richtwerte (Literatur), im Bericht so kennzeichnen. Eigene FluidX3D-Kopien unter `sim/gas/`.

**Nächste Schritte:** Re-Trend auswerten → Befund B-BZ-004 ergänzen; Surrogat trainieren + Mission; Bericht Kap. 09a;
LinkedIn-Texte in `bericht/linkedin/`; Video Strömungsentwicklung; Werkstoffwerte Membran gegen Datenblatt.

---

## 2026-10-22 · §2.20 Fertigungstechnologien + Sauberkeitsanforderungen

User-Request „wieder zum Thema Brennstoffzelle: Fertigungstechnologien und
Sauberkeitsanforderungen" → neuer Unterabschnitt **2.20** in
`bericht/kapitel/teile/02_19_fertigung_sauberkeit.tex` (eingebunden nach 2.18
H2FLY in `02_bz_im_flugbetrieb.tex`). Inhalt: 6-Stufen-Fertigungskette
(Coating → GDL → Hot-Press → Indexierung → Stack → EOL-Test), In-line-QC
(Thermal-Scan, Ultrasonic-Bonding, Lecktest), Sauberkeitstabelle
(Na⁺/Cl⁻/Si/CO/O₂/Partikel/Feuchte mit Grenzwerten + Gründen),
Silikon-Giftung, Montage-/Handhabungs-Checkliste, Flug-spezifisch
(Gewicht, Vibration, Zero-G/Manöver), Status-Box. Quellen:
US7147959 B2, DOE FCTT-2020, US-DOE MYRD-2024, ISO 14687, ISO 14644-1,
Tan et al. 2020. BEFUNDE.md: neuer Eintrag **B-BZ-003** (Status: beurteilt).
Build: Kap. 2 → 22 S., 0 Fehler; Rendering via vision geprüft (Tabelle nach
Fix OK). arXiv war zu dem Zeitpunkt rate-limited (429) — Fundstellen sind
Web-Quellen aus DOE/Literatur, nicht arXiv.

---

## 2026-10-21 · 3D-Modell PEM-Stack in `cad/` (Blender)

Parametrisches Blender-Skript `cad/bz_stack.py` (Blender 4.0, ohne GUI:
`blender -b -P bz_stack.py -- --render`). Auslegung nach Kap. 8 (50 kW, 180 V):
250 Zellen, 280 cm² aktiv, Pitch 1,3 mm, Stack ≈ 385 mm. Enthält Endplatten
(Al-Druckguss, verrippt, Wunsch des Users; Stutzen schwarz + rund mit runden
Domen, realistische Materialien + Studio-HDRI, 22.10.; H₂-Anschlüsse metallisch
in Swagelok-Bauart, Originalteil-Import über `cad/swagelok/`; Peripherie/BOP:
Luftfilter, E-Verdichter, LLK, Wasserabscheider + Abluft, H₂-Modul, Rezirkulation,
Purge; Kühlkreis (Kühler+Lüfter, Pumpe, Ausgleichsbehälter, Ionentauscher) und
Stromseite (Kabelschuhe, HV-Kabel, DC/DC, CVM) — im Bericht neuer Unterabschnitt
`sub:bop` in `kapitel/teile/02_12b_systemperipherie.tex`),
PEEK, Cu-Stromabnehmer, 8 Zugstangen, 6 Medienstutzen (Gegenstrom) und eine
Explosionsansicht einer Einzelzelle. Exporte: `.blend`, `.glb`, `.stl` (mm),
Renderings `render_*.png` (CPU-Cycles, Grafikkarte bleibt frei). Werte sind
Plausibilitätswerte, nicht gegen ein Datenblatt geprüft. Details: `cad/README.md`.

---

## 2026-10-21 · Bericht umgezogen nach `bericht/` (kapitelweise Dateien)

**Kontext:** Das monolithische `paper_bz_flugbetrieb.tex` (100 KB) ist zu groß
für das Kontextfenster. Neue Vorlage: **jedes Kapitel ist eine eigene Datei**
in `bericht/kapitel/NN_name.tex`. Sie wird einzeln gebaut und dann gemergt.
**Anleitung: `bericht/ANLEITUNG.md`** (Regeln + Befehle; vor der ersten
Arbeit lesen). Kurz: `./build.sh liste` · `./build.sh neu NN name "Titel"` ·
`./build.sh NN` (nur ein Kapitel, kurze Fehlerausgabe) · `./build.sh alle`
→ `bericht/bericht.pdf`. Nur die Kapiteldatei öffnen, an der gearbeitet wird.
**Inhalt übernommen:** alle 13 Kapitel aus `entwurf/paper_bz_flugbetrieb.tex`
V0.4 (inkl. `newsec/h2fly218.tex`) → `bericht/kapitel/01_…`–`13_…`. Kap. 2 ist
in 18 Teil-Dateien zerlegt (`kapitel/teile/02_NN_*.tex`). 27 Quellen
→ `quellen.bib` (@misc, shorthand = altes Label). Ergebnis `bericht/bericht.pdf`
40 S., 0 Fehler, Wortvergleich alt/neu: kein Text verloren.
**Ab jetzt nur noch in `bericht/` arbeiten.** `entwurf/paper_bz_flugbetrieb.tex`
und `split_paper.py` sind Archiv. `briefing_automotive_synergie.tex` bleibt
ein eigenes Dokument in `entwurf/`.

---

## 2026-10-21 · 2.1 + 2.17 eingebaut · Split-PDF-Strategie live

**Kontext:** Kontextfenster zu klein für monolithische PDF-Kompilationen →
Strategie: pro Kapitel PDF, TOC-PDF, Merge per `pdfunite`.
Voraussetzung: `\clearpage` vor jedem `\section` (13× eingefügt) — jeder
Start ist eine eigene Seite, Split via `pdfseparate`/`pdfunite` sauber.

**Befund:** 14 Kapitel, 35 Seiten, 0 Fehler.
Paper-PDF (Gesamt): `entwurf/paper_bz_flugbetrieb.pdf` (550 kB).
Split: `entwurf/pdfs/` — 15 Dateien, siehe `pdfs/PLAN.txt` + `pdfs/README.txt`.
Merge-Test: `entwurf/paper_zusammen_gefuegt.pdf` (35 S.).
Backup vor Einbau: `entwurf/paper_bz_flugbetrieb.tex.v04-backup`.

**Labels (neue Sektionen):** `sub:funk` (2.1, Funktionsprinzip),
`sub:indust` (2.17, Industrie-Programme). `sub:dichtung` (2.13) ergänzt.
Alt-Renumbering: alte 2.1–2.15 → neue 2.2–2.16. Keine harten Nummern
im Text — nur `\ref{}`.

**Nächste Schritte:**
1. **H₂fly: EINGEBAUT als Sektion 2.18** (21.10.2026, auf User-Anfrage).
   `newsec/h2fly218.tex` (label `sub:h2fly`), 5 Items (Meilensteine,
   Aufbau, BZ-Generationen H2F-175/BALIS 2.0, Sicherheitskonzept,
   Publikationen) + Abschluss-\beob/-\status. Quellen Kap.14 ergänzt (H2FLY-Webs,
   Go4H2-TIB, Kallo 5 Publik. m. DOIs, Joby-10-K, electrive).
   **Paper jetzt 39 Seiten** (Kap.2 = S.4–17, 14 S.). 0 Fehler,
   0 undefined refs. 2.18 im PDF verifiziert (pdftotext).
   **SPLIT-WERKZEUG:** `entwurf/split_paper.py` (idempotent,
   TOC-geleitet: liest .toc, 16 PDFs in pdfs/ + PLAN.txt +
   paper_zusammen_gefuegt.pdf, alles geprüft). Neue Sektion?
   → 2× pdflatex → `python3 split_paper.py`.
2. DOCX: TOC-Feld noch leer (`wasserstoff_forschungsbericht.docx`, ~59 kB).
   Pandoc-Route (soffice tot). `--toc` + `--toc-depth=2`.
3. EPO OPS: Code fertig, keine Registrierung (User-Beschluss).
4. GP-Budget: aufbrauchen abbrechen, keine neuen Queries ohne Bedarf.

## 2026-10-08 · Membran-Wartung + Twin-Screw-Kompressor + Prototyp-Testkapitel

**Was gebaut:**
- **Wartung Stack/Membran** als neuer Block in Kap. 2 (§2-y):
  In-Situ-Monitoring (EIS 10 kHz–1 MHz, DC-R₀ <10 % Drift,
  H₂-Crossover <0,5 µmol/h·cm²), Tauschzyklen (Nafion PKW
  5.000–8.000 h → Flug 2.000–4.000 h), Vibration 0,1–200 Hz /
  5–20 g RMS (MIL-STD-810H, ESDU-90021G), Thermo 0–80 °C,
  10⁴–10⁵ Zyklen, GDL-Adhäsion >5 g, Normen (CS-25.1359,
  SAE AS8050, ISO 16030). Seiten 4–5 im PDF. (Befund B-MW-001.)
- **Schraubenverdichter (Twin-Screw) vs. Zentrifugal vs.
  Turbolader** als Vergleichstabelle in §8 (Szenario-Liste):
  Twin-Screw = positiv-verdichtend (kein Stall/Bypass-Ventil),
  >60 % Teillast-Effizienz, ölfree, aber schwerer + Lärm
  105 dBA; NEXO/Mirai = Rotary Vane (aktuell SOTA);
  Opcon 1050 (Twin-Screw, ~10 kW PEM) als Referenz.
  TRL 6–8. (Befund B-TP-000.)
- **NEUES KAPITEL 9 „Erster Prototyp: Testverfahren,
  Montagevorrichtungen und Aufbau"** (User-Request 08.10.2026,
  5 Subsections + Iron-Bird):
  * **9.1 E-Maschine:** Back-to-Back-Dynamometer (Effizienz-Map
    0–150 % Last, 1000–15000 rpm), Thermal-Run 30 min,
    Unwucht G2.5 (ISO 21940-1), Isolation 1500 V/60 s (IEC
    60034-11), Schockspannung 2500 V (IEC 60034-18-21),
    Überlast 150 %, L10 (2–3 Mon. Dauerlauf). Montagevorricht:
    2-Punkt-Feststellrahmen, Kühl-/Öl-Kreislauf, 800 V DC-Bus.
  * **9.2 BZ/BOP:** 3 Stufen — Single-Cell (Polarisation,
    EIS, Crossover), Short-Stack (5–15 Zellen, 500 h
    Degradation, 0→100 % Last in 50 ms), Full-Stack (5000 h,
    Kaltstart −30 °C, H₂-Verbrauch kg/kWh). Montagevorricht:
    Kühlwasser-Jacket, Kompressor (Twin-Screw/§8) mit
    Purgierung, H₂-Versorgung Coriolis ±2 % @ 1 g/s,
    SIL-2 H₂-Sensoren (UL-2594/DIN 28467), DAQ 32 Ch.
  * **9.3 H₂-Tank/TPRD:** SAE J2395 / ISO 11439-3 —
    Burst ≥2×NWP (Type-IV, 1400 bar), 20.000 Zyklen,
    Feuer-Test (lokalisiert→total), Prall (22,2 kg @ 100 m/s).
    Montagevorricht: Expl.-geschützter Raum, 700 bar/100 L/min
    Pumpe, Infrarot-Kamera (λ=2,5 µm H₂-Flammen).
  * **9.4 Elektronik:** 800 V DC-Bus (±3 % @ Lastwechsel,
    Kurzschluss ≤5 ms), EMV (CISPR 30 / EASA Annex Q),
    Isolation 1500 V (IEC 60664), Klima −45…+85 °C
    (IEC 60068), Vibration 0,045 g rms (MIL-STD-810H),
    HIL-Test (dSPACE SCALEXIO, ASIL-D, P_failure<10⁻⁹/h).
  * **9.5 Halterungen:** Static Ultimate 1,5× (CS-25.337),
    Fatigue (DIN-FC-7118, 100 Zyklen), Loose-Bolt
    (FAA-HS-8385475-2, 5× Design-Vibration), 0–200 Hz Sweep
    (Shaker 10 kN, 20 kHz DAQ, 140 µm/g Spannungsmessung).
  * **9.6 Iron-Bird** (End-Integration): Lastprofil 20-Pax/
    1000 km/250 kt, Zulassungskriterien (H₂-Verbrauch
    ≤1,2 kg/kWh, T_BZ 40–70 °C, H₂-Leck ≤1 ppm/s,
    Vibration ≤2 mm RMS, thermisch ≤75 °C).
  * **Referenz-Architektur:** DLR BALIS (modulare Testfelder
    BZ/E-Motor/Batterie/LH₂, Schaltmatrix, 1,5 MW) als
    Vorbild — DGLR 2025/630212, EUCASS 2025/399.
  (Befund B-TP-001.)
- **Version 0.4** im PDF (0 Fehler, 19 Seiten).

**Offen:**
- **Sizing-Runde** (Endurance/kW/Höhenprofil) bestimmt die
  exakten Test-Lastprofile für Kap. 9 — noch offen.
- **Externe Prüfstellen** (TÜV/MTU für Zerstörungsversuche,
  dSPACE/FES für EMV+HIL) noch nicht ausgewählt.
- **Batteriesimulation** für Iron-Bird-Test: AVL 1250 A/825 kW
  (BALIS-Konzept) oder äquivalent — Sizing-Runde.

## 2026-10-08 · 20-Pax-Systeme + Flug-vs-PKW-Kapitel + Dichte-Fix

**Was gebaut:**
- **NEUES KAPITEL 2.7 „Betriebsprinzip: Flugzeug vs. PKW"** in
  `entwurf/paper_bz_flugbetrieb.tex` (User-Request 08.10.2026):
  * Luftkreis & Abgas (H₂ + O₂ → H₂O-Dampf) — identisch, aber:
    Flug = trockene Ram-Luft → Membran-Ausfall möglich → aktive
    Befeuchtung/Zirkulation nötig (PKW: feuchte Ansaugluft reicht).
  * **Harte Landung** (2–4 g) & **Luftloch** (5–10 g Impuls):
    Membran-Biegespannung ≈ 0,5–2 MPa (unter 10 MPa Bruch), GDL
    Delamination bei ≥ 5 g — Sonder-Tests: Impuls-Ruck (≤ 10 g,
    ≤ 10 ms, 100–1000 Zyklen), ESDU-90021G / MIL-STD-810H
    Vibration, dann Membran-Integritätsprüfung.
  * **Seitenlage** (Bank-to-Bank, 90°–180°, 5–10 s): GDL
    Durchhang & Kondensat-Pooling → BOP-Design mit
    Drain-Ventilen + GDL-Stabilisierung nötig.
  * **Batteriespeicher:** Ja, **notwendig** — Spitzenlast /
    Landeantrieb / Regenerations-Aufnahme, ~10–20 kWh, 400–800 V
    (Bus, parallel zu BZ, LFP-NIOH-CATL-742 oder äquivalent),
    2–3 s Dauer bei ~2× Dauerlast.
- **20-PASSAGIERE-System-Integration** (Kap. 8, 6 Subsections):
  8.1 Kompressor Ram-Air + Boden · 8.2 PTC/Durchlauferhitzer —
  Kaltstart −30 → 0 °C, NEXO/Mirai · 8.3 Luftleiter/Filter
  (CS-23, Bird-Ingestion) · 8.4 Lufttrockner (Desiccant, Taupunkt
  ≤ −40 °C) · 8.5 Stecker (C14130, A61261, 800 V, H₂-zertifiziert)
  · 8.6 Betankung 700 bar + Flugplatz (ISO 16030, EASA).
- **KLITISCHER FIX:** H₂-Dichte-Faktor-10-Fehler —
  `rechen/speicher_vergleich.py` + Paper §2.6 + Tab. 1 + §8.6
  korrigiert. Korrekt: **24,2 / 41,2 / 54,9 kg/m³** bei
  350/700/1000 bar (15 °C, Virial). Befund **B-SZ-004** in
  `BEFUNDE.md` dokumentiert.
- Build: clean Compile, 0 Fehler, vision-verifiziert.

**Was ist noch offen:**
- **Sizing-Runde** (Endurance/kW, Flugzeug-Leermasse, BZ-kW) —
  wartet auf User-Bestätigung.
- **Patent-Recherche** (SFEER / Nefelus / ZeroAvia / EASA-H2-Spezies)
  — noch nicht abgeschlossen (S2-API-Key + EPO-OPS-Token fehlen).
- **Vibration-Spektrum** für 20-pax-Flugzeug (MIL-STD-810H-
  Spektrum) — noch als Annahme, Hersteller-Data fehlt.
- **Seitenlage-Testprotokoll** — noch konzeptionell, keine
  Referenz-Paper gefunden (evtl. SAE / EASA Special Conditions).

---

## 2026-10-08 · BZ-Flugbetrieb-Analyse + Forschungs-PDF (LaTeX)

**Was gebaut:**
- `forschung/ANALYSE-BZ-FLUG.md` — BZ im Flugbetrieb (O2-Höhenkorrektur,
  Kaltstart, Humidifizierung, Vibration, Baseload-Spitzenlast-Regime)
  + Automotive-Synergien (Stack, Kühlung, Speicher, Stromrichter).
  Befund-Logik (Beobachtung/Messung/Fundstelle/Status) durchgängig.
- `rechen/speicher_vergleich.py` — Barlow-Analyse Kugel vs. Zylinder:
  Kugel-Wand ≈ 40–42 % leichter (unabhängig von p, m_H2, LD);
  Kugelpackung verliert ≈ +35 % Hüllvolumen (Packwirkung 0,74).
- `entwurf/paper_bz_flugbetrieb.tex` → `paper_bz_flugbetrieb.pdf`
  (10 Seiten, pdflatex/latexmk, clean Compile, vision-verifiziert).
  **Ersteller: Thomas Schmiegelt** (Titelblatt + pdfauthor).
  LaTeX-Stack verfügbar: pdflatex, latexmk, booktabs, hyperref … (keine ieeetran).
  Kapitel: 1 Einleitung · 2 BZ im Flugbetrieb · 3 Automotive-Synergien ·
  4 Speicher-Geometrie · **5 Automotive-Gleichteile (erweitert: 9
  Bereiche — Leistungselektronik, Dämpfer, Prozesswissen, Material,
  Berechnung Thermo/Elmag/Festigkeit, Befestigung, Lieferanten,
  Sicherheit)** · **6 Produktwasser & Magnetkühlung (9 g H2O/kg H2,
  ≈25 kg/h bei 50 kW, 40–70 °C; Magnetkühlung 29 W/K, 200 W → 7 K ΔT)** ·
  **7 Lieferanten H2 (Swagelok, Parker, Hydradyne, Festo, Honeywell,
  Sankyo, Morsco, Norgren)** · 8 Sizing-Rahmen (offen) ·
  9 Offene Fragen · 10 Conclusion.
- PAPIERE.md: +13 verifizierte Treffer (IDs per arXiv-API gegengeprüft,
  3 Jahreszahlen korrigiert — arXiv-Präfix ≠ Publikationsjahr).

**Entscheidung (Speicher):** Prototyp 1 = 700 bar Type-IV Zylinder
(sicherer EASA-Pfad). Kugel-Module (water stuff & sun, SFEER, TRL 6,
kommerziell 2027) = Option für System 2/3.

**Neu in PAPIERE.md (verifiziert 2026-10-08):**
2606.14478 (2026), 2509.23682 (2025), 2412.15137 (2024), 2405.06552 (2024),
2310.01265 (2023), 2309.14629 (2023), 2504.04201 (2025), 2603.22081 (2026),
2502.08688 (FAST, 2025), PubMed 41228075, waterstuffandsun SFEER-Brief, SAE J2395.

---

## 2026-10-08 · Research- & Patent-Stack eingerichtet

**Was gebaut:**
- venv `.venv/` mit `requests`, `semanticscholar`, `paperscraper`
- Abfrage-Kit: `forschung/research_stack.py` (arXiv, PubMed, S2, GP, EPO-OPS)
- Kuratierung: `forschung/PAPIERE.md` (erste Treffer schon eingetragen)
- Patente: `forschung/patente/PATENTE.md` (Skelett + Suchbegriffe)

**Zustand der Quellen (beobacht, nicht vermuten):**
- ✅ **arXiv** — keyless, liefert
- ✅ **PubMed** — keyless, liefert (esearch + esummary/JSON — stabiler als EFetch-Text, s. B-RS-002)
- ⚠️ **Semantic Scholar** — hart 429 ohne Key (5 Retries). **Aktion: API-Key anfragen**
  (kostenlos, https://www.semanticscholar.org/product/api#api-key-form) → `export S2_API_KEY=…`
- ❌ **Google Patents** — diesem Rechner bot-geblocked (503/400 via JSON & HTML)
  → nur per Browser oder Proxy; **Empfehlung: EPO-OPS oder SerpApi**
- ⏸ **EPO-OPS** — saubere offizielle Schnittstelle (4M/Monat gratis),
  braucht Token: ops.epo.org registrieren → `export OPS_TOKEN='<user> <key>'` → läuft
- ⏸ **SerpApi** — optional, Freemium-Credits; `export SERPAPI_KEY=…`;
  engine=google_patents für patent + Zitate + Inhaber.
- ⏸ **Crawl4AI / Playwright** — noch nicht installiert; nur bei JS-lastigen
  Seiten (Universitäts-Bibliotheken/Kataloge) sinnvoll.

**Nächste Schritte:**
1. **S2-API-Key** anfragen (kostet 2 Minuten, hebelt 429 auf)
2. **OPS-Token** registrieren (Patentdatenquelle)
3. **SerpApi** optional, wenn OPS nicht reicht
4. Nach jeder erfolgreichen Abfrage: Einschlag → `PAPIERE.md` / `patente/PATENTE.md`;
   relevante Zahlen → `ENTWURF.md`; offene Punkte → `BEFUNDE.md`.

---

## 2026-10-08 · Projekt aufgesetzt

**Was aufgetragen:** Neues Projekt in `/home/cae/hermes/wasserstoff`.
Thema: **Wasserstoff**. **Schwerpunkt Brennstoffzellen** und **Axialflussmaschine**.
Einsatz in einem **Flugzeug**.

**Kontext (wichtig für später):**
- Beim User existiert bereits ein reifes Werkzeug in
  `~/ai-workspace/cae_orchestrator` für Axialfluss- & Radialflussmaschinen
  (`ema_axial.py` Bemessung, `ema_axial_fdm.py` FDM-Feld, Welle-Logik, thermische
  Kette, Blender-CAD, Elmer/CalculiX-Runner, Ollama-Reports).
  → Dieses Projekt ist die **System/Sizing-Ebene darüber**: BZ + AFM + Flugzeug
  zusammen. Dorthin referenzieren, nicht neu bauen. Details in `welle-auslegung`-Skill.
- Der User denkt in **Befunde** (Beobachtung · Messung · Fundstelle · Status) —
  siehe `BEFUNDE.md` und die cae_orchestrator-Konvention. Dem folgen.
- Sprachpräferenz: **Deutsch** für Dokumente und Kommentare.

**Noch offen (Blocker für die Sizing-Runde):**
- [ ] **Flugzeugklasse** — Drohne/UAV / eVTOL / Leichtflugzeug / schwer?
- [ ] **Antriebsleistung** — kW-bereich? 1 Antrieb oder mehrere?
- [ ] **Flugprofil** — Endurance/Reichweite-Klasse? (z. B. 30 min vs. 4 h vs. 10+ h)
  bestimmt H2-Masse-Bilanz und BZ-Größe fundamental.
- [ ] **Abgabeart der AFM** — direkt auf Propeller oder Getriebe? Drehzahl-Band?
- [ ] **Ziel-Masse/Volumen-Budget** (z. B. für UAV: < X kg)

**Nächste Schritte (wenn Auslegepunkt fest):**
1. BZ-Verlustleistung + Wirkungsgrad-Kurve ansetzen (PEM, H2-Bedarf pro kW·h).
2. AFM-Sizing aus dem cae_orchestrator-Werkzeug (axial, Ro/λ, Polzahl, Magnet).
3. Systembilanz: H2-Masse vs. Endurance, Masse-Volumen, thermisches.
4. Ergebnis + offene Annahmen → `BEFUNDE.md`.

**Referenzen (nachzurecherchieren, noch NICHT verifiziert):**
- PEM-BZ-Kennzahlen (Basis: 30–60 % Wirkungsgrad, ca. 1,4–2 kg H2/kWh — zu bestätigen)
- Axialfluss-Bauformen in der Luftfahrt (z. B. YASA/TORUS, AFIR — im cae_orchestrator erwähnt)
- H2-Speicher: Druckgas (350/700 bar) vs. verdampft — je nach Flugzeugklasse
2026-10-09: Neues Kapitel Wasserstoff-Sicherheit (sec:sicher, 6 Subsections) vor Offene Fragen. PDF 24 S. + DOCX (wasserstoff_forschungsbericht.docx) beide exit 0. Compile-Bugs (Cover \\, 30 Tabellen-Terminatoren, 2 hängende \$) behoben - Befunde B-CO-001/002.
2026-10-09: Kap.2 um 2.11-2.13 ergaenzt (BZ-Aufbau/Material, Dichtung, Normen/Patente) -> PDF 26S + DOCX. Naechste Schritte: FKM/FVMQ 700bar/90degC-Langlebigkeitslauf, exakte Sealing-Patent-Claims, BZ-Funktion (Start/Stop/Purge-Sequenz) als eigener Abschnitt?
2026-10-15: 2.15 BZ-Raumfahrt ergaenzt (Einsaetze/Gemini-Apollo-ISS, Material, Sicherheit inkl. Apollo-1, Normen ECSS/NASA-STD/MIL, Membran bei Start). PDF 26S + DOCX 59kB. Belegs: B-RA-003.
2026-10-21: NEUES SEPARATES PDF `briefing_automotive_synergie.pdf` (entwurf/, 5 S., 0 Fehler, 313 kB) — Besprechungs-Dokument „BZ × Automotive". Basis: Kap. 3/5/7 aus dem Paper + BEFUNDE (NEXO/Mirai SOTA). Inhalt: BZ-Position, 5 Synergie-Achsen (Stack/Kühl/Speicher/Stromrichter/Leistungselektronik), Lieferanten-Netzwerk (Swagelok, Bosch/Nedstack, Air Liquide/Linde/7Elements), Zweiklang „was Automotive gibt / was wir geben" (konstante Last, 350-bar, Kugel-Tank, Kaltstart, LH2-Wissenserbe), Offene-Punkte-Tabelle, 90-min-Agenda. NICHT in paper_bz_flugbetrieb.tex eingefügt (User-Entscheidung: separates PDF). Ersteller Thomas Schmiegelt, V0.5.
2026-10-21: NEUES SEPARATES PDF `lessons_learned_wasserstoff.pdf` (entwurf/, 7 S., ~0,4 MB, 0 Fehler) — Lessons Learned aus einem Wasserstoffprojekt (Verbrennungsfokus), Befund-Logik (Beobachtung/Konsequenz/Fundstelle/Status), 7 Punkte: (1) H2 steigt & sammelt sich oben (Sensor oben, Ex-Zone), (2) NOx ist das zentrale Emissionsthema der H2-Verbrennung (thermisches NOx, Lambda-Fenster), (3) H2-Einblasung verdrängt die notwendige Luft (H2-Anteilsgrenze, verbleibende Luft) + **Einblasposition: H2-Einblasung soll VENTILNAH geschehen** (Injektor kurz vor Einlassventil/im Einlasskanal, nicht mittig im Ansaugtrakt), (4) Abdichtung nicht unterschätzen (H2-Diffusion, FFKM/PTFE, ISO 16032/17087), (5) Druckregelung der H2-Einblasung (Hochdruck+Feinregler, PSV, Transmitter), (6) Öl — kein Nebenschauplatz (H2-Diffusion in Öl, Wasseranteil/Emulgierung, thermische Ölalterung; Ester/PAO-Öl, kürzeres Ölintervall, Ölanalyse, Ölkreis-Dichtheit, Ölgeruch im BHKW-Betrieb), (7) BHKW als Notstrom in der Wohnsiedlung — immense Geruchsbelästigung. Alle Punkte = persönliche Erfahrung des Users; Referenzwerte (Dichte, Zündenergie, Flammengeschwindigkeit, Moleküldurchmesser) nur aus Literatur. **RENDERING-OVERHAUL 2026-10-21** (User: „rendering ist noch nicht schön"): tcolorbox-Blöcke in 4 Farben (Beobachtung=blau, Konsequenz=orange, Fundstelle=grau, Status=grün) mit Box-Titel, titlesec-Farb-Sektionen (Navy/Blau) + Titellinie, Titelseite (doppelte Linie + Metadaten-Tab), fancyhdr-Kopfzeile (Titel links, Ersteller+Version rechts), enumitem-Liste, arrayrulecolor, Checkliste jetzt 8 Punkte (Punkt 4 = Einblasposition ventilnah). NACHTRAG: `cad/bz_stack.py` (3D PEM-Stack) + Briefing-Automotive + Lessons-Learned sind die drei separaten PDFs des Projekts.
