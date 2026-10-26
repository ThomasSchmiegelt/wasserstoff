# LinkedIn 5 — Was eine Berechnung am Entwurf ändert: alt gegen neu

**Bilder:** `bilder/05_zellplatte_alt_neu.png` (Hauptbild), `bilder/05_verbrauch_heisstag.png`, `bilder/05_system_v2.jpg`
**Länge:** ca. 1.500 Zeichen

---

Eine Berechnung ist erst etwas wert, wenn sie den Entwurf ändert. Deshalb habe ich aus meinem
Brennstoffzellen-Stack für ein Flugzeug eine zweite Variante gebaut und beide durch dieselbe Rechenkette
geschickt.

Was die erste Rechnung gezeigt hatte, und was sich daraufhin geändert hat:
→ Die unteren Luftkanäle bekamen halb so viel Luft wie die oberen. Neu: Luft diagonal durch die Zelle,
  Verteilerzone 25 statt 10 mm. Jetzt liegen alle Kanäle innerhalb von ±3 %.
→ Die Membran wurde an jedem Flugtag plastisch gedehnt. Neu: verstärkte 15-µm-Membran mit Rahmen. Sie
  verformt sich einmal und bleibt danach elastisch.
→ Hinter dem Verdichter hatte die Luft in 3.000 m Höhe 1 % relative Feuchte. Neu: ein Befeuchter, der das
  Wasser aus der Abluft zurückholt.
→ Für den Start am Heißtag hätte der Kühler 12 kW Lüfterleistung gebraucht. Neu: vierfache Stirnfläche,
  weniger als 1 kW.

Den Verbrauch habe ich mit zwei Surrogaten bestimmt, je eines pro Variante. Vorgegeben ist die Leistung,
die der Antrieb braucht; Verdichter, Kühlerlüfter und der Wasserstoff, der durch die Membran verloren geht,
zählen mit. Ergebnis über einen Flug von 147 Minuten: 2,1 % weniger H₂, am Heißtag 3,8 %. Dort schafft der
alte Stack die Startleistung gar nicht mehr, weil sein Lüfter 10 kW frisst. Bei Teillast unter 10 kW braucht
die neue Zelle dagegen 0,8 % mehr, denn die dünne Membran lässt mehr Wasserstoff durch.

Der Preis: 2,6 kg mehr Stack, dazu Befeuchter und ein großer Kühler, der irgendwo in den Rumpf muss. Und
die dünnere Membran lässt zwei Drittel mehr Wasserstoff durch.

Für ein Flugzeug ist das die eigentliche Abwägung: Haltbarkeit und Wirkungsgrad gegen Masse.

Privates Lernprojekt, offene Werkzeuge (Blender, FluidX3D, Python), Rechnungen und Irrwege dokumentiert.

#Wasserstoff #Brennstoffzelle #Luftfahrt #Engineering #Simulation #Leichtbau
