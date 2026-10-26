# LinkedIn 1 — Die Membran, die jeden Flugtag fließt

**Bilder:** `bilder/01_membran_querschnitt.png` (Hauptbild), `bilder/01_membran_draufsicht.png`
**Länge:** ca. 1.700 Zeichen

---

25 Mikrometer. So dick ist die Membran in einer Wasserstoff-Brennstoffzelle, ein Drittel eines Haares.
Ich habe nachgerechnet, ob sie das Leben in einem Flugzeug aushält.

Die Membran sitzt zwischen zwei Gasdiffusionslagen und wird von den Stegen der Bipolarplatten
festgeklemmt. Im Betrieb nimmt sie Wasser auf, sonst leitet sie keine Protonen. Dabei quillt sie in der
Ebene um rund 10 %. Sie darf aber nicht wachsen, sie ist eingespannt.

Ergebnis der FEM-Rechnung (Querschnitt durch Steg und Kanal, ebener Dehnungszustand):
→ etwa 12 MPa Druckspannung in der Membran
→ die Fließgrenze nass bei 80 °C liegt bei etwa 3 MPa
→ die Membran fließt, sie verformt sich bleibend

Kritisch wird es erst danach. Nach der Landung kühlt der Stack ab und trocknet. Die vorher gestauchte
Membran kommt unter Zug, und zwar genau bis zur Fließgrenze. Das passiert jeden Flugtag. Es ist der
bekannte Weg zu Rissen, Wasserstoff-Durchtritt und dem Ende des Stacks.

Was hilft:
• eine ePTFE-verstärkte, dünnere Membran: Sie quillt in der Ebene nur etwa ein Drittel so stark und
  bleibt nach dem ersten Zyklus elastisch
• den Feuchtehub begrenzen: Eintrittsfeuchte regeln, beim Abstellen kontrolliert trocknen

Zur Einordnung: Die Werkstoffwerte sind Literatur-Richtwerte, keine Datenblattwerte. Das eigene
FEM-Programm habe ich mit ElmerFEM gegengerechnet, die Abweichung liegt bei 6 %. Dafür musste ich drei
Eigenheiten von Elmer finden, unter anderem fehlt im 2D-Modell die Wärmedehnung in Dickenrichtung.

Ein privates Lernprojekt, gerechnet mit offenen Werkzeugen und zwei KI-Agenten (Claude Code und PI lokal).
Hinweise von Leuten, die Membranen wirklich kennen, sind sehr willkommen.

#Wasserstoff #Brennstoffzelle #FEM #Luftfahrt #Engineering #KI
