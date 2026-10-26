# LinkedIn 2 — Warum die Luft in der Zelle ungleich ankommt

**Video:** `../../sim/gas/video_verteilung.mp4` (Hauptmedium), alternativ `bilder/02_verteilung_varianten.png`
**Zweitbild:** `bilder/02_kanal_temperatur.png`
**Länge:** ca. 1.600 Zeichen

---

50 Kanäle, jeder 1 mm breit und 0,4 mm tief. Durch sie strömt die Luft über die Kathode einer
Brennstoffzelle. Bekommen alle gleich viel ab?

Ich habe die ganze Kathodenplatte einer Zelle mit FluidX3D gerechnet (Lattice Boltzmann auf der
Grafikkarte, 27 Millionen Zellen, 6 Minuten je Lauf).

Ergebnis für die Anordnung aus meinem CAD-Modell (Luft oben links rein, oben rechts raus):
→ die oberen Kanäle bekommen doppelt so viel Luft wie die unteren
→ im untersten Kanal liegt die Luftstöchiometrie bei 1,37 statt 2,0
→ dort fehlt bei Volllast Sauerstoff, und die Zelle altert örtlich schneller

Die Ursache ist unscheinbar: Die Verteilerzone vor den Kanälen ist nur 0,4 mm tief und 10 mm breit. Ihr
Strömungswiderstand ist so groß wie der der Kanäle, also nimmt die Luft den kürzesten Weg.

Zwei Änderungen:
• Auslass diagonal unten (Z-Anordnung): max/min 1,17
• dazu eine 25 mm breite Verteilerzone: max/min 1,06

Was nicht ging: die reale Reynoldszahl (291) auf der ganzen Platte. Bei 4 Gitterzellen Kanaltiefe wird
Lattice Boltzmann instabil. Deshalb habe ich eine Re-Leiter (10/20/27) gerechnet. Die Verteilung ändert
sich darin um weniger als 1 %. Einen einzelnen Kanal habe ich zusätzlich fein bei realer Re gerechnet:
Die Reibung trifft die Lehrbuchlösung auf 2,4 %, und die Luft hat nach 2 cm Stacktemperatur.

Privates Lernprojekt mit offenen Werkzeugen und zwei KI-Agenten. Die Irrwege sind offen dokumentiert.

#Wasserstoff #Brennstoffzelle #CFD #LatticeBoltzmann #FluidX3D #Luftfahrt
