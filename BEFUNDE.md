# Befunde

Was am System/Modell/Facts falsch ist — beobachtet, gemessen, mit Fundstelle.

Konvention (aus `~/ai-workspace/cae_orchestrator/beobachtung/...`):
**Beobachtung · Messung · Fundstelle · Status.**
Neuester Eintrag oben. Ein behobener Punkt bleibt stehen und bekommt seinen
Stand dazu; gelöschte Befunde sind Befunde, die niemand mehr nachprüfen kann.

---

## B-BZ-015 · Surrogat alt gegen neu: Verbrauch über die Mission · 26.10.2026
- **Beobachtung (User-Wunsch):** Verbrauch alt gegen neu mit Surrogat bestimmen.
- **Messung:** Zwei GP-Surrogate (`--variante alt/neu`, je 300 LHS-Proben, R² > 0,99 außer Restzug 0,67). Neu im Vollmodell: `m_H2_gesamt_kg_h` inkl. Durchtritt (i_x), `lambda_min` je Variante. Mission mit vorgegebener **Antriebsleistung** (Stack versorgt Verdichter + Kühlerlüfter, Staudruck hilft): ISA 3,53 → 3,46 kg (−2,1 %), Heißtag 3,65 → 3,51 kg (−3,8 %; alt fehlen beim Start 4,7 kW an der 55-kW-Grenze, Lüfter 10,5 kW). Kennfeld: bis −8 % hoch/viel Leistung, +0,8 % unter 10 kW (Durchtritt). Stichprobe Vollmodell: 0,01 %.
- **Fundstelle:** `sim/surrogat/surrogat.py verbrauch`, `verbrauch_alt_neu*.json/.png`, `verbrauch_karten.png`, `proben_neu.json`, `modell_neu.pkl`; Bericht 09b.
- **Status:** gerechnet. Offen: Kühlluftwiderstand im Flug, Befeuchtereinfluss (r.F. in beiden 50 %).

## B-BZ-014 · Montage, Transport, Einbau: harter Stoß und starrer Einbau kritisch · 26.10.2026
- **Beobachtung (User-Wunsch):** Kräfte bei Montage, Transport und Einbau berücksichtigen.
- **Messung (`stack_fem.py`, MONTAGE/HANDHABUNG):** Anziehstreuung ±20 % → p 0,67–1,01 MPa (nach Setzen 0,57); Zwischenzustand Reihe halb → 0,43 MPa unten. Überpressen 125 %: unkritisch. Kran 2 g (Ösen / hochkant): Rutsch 30 / kein Schub. Lkw 3 g + 0,8 g: 16,5; Bahn 4 g: 14,2; Luftfracht: 22,7. Zulässig auf Füßen: 13 g längs / 19 g senkrecht (Dichtung nach Setzen), > 30 g bis Rutschen. Fall 30 cm auf harten Boden: Antwort ~200 g (SDOF 67 Hz, Rückprall) → Aufsetzen ≤ 0,26 m/s (~3 mm Fall); Polster ≥ 30 mm Federweg. Einbau 0,5 mm Lagefehler, beide Füße fest: 51 kN Zwang, untere Stangen −53 kN (> 21 kN Vorspannung → lose); Fest/Los: 0.
- **Fundstelle:** `sim/stack_mechanik/ergebnis.json` (`montage`, `handhabung`, `zulaessig_g`, `einbau`, `fallstoss`), `handhabung.png`; Bericht 09a.
- **Status:** Empfehlungen Transportrahmen mit Polster, Fest-/Loslager, Anziehen gestuft über Kreuz. Offen: 3D-Verwindung bei vier Füßen, Transportnorm abgleichen. Luftfracht mit verschlossenen Ports: Δp 0,025–0,08 MPa (Handrechnung).

## B-BZ-013 · Variante v2 (optimierte Zelle) gegen Ausgangslage · 26.10.2026
- **Beobachtung:** Aus B-BZ-004/006/010 und Mission abgeleitete Variante v2: Z-Anordnung + 25-mm-Verteilerzone, ePTFE 15 µm + Subgasket, Plattenbefeuchter, Kühler 560×440 statt 280×220 mm (2 Lüfter), λ 1,8, Fest-/Loslager.
- **Messung:** max/min 2,17 → 1,06; λ_min 1,37 → 1,95 (1,76 bei λ 1,8). FL100 netto 41,8 → 43,0 kW (η 0,477 → 0,489). Membran Ausnutzung 3,49 → 1,38, Draufsicht 3,36 → 1,32, Zyklus plastisch → Shakedown. Kühler Heißtag-Start: 29,7 → 7,4 m/s, Lüfter 12,3 → 0,8 kW. Eintritts-r.F. ohne Befeuchter FL100 1 %. Kosten: Platte +8 %, Stack 33,2 → 35,8 kg, H₂-Durchtritt +67 %, Befeuchter- und Kühlermasse nicht gerechnet. Stackmechanik praktisch gleich.
- **Fundstelle:** `cad/bz_stack.py --variante=v2` → `cad/v2/`; `sim/vergleich/vergleich_alt_neu.py`, `vergleich.json`, `zellplatte_alt_neu.png`; Bericht Kap. 09b.
- **Status:** gerechnet; v2-Annahmen (r_ohm −0,004 Ωcm², Durchtritt ×25/15) sind Richtwerte. Offen: Befeuchter/Kühlerintegration, Gewichtsbilanz.

## B-BZ-012 · Vorspannung der Stackverschraubung unter Temperatur/Feuchte; fest-feste Lagerung = Schwachstelle · 26.10.2026
- **Beobachtung (User-Frage):** Vorspannkraft als mögliche Schwachstelle am Gehäuse unter Wärmedehnung.
- **Messung (2D-FEM, `stack_fem.py`):** F_vor 42,6 kN (8× M10, 0,8 MPa). Betrieb +13 %, Reiseflug (Stangen 0 °C) +19 %, Kaltstart +18 %, kalt/trocken −3 %. ¾ des Anstiegs aus Membranquellung in der Dicke (250 × 2,45 µm), ¼ thermisch. Mindestpressung nach 15 % Setzen 0,64 MPa (> 0,5). Stangen ≤ 117 MPa (Rp0,2 640), Endplattenrippe 34–44 MPa (150). **Beide Füße fest am Rumpf: 18,4 kN in den Rumpf, untere Stangenreihe 4,7 statt 21,3 kN.** Federraten Stack 6,55 / Stangen 253 kN/mm → Tellerfedern 1,5 kN/mm verringern die Schwankung auf ~19 % (Abschätzung, nicht im FEM).
- **Fundstelle:** `sim/stack_mechanik/stack_fem.py`, `ergebnis.json` (`thermisch`), `vorspannung.png`; Bericht 09a Abschnitt Vorspannung.
- **Status:** Empfehlung Fest-/Loslager + Tellerfedern. Offen: Setzverhalten GDL messen, Tellerfedersäule auslegen.

## B-BZ-011 · Fluglasten (Böe, Luftloch, harte Landung) unkritisch, Resonanz 67–78 Hz · 26.10.2026
- **Beobachtung (User-Wunsch):** Luftlöcher und harte Landungen im FEM sehen.
- **Messung:** 2D-Stack-FEM, Fest-/Loslager, Gleitschicht, 7 Lastfälle (CS-23-Richtwerte): Rutschsicherheit min 7,0 (Notlandung vorn 9 g), harte Landung 12,5, Luftloch 39; Pressung 0,71–1,07 MPa; Membranschub ≤ 1,2 % τ_F. Eigenfrequenzen 66,8 Hz (axial), 77,7 Hz (senkrecht); DLF Halbsinus 1,13/1,03/1,01 bei 50/100/200 ms.
- **Fundstelle:** `sim/stack_mechanik/`, `verformung.png`, `kennwerte.png`; Bericht 09a.
- **Status:** Membran/Reibschluss unkritisch. Offen: Schwingungsprüfung (DO-160), elastische Lagerung unter Blattfolgefrequenz.

## B-BZ-010 · Membran-Draufsicht: Dichtungsstreifen darf nicht mitquellen · 26.10.2026
- **Beobachtung (User):** „Müsste die Spannung entlang der gestrichelten Linie nicht am höchsten sein?“ In v1 von `membran_ansicht.py` quoll der 10-mm-Streifen unter der Dichtung wie die aktive Fläche daneben. Damit gab es an der Kante keinen Übergang, und die Spannung folgte nur der Feuchte.
- **Messung (v2, Streifen im Montagezustand a = 0,5):** σx springt an der Kante von −10,2 auf −3,8 MPa, σy läuft stetig durch (Gleichgewicht ✓). Innen ist |σx| an der Kante 7 % höher als in der Mitte. Maximale Ausnutzung in den Ecken am nassen Austritt: 3,19 (1 mm) bzw. 3,36 (0,5 mm). Die Ecke ist eine Singularität, der Wert hängt vom Netz ab. τxy max 3,8 bzw. 4,5 MPa.
- **Deutung:** Bei Quellung (Eigendehnung) ist die Spannung nicht an der Einspannung am größten wie beim Biegebalken. Sie folgt der behinderten Dehnung. Kritisch an der Kante sind in der Praxis die Dickenstufe bzw. der Knick am Subgasket (3D) und der Feucht-Trocken-Wechsel. Beides ist in diesem Scheibenmodell nicht enthalten.
- **Fundstelle:** `sim/membran/membran_ansicht.py` (v1-Bild: `draufsicht_membran_v1_ohne_dichtungsstreifen.png`), `ansicht_nr211.json`.
- **Status:** behoben; offen: Kantenmodell Subgasket (Querschnitt durch die Dichtungskante mit Dickenstufe).

## B-BZ-009 · PI-Prüfung: Ausgabegrenze und E_rev-Konvention · 26.10.2026
- **Beobachtung:** PI (qwen-gross, lokal) hat zweimal ohne Prüfbericht geendet: 1. Timeout (GPU parallel durch FluidX3D belegt), 2. nach 19 min Abbruch an der Ausgabegrenze von 16 384 Tokens, die vollständig im Denkteil verbraucht wurden (stopReason `length`).
- **Messung:** Im Denkteil fand PI trotzdem einen echten Punkt: E_rev = 1,1825 V liegt rund 60 mV unter der Gasphasen-Nernstspannung. Ursache: `e_rev()` nutzt die übliche Korrelation 1,229 − 0,846 mV/K·(T−298) (Amphlett/Larminie, Bezug flüssiges Wasser, ohne p_H2O). Das ist eine Konvention, kein Fehler. Wirkung auf die Ergebnisse: keine. Die Polarisationskurve ist auf 0,72 V kalibriert (E_rev verschiebt nur i0), und die Abwärme wird über LHV gerechnet (1,253 V/U − 1).
- **Fundstelle:** `sim/pi/plausibilitaet.log`, PI-Sitzung `~/.pi/agent/sessions/--home-cae-ai-workspace--/2026-10-26T09-07-33*`, `sim/betriebspunkt/betriebspunkt.py:65`.
- **Status:** 3. Versuch (`auftrag_kurz.md`, `--thinking off`) in 4 min erfolgreich: I, P_el, H₂, Luft, Abwärme < 0,2 %, Kanal-Re −4 %. Verdichter −12 % lag am unvollständigen Auftrag (π 3,30 und η_mech 0,92 fehlten), nachgerechnet ✓. PI-Urteil „Membran nicht überlastet“ falsch (10 MPa ≫ σ_F 3,2 MPa). Bewertung: `sim/pi/pruefbericht_bewertung.md`. Lehre: PI-Aufträge kurz und rechnend, alle Eingaben vollständig, Urteile von PI gegenlesen.

## B-BZ-008 · Surrogat Flugbetrieb: Leistung, Höhe, Temperatur → H₂, Abwärme, Membran · 26.10.2026
- **Beobachtung:** Für Missions- und Systemfragen braucht es ms-schnelle Antworten. Das Vollmodell (0D-Betriebspunkt + 2D-Membran-FEM + FluidX3D-Verteilungsfaktor) braucht 4,5 s je Punkt.
- **Messung:** GP-Surrogat (sklearn, RBF+White, 5 Eingänge P_el 10–55 kW, Höhe 0–7620 m, ΔT_ISA −15…+25 K, T_Stack 60–85 °C, r.F. 0,3–0,8), 300 LHS-Proben. Ausgaben u. a. H₂ kg/h, η, Verdichterleistung, P_netto, Abwärme gesamt, Kühlluftbedarf, Membranausnutzung. Gütemaße: `sim/surrogat/kreuzvalidierung.json`: R² > 0,99 für alle Ausgaben außer `membran_restzug` (0,667) — der Restzug ist an der Fließgrenze abgeschnitten (Knick), den glättet ein RBF-GP nicht. Für Restzug Vollmodell oder Klassifikation „fließt ja/nein“ verwenden.
- **Fundstelle:** `sim/surrogat/` (vollmodell.py, surrogat.py, mission.png, karten.png); Skill `cae/brennstoffzelle-sim`.
- **Status:** gebaut. λ_min (Verteilung) ist nicht trainiert, sondern wird direkt aus den FluidX3D-Läufen übernommen (höchste stabile Re).

## B-BZ-007 · ElmerFEM StressSolve 2D: Wärmedehnung im ebenen Dehnungszustand ohne z-Anteil · 26.10.2026
- **Beobachtung:** Ein allseitig festgehaltener Block mit Eigendehnung α·ΔT liefert in Elmer σ = −E·α/((1+ν)(1−2ν)) statt −E·α/(1−2ν). Zusätzlich verschiebt StressSolve das Netz standardmäßig (`Displace Mesh`), Knotenfilter über Koordinaten treffen dann falsche Körper.
- **Messung:** Testblock E = 65,25 MPa, ν = 0,4, α = 0,1033: Elmer −24,07 MPa, analytisch −33,69 MPa (Faktor 1/(1+ν)). Mit α′ = α(1+ν), σ_z = ν(σ_x+σ_y) − E·α und `Displace Mesh = False`: Elmer 13,4 MPa gegen eigenes FEM 12,6 MPa von Mises (+6 %, quadratische Elemente an der Stegkante).
- **Fundstelle:** `sim/membran/elmer_vergleich.py`, `sim/membran/elmer_vergleich.json`.
- **Status:** umgangen und dokumentiert. Gilt für Quell- und Wärmedehnung in 2D-Plane-Strain mit Elmer.

## B-BZ-006 · Membran NR-211 fließt beim Befeuchten, Restzug nach jedem Flugtag · 26.10.2026
- **Beobachtung:** Die Quellung von λ = 3,5 (Montage 25 °C/50 %) auf λ = 14 (Betrieb nass 80 °C) ist in der Ebene durch GDL und Stege behindert. Die Membran fließt plastisch, beim Trocknen bleibt Zug.
- **Messung:** 2D-FEM (orthotropes GDL, ebener Dehnungszustand): NR-211 25 µm σ_vM = 11,2 MPa bei σ_F = 3,2 MPa (Ausnutzung 3,5). Flugtag-Zyklus (nass → trocken auf Höhe → Abstellen 25 °C/30 %): Restzug 8,6 MPa = σ_F, also plastisch jeden Tag → Ermüdung, Risse, H₂-Crossover. ePTFE-verstärkt 15 µm: σ_vM = 8,9 MPa, σ_F = 6,5 MPa (1,4), Restzug 9,1 von 17,2 MPa → Shakedown (elastisch). Druckdifferenz 20 kPa: Durchbiegung 1,7 µm, vernachlässigbar. Stegpressung 1,25 MPa.
- **Fundstelle:** `sim/membran/membran_fem.py`, `ergebnis_nr211.json`, `ergebnis_verstaerkt.json`, `lf2_*.png`. Werkstoffwerte als Richtwerte in der Größenordnung von Kusoglu et al. 2006 (Tabelle nicht Punkt für Punkt aus der Quelle), Springer-Isotherme 1991 — **gegen Quelle/Datenblatt prüfen**.
- **Status:** Empfehlung verstärkte Membran + Feuchtehub begrenzen (r.F. am Eintritt, Abschalt-Trocknung). Offen: E(T, r.F.) und σ_F gegen Datenblatt prüfen; Ermüdungsdaten (σ–N) für RH-Zyklen fehlen.

## B-BZ-005 · FluidX3D: Grenzen für das Flowfield (Re, Temperaturrand, Druckrand) · 26.10.2026
- **Beobachtung:** (1) Ganze Platte bei realer Re = 291 nicht stabil: Kanal nur 4 Zellen tief bei 0,1 mm, τ = 0,5012 → divergiert (auch mit SUBGRID). (2) `TYPE_S|TYPE_T` an Festkörpern wirkt **adiabat**, die Luft bleibt bei Eintrittstemperatur. (3) Druckregler, der vor der viskosen Einschwingzeit nachregelt, treibt Δρ hoch → Divergenz bei Re 27. (4) Einzelkanal mit ρ = 1 an Ein- **und** Auslass divergiert (kein Druckgefälle möglich).
- **Messung:** Plattenläufe als Re-Leiter (Re_lbm 10/20/27 bei Δρ ≈ 4 %), Kanalreibung f·Re = 63,3 gegen 65,5 analytisch (−3 %). Einzelkanal 12,5 µm bei Re = 291: f·Re = 67,1 (+2,4 %), Nu = 4,2, thermische Abklinglänge 7 mm (95 % nach 21 mm), Temperaturrand als wandnahe TYPE_T-Fluidlage. Bei 25 µm divergierte der Pfropfeneinlass (τ = 0,512).
- **Fundstelle:** `sim/gas/lauf_fluidx3d.py`, `kanal_thermisch.py`, `laeufe/*/ergebnis.json`, `warteschlange.log`.
- **Status:** umgangen. Verteilung bei realer Re nur über den Re-Trend abgesichert, nicht direkt gerechnet.

## B-BZ-004 · Luftverteilung im Kathoden-Flowfield: CAD-Anordnung (U) stark ungleich · 26.10.2026
- **Beobachtung:** Die CAD-Anordnung (`cad/bz_stack.py`: Luft ein oben links, aus oben rechts, Verteilerzone 10 mm) versorgt die oberen Kanäle 2,2-fach so stark wie die unteren. Die 0,4 mm tiefe Verteilerzone hat einen Hele-Shaw-Widerstand in der Größenordnung der Kanäle.
- **Messung:** FluidX3D (27 M Zellen, 0,1 mm), Re_lbm 10: Variante A (CAD) max/min 2,15, λ_min = 1,37 bei λ = 2,0. Variante B (Auslass unten rechts, Z-Anordnung) max/min 1,17, λ_min 1,86. Variante C (Z + Verteilerzone 25 mm) max/min 1,07, λ_min 1,95. Gesamtdruckverlust Manifold–Manifold ≈ 5,6–5,9 kPa (Kanal analytisch 2,8 kPa).
- **Fundstelle:** `sim/gas/laeufe/{A,B,C}_re*/verteilung.png`, `ergebnis.json`.
- **Status:** Empfehlung Z-Anordnung (Luft aus diagonal) und breitere Verteilerzone; C braucht eine 30 mm breitere Platte. Re-Leiter: A max/min 2,15/2,16/2,17 (Re 10/20/27), B 1,17, C 1,07/1,06 → Verteilung praktisch Re-unabhängig; bei Re 291 ~2,2 (Extrapolation). λ_min A 1,37, B 1,86, C 1,95.

## B-BZ-003 · Fertigungstechnologien und Sauberkeitsanforderungen (2.20) · 22.10.2026
- **Beobachtung:** PEM-Stack-Qualität wird zu einem großen Teil *vor* dem Betrieb definiert: Fertigung der MEA (CCM+GDL) und Reinheit der Handhabung. Beide Seiten haben direkte Auswirkungen auf die zwei langlebigkeits-kritischen Größen des Projekts: H₂-Crossover (2.14) und Katalysator-Giftung (2.12).
- **Messung:** Fertigungskette in 6 Stufen: (1) Pt/C-Pt-Fe/C-Screen-Print/Coating, (2) GDL PTFE-Belegung, (3) Hot-Press-Laminierung (100–140 °C, 5–20 bar, 30–120 s), (4) Zell-Indexierung, (5) Stack-Assembly, (6) EOL-Test (H₂→air < 0.1 vol.%). Sauberkeits-Parameter: Na⁺/Cl⁻ < 1 µg/kg, CO < 0.2 µmol/mol (ISO 14687), O₂ < 4 vol.% Anoden-Recirc, Partikel ISO 14644-1 Kl. 8 (< 35 200/m³).
- **Fundstelle:** US7147959 B2 (2015, 130 °C Hot-Press); DOE FCTT 2020 (Kostenziel ~ 20 USD/kW, i_cross = 2 mA/cm²); US-DOE MYRD 2024 (In-line Defect-Diagnostics); ISO 14687 (H₂-Qualität für BZ); ISO 14644-1 (Klassen 7/8); Tan et al., J. Electrochem. Soc. 2020 (Silikon-Giftung bei < 10 ppm).
- **Status:** beurteilt — in Doku als §2.20 übernommen (bericht/kapitel/teile/02_19_fertigung_sauberkeit.tex, Bericht 22 S.).

## B-LL-001 · Lessons-Learned-Dokument (eigenes PDF) · 21.10.2026
- **Beobachtung:** User-Anforderung: Lessons Learned aus einem Wasserstoffprojekt (Verbrennung/Einblasung/Kaltlauf). Sieben Erfahrungspunkte verbatim vom User: H2 sammelt sich oben; bei Verbrennung ist NOₓ das Thema; bei Einblasung verdrängt H₂ die benötigte Luft; **Einblasung soll ventilnah geschehen (Injektor kurz vor Einlassventil/im Einlasskanal, nicht mittig im Ansaugtrakt)** — User-Korrektur 2026-10-21; Abdichtung nicht unterschätzen; Druckregelung der H₂-Einblasung ebenso; Öl ist ebenfalls wichtig (H₂-Diffusion in Öl, Wasser im Öl, thermische Ölalterung); BHKW Notstrom in der Wohnsiedlung → massive Geruchsbelästigung.
- **Messung:** Umsetzung `entwurf/lessons_learned_wasserstoff.tex/pdf` (7 S., ~0,4 MB, pdflatex 2× exit 0, 0 `!`-Fehler). Jeder Punkt mit Befund-Logik (Beobachtung = persönliche Erfahrung / Konsequenz / Fundstelle / Status) + 8-Punkt-Checkliste (Punkt 4 = Einblasposition ventilnah). Referenzwerte (Dichte 0,084 kg/m³, Explosionsbereich 4–75 vol %, Zündenergie ≲ 0,02 mJ, laminare Flammgeschwindigkeit ca. 2,8–3,0 m/s, kinetischer Durchmesser 2,9 Å, 700-bar-Dichte ca. 41 kg/m³) aus Literatur/diesem Projekt — nicht als Erfahrung getarnt.
- **Fundstelle:** `entwurf/lessons_learned_wasserstoff.pdf` (V0.2, Thomas Schmiegelt). Separates PDF, nicht im paper_bz_flugbetrieb.tex.
- **Rendering-Overhaul 2026-10-21:** tcolorbox-Blöcke (Beobachtung=blau, Konsequenz=orange, Fundstelle=grau, Status=grün) mit Box-Titel, titlesec-Farb-Sektionen (Navy/Blau) + Titellinie, Titelseite (doppelte Linie + Metadaten-Tab), fancyhdr-Kopfzeile, enumitem-Liste — User-Feedback „rendering ist noch nicht schön" damit abgearbeitet.
- **Status:** Abgeschlossen. Offen für Erweiterung: konkrete Messwerte (Geruch/BHKW, NOx-Messwerte, λ-Betriebfenster), wenn vorhanden.

## B-HF-001 · H2FLY: LH2 statt H2G — und Joby-Tochter (seit 2021) · 21.10.2026
- **Beobachtung:** H2FLY GmbH (Stuttgart, ehem. Auenwald, HRB 751648) entwickelt
  wasserstoff-elektrische Antriebsstränge für die Luftfahrt. Zentrale Abgrenzung
  zu ZeroAvia/Iron Pod/Airbus-FAME: **flüssiger, kryogener Wasserstoff (LH2,
  ~220 K) statt 700-bar-Druckgastanks**. Stack-Basis: PEM. BZ-Systeme „von
  30 kW bis in den Megawattbereich" (eigene Produktseite).
- **Messung:** h2fly.de (Solutions/Flyer/About), Joby-10-K (SEC,
  joby-20251231: „Our subsidiary, H2FLY…optimized fuel cell system"),
  h2fly.de/en/about-us („In 2021, Joby Aviation acquired H2FLY").
- **Fundstelle:** h2fly.de/en/about-us; sec.gov joby-20251231.htm.
- **Status:** offen (Faktenbasis gesichert) — H2FLY = Joby-Tochter 2021,
  eigene BZ-Systementwicklung (Joby-10-K + h2fly.de: „designed and built
  the proprietary fuel cell system").

## B-HF-002 · H2FLY-Flugmeilensteine (alle LH2, bemannt) · 21.10.2026
- **Beobachtung/Messung:** Chronologie der verifizierten Erstflüge:
  - 2016: HY4 (Cessna-172-Basis, Kennung S5-MHY) erster Flug (Druckgas-H2).
  - 2020: Fluggenehmigung für Generations-HY4 mit **vollständig redundanter
    Antriebsarchitektur**; > 100 Starts; wasserstoff-elektrischer
    Überlandflug Stuttgart–Friedrichshafen (124 km, **erster
    H2-elektrischer Flug zwischen zwei Verkehrsflughäfen**, Anfang 2023).
  - 05.04.2023: erste **Befüllungstests** mit integriertem LH2-Tank (HEAVEN).
  - 28.04.2023: **Kopplungstests** LH2-Tank + BZ-System am Boden (Air Liquide
    Campus Grenoble) — „weltweit erster Meilenstein" (PM 28.04.2023).
  - 07.09.2023: **weltweit erster Flug eines bemannten Flugzeugs mit LH2**
    (HY4, Maribor Slowenien, Projekt HEAVEN, 6 Partner, Air Liquide = Tank).
  - Juni/11.07.2024: **Joby-Aviation-840-km-Vorwärtsflug** (523 mi) —
    weltweit erster Vorwärtsflug eines VTOL/eVTOL mit LH2 (Joby-S4-Derivat,
    40 kg LH2 aus Joby-eigenem Tank, BZ-System von H2FLY; Landung mit
    10 % Rest-LH2; USAF-Agility-Prime-zugeordnet; electrive 16.07.2024).
- **Fundstelle:** h2fly.de/de (3 Highlights), PMs 05.04/28.04/07.09.2023,
  electrive.com 16.07.2024, hydrogeninsight.com 11.07.2024, aviationweek.com,
  h2fly.de/de (Highlights).
- **Status:** belegt — Primär-PMs H2FLY + unabhängige Presse; keine Widersprüche.

## B-HF-003 · H2FLY-Technikaufbau (Go4H2-Hybrid + H2F-175 + BALIS 2.0) · 21.10.2026
- **Beobachtung:** Go4H2 (NIP 03B10702E/2, 01.07.2017–31.12.2019, BMDV) als
  Verbund: Ulm (Lead, PDM/Leistungselektronik, Backup-Motor+Inverter),
  DLR (Batterie, BZ-System+Hybridisierung+Steuerung), Diehl (IMA-Steuerung,
  Toolchain), Siemens→Rolls-Royce (Elektromotoren), H2FLY (Sicherheitskonzept
  Tank+Trag, HMI, Permit-To-Fly, Integration). Subsysteme (HAP2–5):
  BZ-System, BZ-Batterie-Hybrid, Kühlung, Tank.
- **Messung:** Modularität: „modularer Aufbau … sinnvollste Lösung"; Module
  minimieren gegenseitige Beeinflussung, Common-Cause-Vermeidung →
  Fehlertoleranz/Redundanz. 2016er-HY4-Gerät: BZ + Li-Ion-Hybrid (Direkt-
  Hybridisierung, vgl. Nishizawa/Kallo 2013). 2020-Generation HY4: „vollständig
  redundante Antriebsarchitektur", Fluggenehmigung 2020, >100 Starts.
  H2F-175 (Ankündigung 16.06.2023): nächste BZ-Generation, 20–80-Sitzer,
  Volllast bis 27 000 ft. BALIS 2.0 (BMDV 9,3 M€, 2024–2026, H2FLY-Leitung,
  DLR+Diehl): 350-kW-BZ-Modul, Bodentest 2025 im DLR-BALIS-Testfeld Empfingen.
  Joby-Demonstrator: 40 kg LH2 (Joby-Tank) + H2FLY-BZ-System (H2F-175-Programm).
- **Fundstelle:** edocs.tib.eu Go4H2-Abschlussbericht (Flade/Schirmer/Stephan,
  2020); h2fly.de PM 16.06.2023; h2fly.de/de PM 06.05.2024 (BALIS 2.0);
  electrive 16.07.2024; Joby-10-K (SEC, FY2025).
- **Status:** belegt — Architektur-Konsens: PEM-BZ + Li-Ion-Hybrid,
  modular, redundanzgetrieben, BZ-System H2FLY-eigentlich.

## B-HF-004 · H2FLY-Sicherheitskonzept (Go4H2: Tank, Sensorik, HMI, EASA) · 21.10.2026
- **Beobachtung:** H2FLY-Teilprojekt Go4H2 = Schwerpunkt Flugsicherheit:
  „Sicherheitskonzepte und Architekturen auf Basis von Sicherheitsanalysen";
  Fokus Tanksystem + Systemsteuerung + Piloten-Interaktion. H2FLY koordinierte
  das **Permit-To-Fly** (Flugzeughalter, Antragsteller, Sicherheitsnachweise,
  Definition/Begleitung/Dokumentation der Tests).
- **Messung:** (a) **Explosionsschutz** der Rumpfkabine wegen der H2-Speicherung
  (H2FLY-Teilprojekt-Abstract). (b) **Funktionale Sicherheitsanalyse nach
  ARP4754** → kritische Punkte Tanksystem identifiziert → Schottungskonzept
  weiterentwickelt. (c) **Common-Cause-Analyse-Methode** auf Tank-Bereich
  beschränkt → Fehlertoleranz/Redundanz. (d) **Vermeidung von Überdruck**
  in allen aus der Sicherheitsanalyse identifizierten Bereichen. (e)
  **Modulare Architektur** „so wenig gegenseitig beeinflussen; Common Causes
  vermeiden". (f) **H2-Konzentrat ionsmessung**: 4+ Sensoren ( äußere
  Nacelle, linkes/rechtes Kabineninnere, Tankabteil) getestet, 1,2 % H2-Testgas
  (Testbericht 10.10.2019). (g) **Tank-Dump-Ventile**: je einzeln steuerbar,
  Low-/High-Pressure-Kaskade über 5-bar-Schwelle, manuell vom Cockpit.
  (h) **Niedrig-Durchsatz-Druck-System**: Tank über Druckerzeuger
  auf Betriebsspannung (Go4H2-Druckgas-Tank, 700-bar-Glasfasertanks).
  (i) **HMI/Piloteninterface**: redundante Anzeige, Warn-Konzepte,
  Sicherheitsmaßnahmen (Flugzeugbetrieb + H2-Sensorik + Ventile).
- **Fundstelle:** edocs.tib.eu Go4H2-Abschlussbericht 03B10702E/2 (S. 4–8,
  S. 21–22, S. 27/27), h2fly.de/de (Highlights: „höchste Sicherheitsanforderungen";
  PM 28.04.2023: „In Zusammenarbeit mit Air Liquide neue Sicherheitskonzepte
  zur Vorbereitung auf die Kopplungstests erarbeitet"); DLR (BALIS);
  HeavEN-Konsortium (Air Liquide + DLR = Tank + Systemintegration).
- **Status:** belegt — H2FLY-Position = „Sicherheitskonzept für H2-Speicherung
  und BZ-System" als Kern-Kompetenz; EASA CS-23/CS-25 als Zielrahmen (PM 28.04.
  2023). LH2-spezifisch: Tank + Kühlung (LH2 ~220 K) + Betankungs-
  Infrastruktur (H2FLY + Air Liquide + DLR) — keine Einzel-BZ-Abdichtung
  dokumentiert (Basis: PEM-Stack + BOP).

## B-HF-005 · H2FLY-Publikationen (Kallo, Schirmer, Waiblinger et al.) · 21.10.2026
- **Beobachtung/Messung:** Go4H2-Abschlussbericht S. 26/27 „Literatur (Auswahl)"
  listet:
  - Nishizawa A., Kallo J., Garrot O., Weiss-Ungethüm J. (2013). Fuel cell and
    Li-ion battery direct hybridization system for aircraft applications.
    Journal of Power Sources 222, 294–300. DOI: 10.1016/j.jpowsour.2012.05.092.
  - Renouard-Vallet G., Saballus M., Schumann P., Kallo J., Friedrich K.-A.,
    Müller-Steinhagen H. (2012). Fuel Cells for civil aircraft application:
    On-board production of power, water and inert gas.
    Chemical Engineering Research & Design 90, 3–10. DOI: 10.1016/j.cherd.
    2011.07.016.
  - Renouard-Vallet G., Kallo J., Friedrich A., Schirmer J., Saballus M.,
    Schmithals G. (2011). Fuel Cells for Aircraft Applications.
    ECS Transactions 30 (1), 271–280. DOI: 10.1149/1.3562482.
  - Waiblinger W., Kallo J., Schirmer J., Friedrich A. (2015). High Temperature
    Polymer Electrolyte Fuel Cell Systems for Aircraft Applications.
    In: High Temperature Polymer Electrolyte Fuel Cells Springer Verlag,
    511–525. ISBN 978-3-319-17081-7.
  - Rathke P., Kallo J., Schirmer J., Stephan T., Waiblinger W.,
    Weiss-Ungethüm J. (2013). Antares DLR-H2 – Flying Test Bed for Development
    of Aircraft Fuel Cell Systems. ECS Transactions 51 (1), 229–241.
    DOI: 10.1149/05101.0229ecst.
  + Abschlussbericht Go4H2 (2020, TIB, 27 S., kostenlos) — selbst zitierfähig.
- **Fundstelle:** edocs.tib.eu/files/e01fb21/1758325550.pdf
  (S. 26/27, „Literatur"; Go4H2 = 03B10702E/2, NIP-Phase-2, BMDV
  (BMBF), 01.07.2017–31.12.2019).
- **Status:** belegt — 6 verwertbare Publikationen; alle DOI-verifizierbar
  (Crossref). Kallo = Mitgründer H2FLY, ex-CMO, ex-Kallo-Universität Ulm.

## B-RA-004 · Sektion 2.1 + 2.17 eingebaut, Split-PDF-Satz erstellt / 21.10.2026

**Beobachtung:** Zwei neue Sektionen in Kapitel 2 (BZ im Flugbetrieb):
- **2.1** `Funktionsprinzip und Komponenten der PEM-Brennstoffzelle`
  (label `sub:funk`) — elektrochem. Reaktionsgleichungen (Anode/Kathode/Gesamt),
  theoretische Spannung 1,23 V, Betriebspunkt 0,6–0,8 V, Stack 300–500 V.
  Sechsteilig: PEM-Membran (LT-Nafion 60–80 °C; HT PA-PBI/Ion-Pair 120–200 °C),
  Katalysator (Pt), GDL, MEA, Bipolarplatten (BPP), Endplatten/Druckrahmen.
  BOP: H2-Seite, Luftseite, Kühlung, Leistungselektronik, EMS/Steuerung.
- **2.17** `Industrie-Programme: Safran und Airbus` (label `sub:indust`) —
  Safran OPAL, NIMPHEA (HT-PEM), TROPHY (H2-Verbrennung, NICHT PEM),
  Advent/Safran MoU, Advent/ZeroAvia MoU, Airbus/Safran/ZeroAvia MoU,
  Iron Pod 1.2 MW, Aerostack JV, FAME (CORDIS 101140559),
  ZeroAvia E-Fan X (2016) + ZA600 (Dornier 228), Universal Hydrogen DHC-8-300.

**Messung (Paper-Status):** 14 Kapitel, 35 Seiten, 0 undefined refs, 0 LaTeX-Fehler.
Zwei `\clearpage` vor jedem `\section`, damit jede Seite eindeutig einem
Kapitel zugeordnet werden kann (Split-Voraussetzung).

**Fundstelle:**
- `entwurf/paper_bz_flugbetrieb.tex` — 99 158 B, 1793→2054 Zeilen
- `entwurf/newsec/funk21.tex` — Quelle der 2.1 (3 292 B)
- `entwurf/newsec/safran217.tex` — Quelle der 2.17 (7 964 B)
- `entwurf/paper_bz_flugbetrieb.pdf` — 35 S., 550 462 B (Gesamt)
- `entwurf/pdfs/` — **15 PDFs** (00_titel + kapitel01…14), je 613–2 661 kB
- `entwurf/pdfs/00_titel_abstract.pdf` — Titel + Abstract + TOC-PDF (2 S.)
- `entwurf/pdfs/PLAN.txt` — Seitenzuordnung aller 15 Dateien
- `entwurf/pdfs/README.txt` — Merge-Anleitung (pdfunite-Kommando)
- `entwurf/paper_zusammen_gefuegt.pdf` — Merge-Test (35 S., 7 887 kB)

**Status:** Sektionen 2.1 + 2.17 sind im Paper, kompiliert, TOC korrekt,
Bezug `\ref{sub:funk}`→2.1, `\ref{sub:indust}`→2.17, `\ref{sub:dichtung}`→2.13.
Split-PDF-Satz vollständig in `entwurf/pdfs/`. Merge-Test erfolgreich
(pdfunite → 35 Seiten). Backup: `paper_bz_flugbetrieb.tex.v04-backup`
(Stand vor dem Einbau, 87 746 B).

## B-RA-003 · BZ-Raumfahrt-Kapitel (2.15) im Paper / 15.10.2026
- **Beobachtung:** User-Frage: BZ in der Raumfahrt — Material, Brennstoff, Sicherheit, Normen, Membran bei Raketenstart.
- **Messung:** Web-Recherche (Apollo/ISS/Shuttle, NASA-Glenn, ECSS, Apollo-1); Kapitel 2.15 mit 5 Sub-Sections (Einsätze, Brennstoff/Materialien, Sicherheit, Normen, Start-Belastung) + Befund; PDF 26 S. exit 0, pdftotext 0 kaputte Makros; DOCX 59 kB.
- **Fundstelle:** `entwurf/paper_bz_flugbetrieb.tex` (sub:bz-raum), PDF/DOCX ibid.
- **Status:** GELÖST. Offene Kanten: \textmu-Warning in DOCX (1×, pandoc); exakte Gemini-Flugzeit pro Mission nicht im Text (nur "<650 W, <200 h").

## B-BZ-002 · BZ-Vertiefung: Aufbau/Material/Dichtung/Normen/Patente in Kap. 2 · 09.10.2026
- **Beobachtung:** User-Frage: BZ um Material, Dichtungen, Aufbau, Normen, Vorschriften
  und Patente erweitern. Bestands-Check: diese Tiefe fehlte im Paper (nur MEA/BPP-Stichworte
  in Kap. 2, keine Dichtung, kein Normen-Block, keine Patente).
- **Messung:** 3 neue Unterabschnitte 2.11--2.13 in Kap. 2: Stack-Aufbau & Kern-Materialien
  (Nafion-ER 100--160 µm, Pt/C + Pt-Fe/C, GDL PTFE 400--800 nm, BPP C-C/SS316L/Al);
  Dichtung (EPDM vs VMQ vs FKM/FVMQ, Kompressions-Set < 10 % / 1000 h / 90 deg C als
  Langlebigkeits-Trennkriterium, Si-Auswaschung giftet Pt-Katalysator); Normen
  (ISO 14687: CO < 0.2 umol/mol, NH3 < 0.1, S-Gesamt < 4 ppb; ISO 2719; SAE J 2601; EN 17128;
  EASA CS-25 / GTR-13); Patente (EP/DE Sealing-BPP, US MEA/Membran, FCS-Air YASA/Safran/Airbus).
- **Fundstelle:** Web: Frontiers-in-Mech-Eng 2026 (Sealing-Overview), CanCarb + Thermax
  Material-Datensheets; ISO 14687 (2019) + ISO 2719 (2019) via FuelCellWorks-Mirror;
  SAE J 2601 (2007); Patente: Google-Patents via research_stack (PubNrs notiert in
  forschung/patente/ -- 2026-10-09).
- **Status:** beurteilt -- in Doku konsistent uebernommen (Kap. 2, Sektionen 2.11-2.13);
  PDF 26 S. + DOCX neu gebaut, beide exit 0; pdftotext: 0 kaputte Makros, alle Stichworte
  im PDF sichtbar. OFFEN: FKM/FVMQ-Prueflauf bei 700 bar / 90 deg C (Langlebigkeit)
  + exakte Patentschriften (Claims) fuer Sealing-BPP -- nur Familien noch nicht einzeln
  gegenuebergestellt.

## B-CO-001 · H2-Sicherheits-Kapitel eingefügt + PDF/DOCX gebaut · 09.10.2026
- **Beobachtung:** User-Frage: H2-Sicherheit im Luftfahrtbereich — Grenzen,
  sicherheitsrelevante Probleme, Lösungen, Abschalt-/Sicherheitsvorrichtungen
  als neues Kapitel; zusätzlich Word-Dokument (PDF-Compile zu langsam).
- **Messung:** Neues Kapitel „Wasserstoff-Sicherheit im Luftfahrtbetrieb"
  (sec:sicher) vor „Offene Fragen" eingefügt, 6 Subsections: Regelwerk
  (EASA CS-25 Amdt. 28 / CS-VLA / CS-MM / Fast-Track, GTR-13, NFPA 2/407,
  SAE AIR 7765, ISO 19880/19881, ICAO AN 4007/9761), Grenzwerte
  (Flammbereich 4–75 vol%, MZU ~0,02 mJ, LFL 4 vol%, Abschalt-Stufen
  10/25/100 % LFL, Leck <1 mg/s, Flammgeschwindigkeit ~3 m/s),
  Problemfelder (HIAD-2.0: 628 Ereignisse, 23,1 % mechanisch, 19 % Betrieb,
  H2-Verdampfung 34CrNiMo6/42CrMo4/Ti, Flashback <10 mm, Tankzerreißen
  700–850 bar CFType IV, LH2-Verdampfung 0,1 %/h), BZ-intern
  (H2-Crossover, Membran, 63 % Betriebsausfall durch FCS intern),
  Abschaltvorrichtungen (Kette: Sensoren 2oo3 → Logik → Ventile →
  PRV/DV → N2-Purge; Motor-Druck-Tankventil, 2 Solenoid-Druckstutzen,
  Rückschlagventil, PRV + Safety-Blende, N2-Purge 30–60 s, Trigger:
  10/25 % LFL, BZ-Crossover, Membran-EIS, N2-Fluss, Überdruck,
  BMS; FCS-intern: Strom-/Spannungs-/Temperaturgrenzen, Crash-
  Trennung), Konsequenzen fürs Projekt (Material 316L/Inconel 625,
  Detektion, Trennung, Druck, Containment), Befund (Kette im
  Sicherheitsnachweis als Ganzes).
- **Fundstelle:** entwurf/paper_bz_flugbetrieb.tex (sec:sicher, Zeile 1386),
  Sources: EASA AD 2026-07-001 (Fast-Track), SAE AIR 7765, NFPA 2/407,
  ISO 19880-6/7, HIAD-2.0 Review (MDPI 2025).
- **Status:** Offen — AS 6788 (eVTOL FCS) wurde NICHT verifiziert →
  aus dem Kapitel entfernt; Zahlen wie Leck <1 mg/s als
  Demonstrations-Flughilfswert gekennzeichnet.

## B-CO-002 · PDF-Compile-Fehler-Cluster behoben (24 S. ok) · 09.10.2026
- **Beobachtung:** pdflatex brach mit „Misplaced \noalign" /
  „\end{equation*} invalid in math mode"; pandoc brach an
  „expecting \end{center}" L1584 — Ursache war NICHT das neue Kapitel.
- **Messung:** 4 Bugs: (1) Zeile 45 Cover: `\[6pt]` statt `\\[6pt]`;
  (2) 30 Tabellen-Zeilen mit Einzel-`\` statt Doppelt-
  `\\` (tabular-Row-Terminator → \noalign-Fehler); (3) Zeile 1281:
  `Einlass 35\$^\circ\$C ... )$` → hängendes `$$`; (4) Zeile 523:
  `$\rho_{\text{CFRP}} =$` ungeschlossenes Mathe-Intervall über
  Zeilenumbruch. Alle repariert.
- **Fundstelle:** entwurf/paper_bz_flugbetrieb.tex L45, L356–549 (tab.),
  L1281, L523.
- **Status:** Behoben — PDF 24 S. exit 0, DOCX 54 kB exit 0.


## B-TP-001 · Prototyp-Testkapitel (Kap. 9) eingefügt · 08.10.2026
- **Beobachtung:** User-Anforderung: Testverfahren, Montagevorrichtungen
  und Aufbauten für den ersten Prototypen — E-Maschine, Wasserstoff-
  System, Elektronik, Halter/Befestigungen.
- **Messung:** Neues Kapitel 9 „Erster Prototyp: Testverfahren,
  Montagevorrichtungen und Aufbau" (5 Subsections + Iron-Bird):
  9.1 E-Maschine (8 Testverfahren, Back-to-Back, ISO 21940 G2.5,
  IEC 60034-18 L10), 9.2 BZ (Single-Cell → Short-Stack → Full-Stack,
  EIS, H₂-Crossover, 5000 h), 9.3 Tank/TPRD (SAE J2395: Burst
  ≥2×NWP, 20.000 Zyklen, Feuer, Prall), 9.4 Elektronik (800 V-Bus,
  EMV IEC 60664/60068, HIL dSPACE, ISO 26262 ASIL-D), 9.5 Halterungen
  (Ultimate 1,5×, Fatigue DIN-FC-7118, Loose-Bolt FAA-HS-8385475-2,
  Shaker 0–600 Hz), 9.6 Iron-Bird (Lastprofil 20-Pax/1000 km,
  Zulassungskriterien). Referenz: DLR BALIS (modulare Testfelder,
  Schaltmatrix, 2025 publiziert) als Vorbild der Architektur.
- **Fundstelle:** Entwurf/paper_bz_flugbetrieb.tex Kap. 9, Seiten 14–18
  (19 Seiten total); BALIS: DGLR 2025/630212, EUCASS 2025/399.
- **Status:** GESCHLOSSEN — Version 0.4 im PDF (0 Fehler, 19 Seiten).
  Offene Punkte: Sizing-Runde (Endurance/kW) bestimmt die Test-
  Lastprofile; externe Prüfstellen (TÜV/MTU, dSPACE) noch nicht
  ausgewählt.

---

## B-MW-001 · Wartungsintervalle Stack/Membran · 08.10.2026
- **Beobachtung:** PEM-St...[truncated]
- **Beobachtung:** `rechen/speicher_vergleich.py` und das Paper (Kap. 4)
  führten H₂-Dichten von ~3,2 / 4,2 / 5,5 kg/m³ bei 350/700/1000 bar
  — das ist um den Faktor 10 unter den korrekten Gaszustandswerten.
- **Messung:** Idealgas + Virial-2. Glied (B₂₈₈K ≈ +14,7 cm³/mol):
  350 bar → 24,2; 700 bar → 41,2; 1000 bar → 54,9 kg/m³ (15 °C).
  Bei σ_zul 400–750 MPa, ρ_CFRP 1550 kg/m³, 10 kg H₂:
  Zylinder ≈ 14,8 kg Wand / 0,24 m³; Kugel-Korb ≈ 9,9 kg / 0,33 m³.
  Betankung 20 kg: V = 485 L @ 700 bar → ~10 min bei 50 L/min
  Pumpendurchsatz (entspricht ~3{,}4 kg/min).
- **Fundstelle:** `rechen/speicher_vergleich.py` (Korrektur im selben Tag);
  `entwurf/paper_bz_flugbetrieb.tex` §2.6 (H₂-Dichte), §4 (Tab. 1, Messwerte),
  §8.6 (Betankungszeit).
- **Status:** behoben + in Paper + Skript konsistent übernommen.

## B-BZ-001 · Produktwasser: ~25 kg/h bei 50 kW, 40–70 °C — Magnetkühlung möglich · 08.10.2026
- **Beobachtung:** PEM-BZ erzeugt an der Kathode 36 g H2O je 4 g H2
  (9 g/g). Mit 55 % System-η und LHV-H2: 1 kg H2 → ≈18 kWh →
  **1 kWh ≈ 0,5 kg Produktwasser** → 50 kW ⇒ **≈25 kg/h**.
- **Messung:** Wärmekapazität des Stroms 29 W/K; 200 W Magnet-Verlust
  ⇒ ΔT ≈ 7 K. NdFeB Curie ≈310 °C → thermisch unkritisch.
  **Limitierung: das Wasser ist selbst 60–70 °C — es hält den
  Magnet nur auf diese Temperatur, nicht darunter.**
- **Fundstelle:** paper Kap. 6 (`entwurf/paper_bz_flugbetrieb.tex`);
  Referenz: Toyota Mirai 5 kg H2 / 642 km (dieselbe Größenordnung).
- **Status:** prinzip geklärt für Sizing-Runde; Wärmeübertrager-Bemessung
  offen.

---

## B-SZ-002 · Kugel vs. Zylinder: Wand −40 %, Hüllvolumen +35 % · 08.10.2026
- **Beobachtung:** Barlow-Analyse (thin-wall) liefert unabhängig von Druck,
  H2-Menge und L/D-Verhältnis: Sphären-Wandmasse ≈ 0,58–0,63 der Zylinder-Wandmasse.
- **Messung:** `rechen/speicher_vergleich.py` (analytisch, σ_zul = 400–750 MPa,
  350/700/1000 bar, 10 & 20 kg H2; ρ_CFRP = 1550 kg/m³):
  Ratio 0,600–0,674 → Kugel 33–40 % leichter in der Wand.
  Packwirkung Kugelpackung 0,74 → +35 % Hüllvolumen (Zylinder packt ≈ 1,0).
  700 bar, 10 kg H₂: Zylinder Wand ≈ 14,8 kg / 0,243 m³;
  Kugel-Korb Wand ≈ 9,9 kg / 0,33 m³ (inkl. Packverlust).
- **Fundstelle:** `rechen/speicher_vergleich.py` (Annahmen im Header);
  Tab. 1 + §4 in `entwurf/paper_bz_flugbetrieb.pdf` (700 bar, 10 kg:
  Zylinder Wand ≈ 14,8 kg / 0,243 m³ vs. Kugel-Korb ≈ 9,9 kg / 0,33 m³).
- **Status:** bewertet — Empfehlung: Prototyp 1 = 700 bar Type-IV Zylinder
  (EASA-Pfad); Kugel-Module (SFEER, TRL 6) erst ab System 2/3 (2027+).
  Ventilmasse/Korb-Trigger bei SFEER: 10 Ventil pro Korb vs. 1 pro Zylinder —
  bei Modulgröße ≥ 50 Kugeln ausgeglichen (Annahme, Herstellerdata prüfen!).

## B-SZ-004 · H2-Dichte-Faktor-10-Fehler korrigiert · 08.10.2026
- **Beobachtung:** Erste Rechnung hatte H2-Dichte bei 700 bar um den
  Faktor 10 falsch angesetzt → Volumen 10× zu klein, Betankungszeit
  "48 s" (physikalisch unmöglich für 20 kg H2).
- **Messung:** ρ(700 bar, 15 °C) = 41,2 kg/m³ (reales Gas, Z=0,79);
  V(20 kg) = 485 L; Betankung ≈ 10 min bei 50 L/min-Pumpe
  (≈3,4 kg/min). Korrektur in `rechen/speicher_vergleich.py`
  (RHO-Werte 24,2/41,2/54,9 kg/m³ bei 350/700/1000 bar) und im
  Paper (Kap. 4: Betankungszeit 48 s → ≈10 min, 2 Stellen).
- **Fundstelle:** `rechen/speicher_vergleich.py`;
  `entwurf/paper_bz_flugbetrieb.tex` §4 (Wasserstoff-Versorgung).
- **Status:** GESCHLOSSEN — Dichte-Werte jetzt konsistent in
  Python-Rechnung und LaTeX-Paper; Betankungszeit ≈10 min für
  20 kg bei 50 L/min als Referenzwert.

## B-TP-000 · Twin-Screw-Kompressor als PEM-Air-Side-Option · 08.10.2026
- **Beobachtung:** Zentrifugallader (NEXO/Mirai: Rotary-Vane) ist
  SOTA im PKW-Bereich, aber Teillast-Effizienz unter 60 % stark
  abfallend (Bypass/Ventil nötig) — unattraktiv für Flugzeug
  mit variabler Ram-Dichte.
- **Messung:** Twin-Screw (Opcon 1050, ~10 kW PEM, TRL 6-8):
  positiv-verdichtend → kein Stall, kein Bypass-Ventil, >60 %
  Teillast-Effizienz, oil-free; Nachteile: Masse ~5× Rotary-Vane,
  Geräusch ~105 dBA, Wirkungsgrad < Zentrifugal bei Nominal.
  Referenz: Kulp 2001 (Virginia Tech, ICEC); Brasz 2006 (Purdue
  ICEC); Toyota 2020 (Mirai Zentrifugal + H2-Pumpe).
- **Fundstelle:** §2-y (Wartung) + §8 (Szenario-Vergleichstabelle)
  im paper; Quellenzeilen [Virginia Tech / Kulp 2001],
  [Purdue ICEC / Brasz 2006], [Toyota Industries 2020].
- **Status:** bewertet — Twin-Screw als Backup-Option für
  hohes H2-Gasverhältnis in Teillast, Zentrifugal/Rotary-Vane
  als Hauptweg (SOTA im PKW-Bereich).

## B-RS-005 · arXiv-ID-Präfix ≠ Publikationsjahr · 08.10.2026
- **Beobachtung:** PAPIERE.md-Annotationen nach arXiv-ID-Jahrespräfix (24xx → 2024)
  waren in 3 von 12 Fällen falsch, weil die arXiv-Annahme des Jahres
  ≠ der im Paper angegebenen Publikation/des Datenblatts.
- **Messung:** arXiv-API (`id_list`-Abfrage, submit-date + title) vs. Annotation:
  2412.15137 → 2024-12-19 (OK), 2509.23682 → 2025-09-05 (Annotation „2026" war falsch),
  2310.01265 → 2023 (Annotation „2025" war falsch), 2606.14478 → 26.04.2026 (OK).
- **Fundstelle:** `forschung/PAPIERE.md` (korrigiert); `forschung/research_stack.py`
  (q_arxiv liefert nur ids/title/dates — nicht den Publikations-Jahreskontext).
- **Status:** behoben — PAPIERE.md trägt jetzt „verifiziert 2026-10-08, publiziert <Datum>"
  pro Treffer. Regel: Jahresangabe immer aus arXiv submit-date/abs-page holen,
  nie aus dem ID-Präfix extrapolieren.

---

## B-RS-004 · S2 hart rate-limitiert ohne API-Key · 08.10.2026
- **Beobachtung:** Semantic-Scholar-Graph-API liefert ohne Key hart 429, auch
  mit 5 Retries + Backoff; mit Key (umgebgs-Var `S2_API_KEY`) funktioniert dieselbe
  Abfrage. (Beobachtung · Messung: eigener Request, 5x HTTP 429 · Fundstelle:
  forschung/research_stack.py, q_s2; Status: offen — AUFTRAG: Key anfordern, kostenlos)
- **Messung:** 5x 429 ohne Key (mit User-Agent-Wasserstoff-Forschung/1.0; mit Backoff 2-8s);
  mit Key: 200 + JSON. (Key-Erteilung nicht von mir durchgeführt — kein Account!)
- **Fundstelle:** research_stack.py q_s2(); https://www.semanticscholar.org/product/api#api-key-form
- **Status:** offen — Key-Erteilung ist AUFTRAG an den User; danach S2 voll nutzbar.

## B-RS-007 · EPO OPS 3.2-API in Stack integriert (Auth live verifiziert) · 08.10.2026
- **Beobachtung:** User: "hier gerne eine API einrichten" (developers.epo.org).
  Vorherige q_ops() nutzte OPS 3.1 JSON + "OpsApi"-Header — veraltet/inkorrekt.
- **Messung:** OpenAPI-Spec (ops.epo.org/wsdl/ops.yaml, v3.2) gelesen:
  Auth = OAuth2 client_credentials (Basic User:Key → Bearer-JWT),
  Endpunkt /3.2/rest-services/published-data/search? q=…&Range=1-N, XML-Antwort.
  Live-Test mit Fake-Credentials: **HTTP 401 '<error><code>401</code><message>
  ClientId is Invalid</message>'** → Endpunkt, Methode (POST) und Auth-Schema
  sind damit real im Netzwerk bestätigt (saubere Fehler statt 404/400).
- **Fundstelle:** forschung/research_stack.py (q_ops, q_ops_pub, _ops_auth,
  _ops_get; .env.example; .env wird jetzt geladen — export hat Vorrang).
  OPS-Query = Synopsis-Operatoren (ti=, ab=, pa=, pd>=), kein Free-Text.
- **Status:** Implementierung fertig. **Ausstehend: User-Registrierung unter
  developers.epo.org → API-Key → in forschung/.env setzen** (OPS_USER, OPS_KEY).
  Danach erste Live-Abfrage (z. B. ti=(fuel cell) AND ti=(aircraft)).
  Fair-use-Charter beachten; 4 Mio Calls/Monat freigestellt.

## B-RS-006 · Google Patents: 1 Request/s = 200 OK, dichter = 503 · 08.10.2026
- **Beobachtung:** User-Hinweis: 1 s/Request bei Google Patents funktioniert.
  Bestätigt: 2 Aufrufe mit 1 s Abstand → HTTP 200 (130.301 Treffer).
  Fünfte Anfrage in der Folge (dichter < 1 s, inkl. 3 Retry-Loops) →
  503, der Block hält > 3 min und blockiert danach auch Einzel-RF-Abfragen.
- **Messung:** `research_stack.py` q_gp() umgesetzt (Rate-Limit GP_RATE_S,
  Default 1,0 s, Backoff 2/3/4× bei 503). Live: 2/2 mit 1 s OK, danach
  503 — IP-Burst-Schutz mit Trägeschwellen, nicht reines Rate-Limit.
- **Fundstelle:** forschung/research_stack.py (q_gp, _gp_wait, GP_RATE_S);
  Session 08.10.2026: 2×200 (130.301 Treffer), 5+× 503.
- **Status:** teilweise gelöst. Regel: **≤ 1 RF/s, zwischen Suchen 60 s+,
  bei 503: mind. 10 min Pause** (beobachtet: Block > 5–10 min nach ~6
  Folge-Queries; 2×200 vor dem Burst waren OK). `GP_RATE_S=1` standard;
  Folge-Abfragen einzeln (jeder Prozess-Start = frischer Ticker).
  Für große Sammlungen: EPO-OPS/SerpApi bevorzugen.

## B-RS-003 · Google Patents von diesem Rechner bot-blockiert · 08.10.2026
- **Beobachtung:** patents.google.com liefert von diesem Host 503 (JSON-Endpoint)
  bzw. 400 (HTML-Fallback) — bot-schutz. Auch mit Browser-UA und XHR-Header-Konstellation.
- **Messung:** 8+ Varianten durchprobiert, alle 503/400/wegen 404. (Beobachtung ·
  Messung: eigene Requests · Fundstelle: research_stack.py warn_gp() · Status: bekannt)
- **Fundstelle:** forschung/research_stack.py, warn_gp(); Belege: 503/400 in der
  eigenen Testausführung (Sitzung 2026-10-08)
- **Status:** teilweise überholt (s. B-RS-006) — 1 s/Request funktioniert bei
  "kalt"em IP-Zustand; bei dichten Folgen bleibt 503. Empfehlung Reihenfolge:
  (1) **OPS 3.2 (B-RS-007, Key nötig, ~4 Mio/Monat) für Sammlungen** →
  (2) q_gp mit GP_RATE_S=1 (kalt, Einzelabfragen) → (3) SerpApi →
  (4) Browser manuell.

## B-RS-002 · PubMed-Abfrage: EFetch-Text ist instabil, ESummary-JSON ist sauber · 08.10.2026
- **Beobachtung:** `efetch rettype=abstract` liefert XML mit wechselnder Struktur
  (PMID im Text blockweise, Titel mal vor, mal nach der PMID) → fehlerhafter Parser.
  `esummary retmode=json` liefert dagegen stabile JSON (title, doi, journal, pubdate).
- **Messung:** eigener Vergleich: EFetch → Parse-Ausfälle (Block-Erkennung versagt);
  ESummary → 100% sauber bei 3 Test-Abfragen mit 2-5 IDs. (Beobachtung · Messung ·
  Fundstelle: q_pubmed in research_stack.py · Status: behoben — nutzt ESummary)
- **Fundstelle:** forschung/research_stack.py, q_pubmed()
- **Status:** behoben (08.10.2026) — Standardpfad ist jetzt ESummary; EFetch entfernt.

## B-RS-001 · arXiv: Suchquery muss NICHT zusätzlich verpackt werden · 08.10.2026
- **Beobachtung:** arXiv-API `all:("query")`-Einpackung liefert für dieselbe Query
  91.636 Treffer (Querecke) statt 2-4 (korrekt, relevant). Die arXiv-Suchsprache
  behandelt die äußere Phrase als eigenes Feld und zerrt die Query auseinander.
- **Messung:** A/B-Test, 7 Varianten (Beobachtung ·Messung · Fundstelle: eigene
  .diag_arxiv.py, 08.10.2026): Varianten mit `all:("...")` → 91k Treffer,
  Varianten mit direkter Phrase + AND/OR → 2-4 Treffer, alle themengerecht.
- **Fundstelle:** forschung/research_stack.py, q_arxiv() (Kommentar in der Funktion).
- **Status:** behoben — `q_arxiv` ruft die Query jetzt unverpackt ab. Standard-Query:
  `"hydrogen fuel cell" AND (aircraft OR aviation OR propulsion) OR ("hydrogen" AND "fuel cell" AND "electric propulsion")`
  → liefert u. a. „Hybrid Powertrain Optimization for Regional Aircraft
  Integrating Hydrogen Fuel Cells" (2025, arXiv 2509.23682) als erstem Treffer.
