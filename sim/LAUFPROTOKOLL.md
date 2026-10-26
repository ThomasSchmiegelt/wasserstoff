# Laufprotokoll — Stack-Berechnung PEM-Brennstoffzelle (Flugzeug)

Start 26.10.2026, Claude Code (Chef, Programmierung) + PI (lokal, qwen-gross über Ollama: Prüfung, Aufsicht).
Neueste Einträge unten. Befunde: `BEFUNDE.md` B-BZ-004 … 008. Skills: `cae/brennstoffzelle-sim`, `cae/fluidx3d-lbm`.

## Auftrag
Brennstoffzelle berechnen und analysieren: **Festigkeit der Membran**, **Temperatur des Luftgemisches**,
**Verteilung des Gasgemisches** (FluidX3D). Modell liegt vor (`cad/bz_stack.py`, 50 kW, 250 Zellen).
Nachgeschoben: Surrogat mit Leistung, H₂-Verbrauch, Flughöhe, Temperatur, Abwärme, Membranfestigkeit;
Bilder/Videos; Bericht; LinkedIn-Artikel. Einsatz: **Flugzeug**.

## Werkzeuge (vorhanden auf dem Rechner)
Python 3.12 (Projekt-`.venv`, + scikit-learn 1.9.1 nachinstalliert), ElmerFEM 26.2, gmsh (fusion-`.venv`),
FluidX3D (Quelle `~/ai-workspace/FluidX3D` git 9f3a995, Projektkopien `sim/gas/fluidx3d`, `sim/gas/fluidx3d_kanal`),
RTX 3090 24 GB, 8 Kerne, 31 GB RAM, ParaView, Blender 4.0, ffmpeg, PI (`~/.local/bin/pi`).

## Ablauf

| Zeit | Schritt | Ergebnis |
|---|---|---|
| 09:00 | Sichtung Projekt, Fusions-Vorlage, Skills, FluidX3D-Kopie des cae_orchestrators | eigene Kopie angelegt statt `~/fluidx3d_cae` |
| 09:05 | `betriebspunkt.py`: Polarisation (Tafel+Ohm+Transport) auf 0,72 V @ 1 A/cm² kalibriert, Luftkette ISA | FL100: 50,4 kW, H₂ 2,63 kg/h, Verdichter 151 °C/8,5 kW, Abwärme 37 kW, Kanal Re 291, Austritt r.F. 1,11 |
| 09:08 | FluidX3D Platte, reale Re, u_lbm 0,02 | **divergiert** (τ = 0,5012, Druckstoß) |
| 09:09 | + Druckrampe, TRT vs. SUBGRID | beide **divergieren** → reale Re auf 0,1-mm-Gitter nicht machbar (B-BZ-005) |
| 09:11 | Umstellung: Re-Leiter bei festem Δρ ≈ 4 % | A_re10 konvergiert in 6 min: fRe 63,3 (−3 %), **max/min 2,15** |
| 09:18 | Befund: `TYPE_S\|TYPE_T` adiabat (Luft bleibt 70 °C); Δp-Skalierung viskos statt Euler | korrigiert |
| 09:19 | Warteschlange B_re10, A/B_re27, C_re10, A/B_re60 | B_re10: **max/min 1,17** |
| 09:20 | Membran-FEM (eigener orthotroper Q4-Löser, 10 s) | NR-211 nass σ_vM 11,2 MPa > σ_F 3,2 → fließt |
| 09:24 | Flugtag-Zyklus (nass → trocken → Hangar) | NR-211 Restzug 8,6 MPa = σ_F; verstärkt 9,1/17,2 → Shakedown |
| 09:25 | Elmer-Gegenrechnung 1. Versuch | 0 MPa → Randlinien nicht erkannt (gmsh-Toleranz) |
| 09:27 | 2. Versuch | −47 % → Test: Elmer 2D ohne z-Wärmedehnung (B-BZ-007) |
| 09:29 | 3. Versuch | Netz durch `Displace Mesh` verschoben → Knotenfilter falsch |
| 09:30 | 4. Versuch (α′ = α(1+ν), GeometryIds, Displace Mesh aus) | **+6 %** gegen eigenes FEM ✓ |
| 09:26 | A/B_re27 **divergiert**: Regler schob Δρ vor viskoser Einschwingzeit hoch | Regler aus, fester Druckrand; Re 60 gestrichen, Re 20 neu |
| 09:31 | Einzelkanal real-Re, 25 µm | NaN: ρ=1 an Ein- und Auslass → Vordruck ergänzt; weiter NaN (τ 0,512 an Einlassecke) |
| 09:35 | Einzelkanal 12,5 µm (τ 0,524), 7 M Zellen, 2 min | fRe 67,1 (+2,4 %), Nu 4,2, Luftgemisch nach 21 mm auf 95 % |
| 09:33 | PI-Auftrag Plausibilitätsprüfung (`sim/pi/auftrag_plausibilitaet.md`) | läuft im Hintergrund |
| 09:34 | Surrogat: Vollmodell (4,5 s/Punkt), LHS 300, 6 Prozesse | User: Abwärme ergänzen → Q_gesamt, Kühlluftbedarf; DOE neu gestartet |
| 09:40 | C_re10 (Z + 25-mm-Zone) | **max/min 1,07**, λ_min 1,95 |
| 09:42 | Skills, Befunde, Erinnerungen, Hermes-/Claude-Memory | angelegt |
| 09:45 | Video-Ausgabe in FluidX3D-Vorlage (`snap`) | video_A / video_B in der Warteschlange |
| 09:50 | Re-Leiter fertig: A 2,15/2,16/2,17 (Re 10/20/27), B 1,17, C 1,07/1,06 | Verteilung Re-unabhängig (< 1 %), Δp 5,6–6,9 kPa |
| 09:55 | Surrogat: DOE 300/300, GP-Training, 5-fach-Kreuzvalidierung | R² ≈ 1,0 außer `membran_restzug` 0,667 (Knick an Fließgrenze) |
| 09:58 | Mission ISA / Heißtag, Kennfelder | 147 min, 3,78 kg H₂; Kühlluft Start 1,23 vs. 2,06 kg/s |
| 10:00 | Berichtskapitel 09a (7 Seiten), LinkedIn-Entwürfe 1–4 | `./build.sh 09a` ok |
| 10:06 | PI-Prüfung: **Timeout nach 30 min ohne Ergebnis** (GPU parallel durch FluidX3D belegt) | Neustart mit 60 min nach Ende der Warteschlange |
| 10:10 | User: Membranbild unverständlich („Draufsicht? Einspannung?“) | `membran_ansicht.py`: Querschnitt A–A erklärt + echte Draufsicht mit Dichtungseinspannung |
| 10:20 | Video `sim/gas/video_verteilung.mp4` (A über B, 60 Bilder) | gezeigt |
| 10:07–10:26 | PI 2. Versuch (langer Auftrag, GPU frei) | **Abbruch an Ausgabegrenze 16k Tokens**, nur Denkteil; darin E_rev-Hinweis (Konvention, ohne Wirkung, B-BZ-009) |
| 10:27–10:31 | PI 3. Versuch: kurzer Rechenauftrag, `--thinking off` | `sim/pi/pruefbericht.md`: Hauptgrößen < 0,2 %; Verdichter −12 % = fehlende Eingaben im Auftrag; Membran-Urteil von PI falsch → `pruefbericht_bewertung.md` |
| 10:10 | `bericht/build.sh alle` | bericht.pdf 55 S. mit Kapitel 09a |
| 10:45 | User: „Spannung an der gestrichelten Linie am höchsten?“ → **Modellfehler**: Dichtungsstreifen quoll mit | v2: Streifen trocken, Netz 0,5 mm, Schnittbild über die Kante; Sprung σx −10 → −4 MPa, Maximum in den nassen Ecken (B-BZ-010) |
| 11:00 | User: „Temperaturdifferenz links→rechts?“ | Nein, fast nur Feuchte: Quelldehnung 0 → 9,7 %, Wärmedehnung 0,55 → 0,68 % (70 → 80 °C); dazu sinkt σ_F 4,8 → 3,2 MPa. In Bericht ergänzt |
| 11:05 | User: mehr Kontext zur Flugmission im Bericht | `surrogat.py missionsbild` → `mission_vergleich.png` (ISA/Heißtag, Teilbilder a–e); Abschnitt „Beispiel-Flugmission“ mit Annahmen, Phasentabelle, Erklärung je Teilbild |
| 11:15 | User: Variante mit den Erkenntnissen, alt gegen neu | `cad/bz_stack.py --variante=v2` (Z, 25-mm-Zone, Subgasket, Befeuchter, Kühler ×4); v1 byte-gleich geprüft; Renderings `cad/v2/` im Hintergrund |
| 11:35 | `sim/vergleich/vergleich_alt_neu.py` | 1. Lauf U = 0,626 V → `kalibriere_i0()` fehlte; Kanalreihenfolge im Bild vertauscht → korrigiert. Netto +2,7 %, Kühler-Lüfter 12,3 → 0,8 kW (B-BZ-013) |
| 11:40 | User: Luftlöcher, harte Landungen im FEM | `sim/stack_mechanik/stack_fem.py` (2D, orthotroper Zellblock, Stangen, 7 Lastfälle); Irrwege: Vorspannung über Lager, Eckenschub, verklebte Endplatte → zweistufige Montage, Fest-/Loslager, Gleitschicht (B-BZ-011) |
| 11:50 | User: Vorspannung unter Temperatur, Gehäuse | 6 thermisch-hygrische Zustände; +19 % Flug, −3 % kalt; fest-fest 18 kN in den Rumpf (B-BZ-012) |
| 12:00 | Bericht 09a (Fluglasten, Vorspannung), 09b alt gegen neu, 09c Lessons Learned, `LESSONS_LEARNED.md` | `./build.sh alle` |
| 12:15 | User: Surrogat alt gegen neu, Verbrauch | Vollmodell `--variante`, Durchtritt-H₂; DOE 2×300 parallel (6 min), Training R² > 0,99; `surrogat.py verbrauch`: −2,1 % ISA, −3,8 % Heißtag, alt 4,7 kW Defizit beim Start (B-BZ-015). Irrweg: Warteschleife `pgrep -f` fand sich selbst |
| 12:25 | User: Montage, Transport, Einbau | `stack_fem.py` MONTAGE/HANDHABUNG/zulässige g/Fallstoß/Einbau-Lagefehler; Fallstoß zuerst gegen Dichtung bewertet → für kurze Stöße Rutschen maßgebend (B-BZ-014) |
| 12:38 | Bericht 09a (Montage/Transport/Einbau), 09b (Verbrauch Surrogate) | `./build.sh alle` 75 S. |
| 13:50 | User: statt LinkedIn Firmenvortrag „Anwendung von KI an einem Beispiel“ (45 min + Fragen, Zielgruppe Techniker/Ingenieure Mechanik) | Slides-Artifact https://claude.ai/artifact/MsLuhUusjW4Dqtn1WFwVpT (privat, Freigabe über Share): 31 Folien, 4 Teile (Einführung/Recherche, Beispiel inkl. Optimierungsschleife und Surrogat als Kennfeld, Arbeiten mit KI inkl. Prompt-Beispiele/Irrwege/PI/Absicherung/Gedächtnis, Grenzen/Einstieg/Fazit/Fragen), Sprechernotizen deutsch. Quellen gesichert in `bericht/vortrag/project/` (deck.json + slides/*.html). Offen: [Datum] auf Titelfolie, Symbole Folie 26–28 sichten |
| – | User: Zeitangaben raus, „KI schreibt Code, der rechnet“, PI erklären, Ablauf Recherche → Dokumente → offene Fragen → Blender → 1. Berechnung → Anpassung → 2. Berechnung mit Optimierung → Bericht, KI als Schnittstelle Mensch ↔ Werkzeuge, Gedächtnis = Dateien auf dem Rechner | 18 Folien überarbeitet (Ablauf und PI neu), Artifact Version 10, Quellen `bericht/vortrag/project/` |

## Irrwege, kurz
1. Reale Re auf der ganzen Platte → LBM-Grenze (τ, Kompressibilität bei L/D = 490). Lösung: Re-Leiter + Einzelkanal.
2. Temperaturrand an Festkörpern wirkt nicht → wandnahe Fluidlage als Temperaturrand.
3. Druckregler zu ungeduldig → Divergenz. Fester Druckrand ist auch physikalisch richtig (Manifolddruck).
4. Elmer: drei Fehlerquellen nacheinander (Randerkennung, z-Wärmedehnung, verschobenes Netz).
5. `pkill -f` mit Suchtext im eigenen Befehl beendet die eigene Shell.
6. PI (lokales LLM) und FluidX3D teilen sich die GPU → PI zu langsam, Timeout. PI erst bei freier GPU starten.
7. Membran-Querschnittsbild ohne Einordnung missverständlich → immer Schnittlage in Draufsicht mitzeigen.
8. Vergleichsskript ohne `kalibriere_i0()` → falsche Zellspannung. Modulzustand vor Nutzung setzen.
9. Stack-FEM: Vorspannung muss statisch bestimmt aufgebracht werden, sonst trägt der Rumpf mit.
10. Fest-feste Lagerung und verklebte Endplatte erzeugen Scheinspannungen → Fest-/Loslager, Gleitschicht.
Mehr: `../LESSONS_LEARNED.md`.
11. Warte-Schleife `while pgrep -f "surrogat.py doe"` findet ihre eigene Kommandozeile → läuft ewig. PIDs merken oder `pgrep -f "[s]urrogat.py doe"`.
12. Bewertungskriterium passend zur Lastdauer wählen: Dichtpressung für Dauer-/Betriebslasten, Rutschen für ms-Stöße.
