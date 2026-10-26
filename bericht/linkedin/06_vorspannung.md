# LinkedIn 6 — Die Schwachstelle sitzt nicht in der Schraube

**Bilder:** `bilder/06_vorspannung.png` (Hauptbild), `bilder/06_handhabung.png`, `bilder/06_verformung.png`
**Länge:** ca. 1.700 Zeichen

---

Ein Brennstoffzellen-Stack ist ein Paket aus 250 Zellen, zusammengehalten von acht Zugstangen. Was
passiert damit im Flugzeug: bei Böen, in einem Luftloch, bei einer harten Landung?

Ich habe den ganzen Stack als FEM-Modell gerechnet. Ergebnis eins: Für die Membran sind diese Lasten
egal. Selbst eine Notlandung mit 9 g erzeugt in ihr nur gut 1 % ihrer Schubfestigkeit. Die Zellen haften
mit siebenfacher Sicherheit aneinander. Die Feuchte belastet die Membran rund hundertmal stärker.

Ergebnis zwei: Die Vorspannkraft ist kein fester Wert. Im Betrieb steigt sie um bis zu 19 %, vor allem
weil die Membranen quellen. 250 Zellen × 2,5 µm sind 0,6 mm, und die Stahlstangen geben kaum nach.

Ergebnis drei, und das war die eigentliche Frage: Die Schwachstelle ist nicht die Verschraubung. Die
Stangen sind zu 18 % ausgelastet. Schraubt man aber beide Endplatten fest an den Rumpf, kann der Stack
nicht mehr wachsen. Dann landen 18 kN im Rumpf, und die unteren Zugstangen verlieren 78 % ihrer Kraft.

Die Lösung ist alt und bewährt: Festlager vorn, Loslager hinten. Dazu Tellerfedern unter den Muttern,
damit Quellen und Setzen die Kraft weniger schwanken lassen.

Am verwundbarsten ist der Stack übrigens am Boden: Fällt er aus 30 cm auf harten Boden, wirken in ihm rund
200 g, sechsmal mehr, als die Zellen ohne Verrutschen aushalten. Ein Transportrahmen mit 30 mm Polsterweg
genügt. Und wer ihn mit 0,5 mm Lagefehler starr verschraubt, macht die unteren Zugstangen lose.

Und noch etwas fiel auf: Die Eigenfrequenzen des Stacks liegen bei 67 und 78 Hz, nahe an der
Blattfolgefrequenz eines Propellers. Schwingungen sind hier das größere Thema als Stöße.

#Wasserstoff #Brennstoffzelle #FEM #Luftfahrt #Konstruktion #Engineering
