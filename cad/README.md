# CAD — PEM-Brennstoffzellen-Stack (Blender)

Parametrisches Modell eines PEM-Stacks, erzeugt per Python-Skript in Blender 4.0.
Alle Dateien außer `bz_stack.py` werden vom Skript neu erzeugt.

| Datei | Inhalt |
|---|---|
| `bz_stack.py` | **Quelle** — alle Maße oben als Parameter |
| `blender_ansicht.py` | Startskript für die GUI: Viewport gerendert, Kameraansicht |
| `brennstoffzelle_stack.blend` | Blender-Datei (Sammlungen, Materialien, Zellen als Array-Modifier) |
| `brennstoffzelle_stack.glb` | glTF-Binär mit Materialien — für Viewer, Web, PowerPoint 3D |
| `brennstoffzelle_stack.stl` | Netz in mm — für CAD-Import, 3D-Druck (ohne Farben) |
| `render_gesamt.png` · `render_stack.png` · `render_explosion.png` · `render_h2_detail.png` | Renderings Stack |
| `render_system.png` · `render_system_rechts.png` | Renderings Stack mit Peripherie (BOP) |
| `render_kuehlkreis.png` · `render_stromseite.png` | Renderings Kühlkreis und Stromseite |
| `swagelok/` | optional: Originalteil (.stl/.obj) für die H₂-Anschlüsse |

```bash
blender -b -P bz_stack.py                 # Modell + Exporte (3 s)
blender -b -P bz_stack.py -- --vorschau   # + kleine Test-Renderings (20 s)
blender -b -P bz_stack.py -- --render     # + 8 Renderings 1600x1000 (CPU, 384 Samples, ~40 min)
blender -b -P bz_stack.py -- --render --nur=render_system   # nur ausgewählte Ansichten
blender brennstoffzelle_stack.blend       # in der GUI öffnen
blender -b -P bz_stack.py -- --variante=v2 --render   # optimierte Variante v2 -> v2/ (gleiche Dateinamen)
blender brennstoffzelle_stack.blend -P blender_ansicht.py   # GUI, direkt gerendert durch die Kamera
```
Gerendert wird mit Cycles auf der **CPU**, damit die Grafikkarte frei bleibt. Spiegelungen
kommen vom Blender-Studio-HDRI (`studio.exr`), die Kamera sieht einen neutralen dunklen Hintergrund.

## Variante v2 (optimierte Zelle, 26.10.2026)
Schalter `--variante=v2`, Ausgabe nach `v2/`. Ohne Schalter entsteht die Ausgangslage unverändert (geprüft).
Änderungen aus der Berechnung (`../sim/`, Bericht Kap. 09b, Befund B-BZ-013):
Z-Anordnung (Luftaustritt unten, H₂-Eintritt oben), Verteilerzone 25 statt 10 mm (Platte 410 statt 380 mm),
Subgasket-Rahmen in der Explosion, Plattenbefeuchter über dem Stack, Kühler 560×440 statt 280×220 mm mit 2 Lüftern.

## Auslegung

Annahme aus dem Bericht (Kap. 8): **50 kW, 180-V-Stack**.

| Größe | Wert | Herleitung |
|---|---|---|
| Zellen | 250 | 180 V / 0,72 V je Zelle |
| Strom | 278 A | 50 kW / 180 V |
| aktive Fläche | 280 cm² (280 × 100 mm) | 278 A / 1,0 A/cm² |
| Zellpitch | 1,3 mm | BPP 1,0 mm (metallisch) + MEA/Dichtung 0,3 mm |
| Zellplatte | 380 × 140 mm | aktive Fläche + Manifold-Zonen |
| Stack-Länge | ≈ 385 mm | 250 × 1,3 + 2 × (Endplatte 25 + PEEK 3 + Cu 2) |
| Ebene | dunkel (anthrazit) | nur für die Renderings, nicht im Export |

**Das sind Plausibilitätswerte für ein Anschauungsmodell, keine Konstruktion.**
Zellspannung, Stromdichte und Pitch sind typische Automotive-Werte und noch nicht
gegen ein Datenblatt geprüft.

## Aufbau (Sammlungen in Blender)

- **Zellen** — Bipolarplatte + MEA/Dichtung als *eine* Wiederholeinheit mit
  Array-Modifier (`Zellenzahl`). Die Zellzahl lässt sich in der GUI am Modifier ändern.
- **Endplatten_Spannsystem** — Endplatten aus **Aluminium-Druckguss** (Nass- und
  Trockenseite): Grundplatte 8 mm, Außenverrippung 17 mm (Rand 6 mm, Gitterrippen 4 mm),
  Augen um die Zugstangen, Anschlussdome an den Manifolds, Gussradien 1,5 mm, raue
  Gussoberfläche (nur im Rendering). Ohne Formschrägen. PEEK-Isolatoren, Kupfer-Stromabnehmer mit Fahne (+ vorne, − hinten),
  8 Zugstangen M10 mit Scheiben und Muttern.
- **Medienanschluesse** — auf der Nassseite, Gegenstrom-Anordnung.
  **H₂: Klemmringverschraubung in Swagelok-Bauart, Edelstahl 316**: gerades Einschraubstück
  mit Dichtring, Gehäuse SW 24, Überwurfmutter SW 22, Edelstahlrohr AD 12 × 1 mm.
  Die Maße sind angenähert, kein Original-CAD. Ein Originalteil von cad.swagelok.com
  lässt sich über `swagelok/` einsetzen (s. `swagelok/README.md`).
  Luft und Kühlung: schwarze Kunststoff-Stutzen (PA66-GF) mit Haltewulst für Schnellkupplungen.
  links Luft ein / Kühlung ein / H₂ aus, rechts Luft aus / Kühlung aus / H₂ ein.
  Medium als farbiger Markierungsring (frei gewählt): **Luft blau, Kühlmittel grün, H₂ gelb**.
  In der Endplatte: runder Dom und runde Bohrung zum Stutzen, innen eine flache
  eckige Tasche als Übergang zum rechteckigen Manifold der Zellen.
- **Peripherie_BOP** — vor der Nassseite, schematisch-plausibel (keine Auslegung):
  - Luft: Ansaugfilter → E-Turboverdichter (Spiralgehäuse, Motor mit Kühlrippen,
    HV-Stecker und -Kabel orange) → wassergekühlter Ladeluftkühler → Schlauch zu „Luft ein“.
  - Abluft: „Luft aus“ → Zyklon-Wasserabscheider (Konus, Kondensat-Ablassventil,
    Ablaufschlauch) → Abluftleitung mit Austrittsdüse (Luft + Wasserdampf).
  - H₂: Tankleitung → Absperr-Magnetventil → Druckregler mit Manometer → Ejektor →
    „H₂ ein“; „H₂ aus“ → Anoden-Wasserabscheider → Rezirkulation zum Ejektor;
    Purge-Ventil → Purgeleitung in die Abluft (Verdünnung).
  - Kühlkreis: „Kühlung aus“ → Kühler (Netz, Wasserkästen, Elektrolüfter mit Zarge) →
    E-Kühlmittelpumpe → „Kühlung ein“; Ausgleichsbehälter über dem Kühler mit Statikleitung,
    Ionentauscher im Bypass (Leitfähigkeit des Kühlmittels niedrig halten).
  - Stromseite: Kabelschuhe an den Cu-Fahnen (M10), HV-Kabel orange zum DC/DC-Wandler
    (Hochsetzsteller, Kühlrippen) auf Tragschienen über dem Stack, Ausgangskabel mit Steckern
    zum Umrichter, CVM-Platine (grün) auf der Zellenoberseite mit Kabelbaum.
  - Nicht modelliert: Befeuchter, Tank, Steuergerät, Antriebsumrichter, Batterie.
  - In `render_stack`, `render_explosion`, `render_h2_detail` und `render_gesamt` ausgeblendet,
    sichtbar in `render_system`, `render_system_rechts`, `render_kuehlkreis`, `render_stromseite`.
- **Explosion_Einzelzelle** — eine Zelle auseinandergezogen, neben dem Stack:
  BPP (Flowfield beidseitig, 50 Kanäle 1 × 0,4 mm, Verteilerzonen) · Dichtung ·
  GDL · CCM (Nafion-Membran + Pt/C-Katalysator beidseitig) · GDL · Dichtung · BPP.
  Dicken entsprechen ungefähr der Realität, also sehr dünn.

## Grenzen

- Keine Kühlkanäle in der BPP, keine Dichtungssicken, kein Zellspannungsabgriff (CVM).
- Das STL ist ein Dreiecksnetz. Für echtes CAD (STEP, parametrisch) bräuchte es
  FreeCAD/CadQuery; beide sind hier nicht installiert.
