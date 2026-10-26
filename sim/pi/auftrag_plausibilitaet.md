# Auftrag an PI: unabhaengige Plausibilitaetspruefung (Projekt wasserstoff, Brennstoffzelle im Flugzeug)

Du bist Pruefingenieur. Chef ist Claude. Rechne die folgenden Ergebnisse UNABHAENGIG mit eigenen
Handformeln nach (python3 im Terminal ist erlaubt, eigene Rechnung in /home/cae/hermes/wasserstoff/sim/pi/pruef_rechnung.py).
KEINE Dateien ausserhalb von /home/cae/hermes/wasserstoff/sim/pi/ aendern. Keinen Code im Projekt aendern.

Stack: 250 Zellen, 280 cm2 aktiv, 1,0 A/cm2, 80 °C, Kathode 2,2 bar(a), lambda_Luft 2,0, lambda_H2 1,5,
Flughoehe FL100 (ISA: -4,8 °C, 0,697 bar), Verdichter eta_is 0,70, Luft am Stackeintritt 70 °C, 50 % r.F.
Kanal 1,0 x 0,4 mm, 50 Kanaele je Zelle, 280 mm lang.

Ergebnisse von Claude (Betriebspunkt):
{
 "stack": {
  "I_A": 280.0,
  "U_zelle_V": 0.7197188880382493,
  "U_stack_V": 179.92972200956234,
  "P_el_kW": 50.38032216267745,
  "eta_LHV": 0.5739385072075354,
  "Q_waerme_kW": 37.399677837322535,
  "m_kuehl_kg_s": 0.9869359429293448,
  "E_rev_V": 1.1825442252505318
 },
 "gase": {
  "m_luft_g_s": 50.144438591676426,
  "m_h2_g_h": 2632.6993833238325,
  "m_h2_g_s": 0.7313053842566202,
  "m_wasser_prod_kg_h": 23.525833031041092,
  "m_befeuchter_kg_h": 8.373031074060629
 },
 "luftkette": {
  "T_umg_C": -4.810000000000002,
  "p_umg_bar": 0.697,
  "druckverhaeltnis": 3.299856527977045,
  "T_nach_verdichter_C": 151.0209926636495,
  "P_verdichter_kW": 8.536008620123765,
  "Q_llk_kW": 4.083065952215334,
  "T_stack_ein_C": 70.0,
  "rh_ein": 0.5,
  "taupunkt_ein_C": 54.78783460163835,
  "T_stack_aus_C": 80.0,
  "rh_aus_rechn": 1.1086659337479912,
  "taupunkt_aus_C": 82.57039198158216,
  "wasser_fluessig_aus_kg_h": 4.024409992868932,
  "Q_gemisch_erwaermung_W": 574.8883740334473,
  "x_o2_aus": 0.08869049912180266,
  "x_h2o_aus": 0.24200315667022596
 },
 "kanal": {
  "v_m_s": 4.833574144292818,
  "Re": 290.64264840511345,
  "d_h_mm": 0.5714285714285715,
  "rho_kg_m3": 2.173348496041161,
  "mu_Pa_s": 2.065381890716631e-05,
  "fRe": 65.506670592,
  "dp_kanal_kPa": 2.803873457363515,
  "Q_zelle_l_min": 5.800288973151381,
  "L_hyd_mm": 8.304075668717529,
  "L_therm_mm": 5.8958937247894445,
  "alpha_th_m2_s": 1.3585749246666686e-05,
  "h_konv_W_m2K": 230.5685381281975,
  "Pr": 0.71
 }
}

Membran Nafion NR-211 25 µm, Lastfall nass 80 °C (lambda 14 statt 3,5 bei Montage), ebener Dehnungszustand:
Quelldehnung eps = 0.1033, E = 65.2 MPa, nu = 0,4, FEM: von Mises max 11.24 MPa,
Fliessgrenze 3.23 MPa. Zyklenmodell: Restzug nach Abstellen (25 °C/30 %) = 8.60 MPa.

Pruefe mindestens: (1) H2-Verbrauch g/s und kg/h, (2) Luftmassenstrom, (3) Verdichteraustrittstemperatur und
-leistung, (4) Abwaerme, (5) Kanalgeschwindigkeit, Re, Druckverlust, (6) Groessenordnung der Membranspannung
bei voll behinderter Quellung (biaxial: sigma = E eps/(1-nu)), (7) ob das Austrittsgas uebersaettigt ist.

Schreibe das Ergebnis nach /home/cae/hermes/wasserstoff/sim/pi/pruefbericht.md als Tabelle
| Groesse | Claude | PI-Nachrechnung | Abweichung | Bewertung (ok/pruefen/falsch) |
und darunter max. 10 Zeilen Befunde (was faellt auf, was ist physikalisch fragwuerdig, was fehlt fuer ein Flugzeug).
