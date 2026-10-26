# Wasserstoff: PEM-Brennstoffzellen-Stack für ein Flugzeug

Berechnung und Analyse eines 50-kW-PEM-Brennstoffzellen-Stacks für ein Kleinflugzeug.
Die Arbeit reicht von der Recherche bis zum Bericht. Durchgeführt wurde sie mit KI-Agenten:
Claude Code als Hauptagent, PI mit lokalem Sprachmodell zur Gegenkontrolle, Hermes für Recherche und Bericht.
Die KI rechnet dabei nicht selbst. Sie schreibt den Code, der rechnet, startet ihn und dokumentiert jeden Schritt.

![Stack, Explosionsdarstellung](bericht/abbildungen/bz_stack_explosion.jpg)

> **Status:** Vorauslegung und Variantenvergleich, kein Festigkeitsnachweis.
> Die Werkstoffwerte stammen aus der Literatur, nicht aus Datenblättern. Die Modelle sind 2D bzw. ein Einzelkanal.

## Der Stack

| Größe | Wert |
|---|---|
| Leistung | 50 kW elektrisch |
| Zellen | 250, je 280 cm² aktive Fläche |
| Luftkanäle | 50 je Zelle, 1 × 0,4 mm |
| Membran | 25 µm (NR-211), in v2 PTFE-verstärkt |
| Verspannung | 8 Zugstangen M10, Stack rund 33 kg |

## Ablauf

1. **Recherche:** Literatur, Patente und Normen (`forschung/`). Daraus entstanden die Grundlagenkapitel des Berichts.
2. **CAD-Modell in Blender:** parametrisch, zunächst um die Konstruktion zu verstehen (`cad/`).
3. **Erste Berechnung:** Betriebspunkt, Membran, Gasverteilung und Ersatzmodell für den Flugbetrieb.
4. **Modell anpassen:** Modellfehler korrigiert, daraus die optimierte Variante v2.
5. **Zweite Berechnung mit Optimierung:** alt gegen neu, Stackmechanik, Verbrauch über die Mission.
6. **Bericht und Vortrag:** `bericht/`.

## Kernergebnisse

| Thema | Ergebnis | Befund |
|---|---|---|
| Membran | NR-211 fließt bei behinderter Quelldehnung (Ausnutzung ≈ 3,5). Verstärkte Membran: Einspielen (Shakedown). Gegenrechnung mit ElmerFEM: +6 % | B-BZ-006, 007, 010 |
| Gasverteilung (FluidX3D) | Ungleichverteilung max/min: U-Anordnung 2,15 → Z 1,17 → Z + 25-mm-Zone 1,07. Einzelkanal Re 291: Luft nach 21 mm auf 95 % Stacktemperatur | B-BZ-004, 005 |
| Ersatzmodell Flugbetrieb | Gaußprozess über Leistung, Höhe, Temperatur, Feuchte → H₂, Abwärme, Kühlluft, Membran | B-BZ-008 |
| Fluglasten (CS-23) | für die Membran unkritisch. Eigenfrequenzen 67/78 Hz liegen nahe der Propelleranregung | B-BZ-011 |
| Vorspannung unter Temperatur/Feuchte | +19 % im Flug, −3 % kalt. Fest-feste Lagerung leitet 18 kN in den Rumpf → Fest-/Loslager, Tellerfedern | B-BZ-012 |
| Variante v2 gegen v1 | Nettoleistung +2,7 %, Kühlerlüfter 12,3 → 0,8 kW | B-BZ-013 |
| Montage, Transport, Einbau | Fallstoß aus 30 cm ≈ 200 g, Einbau-Lagefehler 0,5 mm → Stangen lose. Polster ≥ 30 mm | B-BZ-014 |
| Verbrauch über die Mission (zwei Surrogate) | H₂ −2,1 % (ISA), −3,8 % (Heißtag). v1 hat beim Heißtag-Start 4,7 kW Defizit | B-BZ-015 |

Details mit Messwert und Fundstelle stehen in [`BEFUNDE.md`](BEFUNDE.md), der Bericht ist [`bericht/bericht.pdf`](bericht/bericht.pdf).

## Aufbau

| Ordner/Datei | Inhalt |
|---|---|
| `bericht/` | LaTeX-Bericht, kapitelweise (`kapitel/`, `build.sh`, Anleitung `ANLEITUNG.md`). Kapitel 09a–09c: Berechnung, alt gegen neu, Lessons Learned |
| `bericht/vortrag/` | Quellen des Firmenvortrags „Anwendung von KI an einem Beispiel“ (31 Folien mit Sprechernotizen) |
| `bericht/linkedin/` | Artikelentwürfe |
| `cad/` | parametrisches Blender-Modell `bz_stack.py`, Varianten v1 und `v2/`, Renderings, Exporte (`.blend`, `.glb`, `.stl`) |
| `sim/betriebspunkt/` | 0D-Betriebspunkt: Polarisation, ISA-Atmosphäre, Luftkette mit Verdichter |
| `sim/membran/` | 2D-FEM der Membran (eigener Löser), Gegenrechnung mit ElmerFEM (`elmer/`) |
| `sim/gas/` | FluidX3D-Läufe: ganze Platte (Re-Leiter) und Einzelkanal thermisch, Video |
| `sim/surrogat/` | Vollmodell und GP-Ersatzmodelle je Variante, Flugmission, Verbrauch |
| `sim/stack_mechanik/` | 2D-Stack-FEM: Fluglasten, Vorspannung, Montage/Transport/Einbau, Fallstoß |
| `sim/vergleich/` | Vergleich v1 gegen v2 über die ganze Rechenkette |
| `sim/pi/` | Aufträge und Prüfberichte des lokalen Agenten PI |
| `forschung/` | Recherche-Werkzeug `research_stack.py`, Literatur- und Patentlisten |
| `entwurf/`, `rechen/` | ältere Entwürfe, Sizing-Skripte (Speicher, Axialflussmaschine) |

### Dokumentation des Laufs

| Datei | vergleichbar mit … |
|---|---|
| [`sim/LAUFPROTOKOLL.md`](sim/LAUFPROTOKOLL.md) | Versuchsprotokoll: jeder Schritt, Irrwege eingeschlossen |
| [`BEFUNDE.md`](BEFUNDE.md) | Prüfbericht: Beobachtung · Messung · Fundstelle · Status |
| [`LESSONS_LEARNED.md`](LESSONS_LEARNED.md) | 8D-Report light: Fehler, Ursache, Maßnahme |
| [`ERINNERUNGEN.md`](ERINNERUNGEN.md) | Schichtübergabe: Stand, offene Punkte, nächste Schritte |

Die Agenten haben kein Gedächtnis über eine Sitzung hinaus. Was sie sich merken sollen, steht in diesen Dateien.

## Nachrechnen

Voraussetzungen: Python 3.12 mit `numpy`, `scipy`, `scikit-learn`, `matplotlib`. Für die einzelnen Teile zusätzlich
Blender (CAD), ElmerFEM (Gegenrechnung), FluidX3D mit OpenCL-GPU (Strömung) und LaTeX (Bericht).

```bash
python3 -m venv .venv && .venv/bin/pip install numpy scipy scikit-learn matplotlib

# CAD (Blender, ohne Oberfläche)
cd cad && blender -b -P bz_stack.py                      # Variante v1
blender -b -P bz_stack.py -- --variante=v2 --vorschau    # Variante v2

# Berechnung
python3 sim/betriebspunkt/betriebspunkt.py
python3 sim/membran/membran_fem.py --membran nr211 --fall fl100
python3 sim/stack_mechanik/stack_fem.py
python3 sim/vergleich/vergleich_alt_neu.py
python3 sim/surrogat/surrogat.py doe --n 300              # Stichproben aus dem Vollmodell
python3 sim/surrogat/surrogat.py trainiere
python3 sim/surrogat/surrogat.py verbrauch                # Verbrauch alt gegen neu, ISA
python3 sim/gas/lauf_fluidx3d.py <fall>                   # Fälle in sim/gas/faelle/

# Bericht
cd bericht && ./build.sh alle
```

Die rohen FluidX3D-Feldausgaben (`*.bin`, rund 1,2 GB) sind nicht im Repository. Sie entstehen mit `lauf_fluidx3d.py` neu.
Ausgewertete Bilder, Kennwerte und Logs sind enthalten.

## Konventionen

- **Sprache:** Deutsch, Fachbegriffe und Kennwerte gegebenenfalls englisch.
- **Befund statt Stille:** Mängel und Modellgrenzen kommen in `BEFUNDE.md`, statt still umgangen zu werden.
- **Messung schlägt Schätzung:** Zahlen mit Fundstelle, Annahmen gekennzeichnet.
- **Handrechnung zu jeder FE-Zahl**, zweiter Löser wo möglich.
- **Irrwege werden markiert, nicht gelöscht.**

## Lizenzen

Die Kopien von FluidX3D unter `sim/gas/fluidx3d*/` unterliegen der Lizenz von FluidX3D (Dr. Moritz Lehmann: Nutzung für öffentliche Forschung, Lehre und privat; siehe `LICENSE.md` dort). Die Kopien sind verändert.
Privates Repository, alle Rechte vorbehalten.
