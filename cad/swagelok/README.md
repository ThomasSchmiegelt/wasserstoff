# Originalteile Swagelok (optional)

Liegt hier eine `.stl`- oder `.obj`-Datei, setzt `bz_stack.py` dieses Teil an beide
H₂-Anschlüsse, statt der eigenen Klemmringverschraubung in Swagelok-Bauart.
Verwendet wird die erste Datei in alphabetischer Reihenfolge.

1. Auf https://cad.swagelok.com/ das Teil wählen, z.B. ein gerades Einschraubstück
   für Rohr-AD 12 mm, passend zum Gewinde des Ports. Download als **STL** (oder OBJ),
   Einheit **mm**. Für STEP ist hier kein Konverter installiert.
2. Datei in diesen Ordner legen.
3. `blender -b -P bz_stack.py -- --vorschau` ausführen und `render_h2_detail.png` ansehen.
4. Falls das Teil falsch liegt, oben im Skript anpassen:
   `ORIGINAL_DREHUNG` (Grad), `ORIGINAL_VERSATZ` (mm) und `ORIGINAL_SKALA`
   (1.0 = Datei in mm, 25.4 = Datei in Zoll).
   Erwartet wird: Achse des Teils = +z, Dichtfläche bei z = 0.

Das Material wird beim Import auf Edelstahl 316 gesetzt, weil STL keine Farben hat.
Die Lizenzbedingungen von Swagelok für CAD-Daten beachten, bevor Bilder weitergegeben werden.
