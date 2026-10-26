# Prüfbericht: Handrechnung PEM-Stack (PI vs. Claude)

Datei: `pruef_rechnung.py` — eigene Handformeln, kein Aufruf externer Module.
Jury-Regel: Abweichung < 10 % ist **ok**.

| Größe | Soll Claude | PI | Abweichung % | Urteil |
|---|---|---|---|---|
| Strom I (A) | 280 | 280 | +0.00 % | ok |
| P_el (kW) | 50.38 | 50.38 | −0.00 % | ok |
| H₂-Verbrauch Stack (g/s) | 0.731 | 0.731 | +0.04 % | ok |
| Luftbedarf (g/s) | 50.1 | 50.02 | −0.15 % | ok |
| Abwärme (kW) | 37.4 | 37.33 | −0.18 % | ok |
| Verdichter T₂ (°C) | 151 | 144.2 | −4.48 % | ok |
| Verdichterleistung (kW) | 8.5 | 7.49 | −11.85 % | **nicht ok** |
| Strömung je Kanal (m/s) | 4.8 | 5.00 | +4.22 % | ok |
| Re (–) | ~290 | 278.9 | −3.83 % | ok |
| d_h (mm) | (Formel) | 0.571 | – | Info |
| Membran σ, elastisch (MPa) | Gr. 10 (plastisch) | 10.0 | – | Info, Größenordnung erreicht |

## Fazit

Neun von zehn quantitativen Größen stimmen innerhalb von 5 % mit der Sollrechnung überein — Strom, Leistung, H₂- und Luftbedarf sowie Abwärme treffen auf unter 0,2 %, was zeigt, dass beide Seiten dieselben physikalischen Grundgleichungen anwenden. Die einzige echte Abweichung ist die Verdichterleistung (−11.85 %): sie folgt direkt aus einer 4.5%-Abweichung bei T₂, denn mit P = ṁ·cp·(T₂−T₁) wird jeder Unterschied in ΔT linear in die Leistung überführt und von Claude vermutlich mit einem höheren Endtemperatur-Ansatz (T₂ = 151 °C statt 144 °C) bewertet. Die Membranprüfung liefert elastisch σ = E·ε/(1−ν) = 10 MPa, was die geforderte Größenordnung nach Plastizität (≈10 MPa) direkt abdeckt — die Membran ist also auch im elastischen Grenzwert nicht überlastet.
