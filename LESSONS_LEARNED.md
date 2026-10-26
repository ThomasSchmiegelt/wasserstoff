# Lessons Learned — Berechnung BZ-Stack für den Flugbetrieb (26.10.2026)

Ein Arbeitstag, ein Stack, zwei Agenten (Claude Code rechnet, PI prüft). Hier steht, was beim nächsten
Mal anders oder genauso laufen soll. Details zu jedem Punkt: `sim/LAUFPROTOKOLL.md`, `BEFUNDE.md`
(B-BZ-004 … B-BZ-013), Bericht Abschnitt 09c.

## 1. Fachlich

| # | Lehre | Woher |
|---|---|---|
| F1 | **Die Membran stirbt an Feuchte, nicht an Last.** Quellung behindert → 3,5-fache Fließgrenze. Fluglasten (Böe, Luftloch, harte Landung) erreichen ≤ 1,2 % der Schub-Fließgrenze. Lasten nicht überschätzen, Feuchtezyklen ernst nehmen. | B-BZ-006, B-BZ-011 |
| F2 | **Bei Eigendehnung liegt das Maximum nicht an der Einspannung.** Die Spannung folgt der behinderten Dehnung (nasse Ecken), nicht dem Biegebalken-Bild. | B-BZ-010 (User-Frage) |
| F3 | **Der Manifold entscheidet die Verteilung.** Eine 0,4 mm tiefe 10-mm-Verteilerzone hat so viel Widerstand wie die Kanäle → U-Anordnung 2,17:1. Z-Anordnung + 25-mm-Zone → 1,06:1. | B-BZ-004 |
| F4 | **Der Kühler wird am Heißtag beim Start ausgelegt**, nicht im Reiseflug. Ausgangskühler hätte 12 kW Lüfterleistung gebraucht. | Mission, Vergleich |
| F5 | **Die Vorspannung schwankt mehr durch Quellen als durch Wärme** (¾ zu ¼). +19 % im Flug, −3 % kalt/trocken, dazu 15 % Setzen. | B-BZ-012 |
| F6 | **Schwachstelle Gehäuse = fest-feste Lagerung.** Beide Füße fest → 18 kN in den Rumpf, untere Stangen auf 22 %. Fest-/Loslager + Tellerfedern. | B-BZ-012 |
| F7 | **Resonanz statt Stoß.** Stack-Eigenfrequenzen 67/78 Hz liegen nahe der Propeller-Blattfolge (~100 Hz). Stöße (50–200 ms) wirken quasistatisch (DLF ≤ 1,13). | B-BZ-011 |
| F9 | **Der Stack ist am Boden verwundbarer als in der Luft.** Harter Stoß beim Absetzen (~200 g aus 30 cm) und starres Verschrauben mit 0,5 mm Lagefehler (51 kN, Stangen lose) sind kritischer als jede Fluglast. | B-BZ-014 |
| F10 | **Verbrauch fair vergleichen = Antriebsleistung vorgeben**, nicht Stackleistung. Dann zählen Verdichter, Lüfter und Durchtritt mit: v2 −2 bis −4 %, bei Teillast +0,8 %. | B-BZ-015 |
| F8 | **Optimieren kostet Masse.** v2: +2,6 kg Stack, Befeuchter, 4-facher Kühler, +67 % H₂-Durchtritt. Gewinn: +2,7 % netto, haltbare Membran, kein O₂-Mangel. | B-BZ-013 |

## 2. Modellbildung — Fehler, die passiert sind

| # | Fehler | Wie gefunden | Lehre |
|---|---|---|---|
| M1 | Dichtungsstreifen quoll in der Membran-Draufsicht mit → keine Einspannung sichtbar | **User-Frage** („gestrichelte Linie?“) | Randzonen bekommen ihren eigenen Zustand (Montage). Bilder immer mit Schnittlage und Einspannung zeigen. |
| M2 | Kanalreihenfolge im Balkendiagramm vertauscht (Kanal 0 oben statt unten) | eigener Abgleich Bild ↔ JSON | Indexkonvention einmal festlegen (Kanal 0 = unten) und in jede Achsenbeschriftung schreiben. |
| M3 | Vergleichsskript: Zellspannung 0,626 statt 0,72 V | Plausibilität (Kalibrierpunkt bekannt) | `kalibriere_i0()` ist Zustand im Modul — vor jeder Nutzung aufrufen. Bekannte Kalibrierpunkte als Assert. |
| M4 | Stack-FEM: Vorspannung zum Teil vom Rumpf getragen | Stangenkräfte ungleich, Handrechnung | Montage zweistufig: erst statisch bestimmt verspannen, dann einbauen. |
| M5 | Vorspann-Schub in den Ecken (0,2 MPa) dominierte die Rutschprüfung | Wert passte nicht zu τ = mg/2A | Eckensingularitäten aus Bewertungsgrößen herausrechnen (nur Fluglastanteil). |
| M6 | Endplatte fest mit Zellen verklebt (Interface ohne Gleiten) → künstliche Spannungen, asymmetrische Stangen | Bild sah „falsch“ aus | Kontakt/Gleitschicht modellieren, Lagerung als Punkt (Fest-/Los) statt Linie. |
| M8 | Fallstoß zuerst gegen Dichtpressung bewertet | Überlegung zur Lastdauer | Kriterium zur Lastdauer passend wählen (ms-Stoß: Rutschen). |
| M7 | Hartcodierte Titel („−12 MPa“) in Bildern | Bild passte nicht zum neuen Lauf | Zahlen in Titeln immer aus dem Ergebnis formatieren. |

## 3. Werkzeuge

| # | Werkzeug | Lehre |
|---|---|---|
| W1 | FluidX3D | Reale Re (291) auf 0,1-mm-Gitter instabil → Re-Leiter (10/20/27) + feiner Einzelkanal. `TYPE_S\|TYPE_T` an Festkörpern ist adiabat → Fluidlage als Temperaturrand. Druckregler mit Geduld oder fester Druckrand. Eigene Kopie, nie `~/fluidx3d_cae`. |
| W2 | ElmerFEM | 2D-Plane-Strain ohne z-Wärmedehnung (α′ = α(1+ν)), `Displace Mesh = False`, Ränder per GeometryIds statt Toleranz. Danach +6 % gegen eigenes FEM. |
| W3 | PI (lokales LLM) | Nur bei freier GPU. Kurzer, rechnender Auftrag mit allen Eingaben, `--thinking off`. Rechnet gut nach (< 0,2 %), bewertet schlecht (Membranurteil falsch). Ergebnisse von PI immer gegenlesen. |
| W4 | Blender | Varianten über Schalter (`--variante=v2`) im selben Skript, Ausgabe in Unterordner; v1 vorher byte-gleich prüfen. Rendern (384 Samples, CPU) dauert ~7 min je Ansicht → im Hintergrund, Vorschau zuerst. |
| W5 | Shell | `pkill -f`/`pgrep -f` mit Suchtext treffen die eigene Shell (zweimal passiert: Abbruch und Endlos-Warten). Muster `[s]uchtext` nutzen. |
| W6 | LaTeX | Unicode-Minus in Tabellen → `$-12$`. Kapitelweise bauen, am Ende `./build.sh alle`. |

## 4. Arbeitsweise

1. **Handrechnung vor jedem FEM-Ergebnis.** τ = mg/2A, Schubbalken-Eigenfrequenz, Reihenschaltung der
   Federraten — jede hat einen Modellfehler gefunden oder ausgeschlossen.
2. **Die Fragen des Users sind die beste Prüfung.** Den folgenreichsten Modellfehler (M1) hat eine
   Frage aufgedeckt, die „nur“ das Bild verstehen wollte; eine zweite („Temperaturdifferenz links→rechts?“)
   hat gezeigt, dass im Bericht die Erklärung fehlte. Bilder, die man nicht erklären kann, sind verdächtig.
3. **Zwei unabhängige Lösungen** (eigenes FEM ↔ Elmer, FluidX3D ↔ Analytik fRe) schaffen mehr Vertrauen
   als ein feineres Netz.
4. **Irrwege protokollieren, sofort.** Das Laufprotokoll mit Uhrzeit war die Grundlage für Bericht,
   LinkedIn und diese Liste.
5. **Varianten im selben Werkzeug, durch dieselbe Rechenkette.** Nur so ist „alt gegen neu“ fair.
6. **Annahmen sichtbar lassen.** CS-23-Lastvielfache, Setzbetrag, Werkstoffwerte sind Richtwerte und als
   `\offen{}` im Bericht markiert.

## 5. Beim nächsten Mal

- Kantenmodell Subgasket (Dickenstufe, 3D) für die Membran.
- Tellerfedersäule im FEM statt Abschätzung.
- Schwingungsanalyse mit Propelleranregung, elastische Lagerung.
- Befeuchter und Kühlerintegration rechnen (Masse, Vereisung).
- PI für Gegenrechnungen fest einplanen, aber erst nach den GPU-Läufen.
