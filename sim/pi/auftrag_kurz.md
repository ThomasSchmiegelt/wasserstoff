# Auftrag an PI (kurz): Handrechnung schreiben und ausfuehren

WICHTIG: Nicht lange nachdenken. Sofort ein Python-Skript schreiben und ausfuehren. Nur in /home/cae/hermes/wasserstoff/sim/pi/ schreiben.

1. Schreibe /home/cae/hermes/wasserstoff/sim/pi/pruef_rechnung.py, das mit eigenen Handformeln rechnet und Soll/Ist ausgibt:
   - Stack: 250 Zellen in Reihe, 280 cm2, 1,0 A/cm2 -> I = 280 A, U_Zelle 0,7197 V.
   - P_el = 250*U*I (Soll 50,38 kW)
   - H2-Verbrauch Stack = 250 * I/(2F) * 2,016 g/mol (Soll 0,731 g/s; lambda_H2 nicht einrechnen, Rezirkulation)
   - Luft = 250 * I/(4F) / 0,21 * 28,96 g/mol * lambda 2,0 (Soll 50,1 g/s)
   - Abwaerme = P_el*(1,253/U - 1) (Soll 37,4 kW)
   - Verdichter: T1 = 268,35 K, pi = 2,2/0,697, eta_is 0,70, kappa 1,4, cp 1005 -> T2 (Soll 151 °C), P = m*cp*(T2-T1) (Soll 8,5 kW)
   - Kanal: Luft je Kanal = Luft/(250*50), rho bei 2,2 bar 80 °C feucht ~2,0 kg/m3, v = m/(rho*1e-3*0,4e-3) (Soll 4,8 m/s),
     d_h = 2*1*0,4/1,4 mm, Re = rho v d_h / 2,05e-5 (Soll ~290)
   - Membran voll eingespannt: sigma = E*eps/(1-nu) mit E = 60 MPa (nass 80 °C), eps = 0,10, nu = 0,4 (Soll Groessenordnung 10 MPa nach Plastizitaet; elastisch deutlich mehr)
2. Fuehre es aus: python3 /home/cae/hermes/wasserstoff/sim/pi/pruef_rechnung.py
3. Schreibe /home/cae/hermes/wasserstoff/sim/pi/pruefbericht.md: Tabelle Groesse | Soll Claude | PI | Abweichung % | Urteil (ok bei < 10 %). Dazu 3 Saetze Fazit.
