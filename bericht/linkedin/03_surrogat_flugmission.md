# LinkedIn 3 — Ein Stack, eine Flugmission, 3,78 kg Wasserstoff

**Bilder:** `bilder/03_mission_vergleich.png` (Hauptbild, ISA gestrichelt / Heißtag durchgezogen), `bilder/03_kennfelder.png`
**Länge:** ca. 1.500 Zeichen

---

Wie viel Wasserstoff braucht ein 50-kW-Brennstoffzellenstack für einen Flug, und wie viel Wärme muss
dabei weg?

Ein Rechenpunkt meines Modells (Betriebspunkt, Membran-FEM, Luftverteilung aus der Strömungsrechnung)
dauert 4,5 Sekunden. Für eine Mission oder eine Optimierung ist das zu langsam. Deshalb habe ich ein
Surrogat trainiert, einen Gauß-Prozess über 300 Rechenpunkte:

Eingänge: Leistung, Flughöhe, Außentemperatur, Stacktemperatur, Feuchte
Ausgänge: Wasserstoffverbrauch, Wirkungsgrad, Verdichterleistung, Abwärme, Kühlluftbedarf, Membranausnutzung
Genauigkeit: R² > 0,99, eine Vorhersage in Millisekunden

Eine Beispielmission über 147 Minuten (Rollen, Start mit 55 kW, Steigflug, 90 min Reiseflug auf
3.000 m, Sinkflug, Warteschleife) braucht 3,78 kg H₂.

Drei Dinge fand ich interessant:
• Der Verdichter nimmt auf 3.000 m schon 17 % der Stackleistung.
• Auf 7.600 m reicht sein Druckverhältnis nicht mehr. Die Zelle verliert Spannung und braucht 8 % mehr
  Wasserstoff und gibt 20 % mehr Wärme ab.
• Am Heißtag braucht der Flug genauso viel H₂, aber der Kühler beim Start 67 % mehr Kühlluft (2,1 kg/s
  für 50 kW). Den Kühler legt der Start am Heißtag aus, nicht der Reiseflug.

Grenzen: Die Polarisationskurve ist kalibriert, nicht gemessen. Für Größenordnungen und Vergleiche
taugt das Modell, für eine Zulassung nicht.

#Wasserstoff #Brennstoffzelle #Luftfahrt #Surrogatmodell #MachineLearning #Engineering
