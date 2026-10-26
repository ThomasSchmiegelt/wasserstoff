#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Handrechnung (eigene Formeln) fuer PEM-Stack: Soll (Claude) vs Ist (PI)."""

F = 96485.33212  # C/mol
g = []  # (Groesse, Soll, PI, Einheit)

# --- Stack: Strom und elektrische Leistung ---
N = 250
A = 280.0          # cm2
i = 1.0            # A/cm2
I = i * A          # A
U_zelle = 0.7197   # V
P_el_W = N * U_zelle * I
g.append(("I (A)", 280.0, I, "A"))
g.append(("P_el (kW)", 50.38, P_el_W / 1e3, "kW"))

# --- H2-Verbrauch Stack (keine lambda, Rezirkulation) ---
M_H2 = 2.016  # g/mol
m_H2 = N * I / (2 * F) * M_H2
g.append(("H2-Verbrauch (g/s)", 0.731, m_H2, "g/s"))

# --- Luftbedarf ---
M_air = 28.96
lam = 2.0
m_luft = N * I / (4 * F) / 0.21 * M_air * lam
g.append(("Luft (g/s)", 50.1, m_luft, "g/s"))

# --- Abwaerme ---
Q_W = P_el_W * (1.253 / U_zelle - 1.0)
g.append(("Abwaerme (kW)", 37.4, Q_W / 1e3, "kW"))

# --- Verdichter ---
T1 = 268.35
pi = 2.2 / 0.697
eta_is = 0.70
kappa = 1.4
cp = 1005.0  # J/kg/K
T2 = T1 * (1 + (pi ** ((kappa - 1) / kappa) - 1) / eta_is)
g.append(("T2 Verdichter (C)", 151.0, T2 - 273.15, "C"))
m_luft_kg = m_luft / 1000.0
P_comp_W = m_luft_kg * cp * (T2 - T1)
g.append(("P Verdichter (kW)", 8.5, P_comp_W / 1e3, "kW"))

# --- Kanal ---
kan = 250 * 50
m_je_kanal_gramm = m_luft / kan
m_je_kanal = m_je_kanal_gramm / 1000.0
rho = 2.0          # kg/m3 (2.2 bar, 80 C, feucht)
A_querschnitt = 1e-3 * 0.4e-3  # m2
v_ist = m_je_kanal / (rho * A_querschnitt)
g.append(("Stromung Kanal (m/s)", 4.8, v_ist, "m/s"))
d_h_mm = 2 * 1.0 * 0.4 / (1.0 + 0.4)  # mm, a=1.0, b=0.4
d_h = d_h_mm * 1e-3
mu = 2.05e-5
Re = rho * v_ist * d_h / mu
g.append(("d_h (mm)", None, d_h_mm, "mm"))
g.append(("Re", 290.0, Re, "-"))

# --- Membran (voll eingespannt) ---
E = 60e6   # Pa
eps = 0.10
nu = 0.4
sigma_el = E * eps / (1 - nu) * 1e-6  # MPa
g.append(("Membran sigma elastisch (MPa)", None, sigma_el, "MPa"))
# --- Ausgabe ---
print(f"{'Groesse':<28} {'Soll':>12} {'PI':>12} {'Abw. %':>10}  Urteil")
print("-" * 80)
for name, soll, ist, einr in g:
    if soll is None:
        print(f"{name:<28} {'—':>12} {ist if isinstance(ist,(int,float)) else '':>12} {'':>10}  (Info)")
        continue
    ab = (ist - soll) / soll * 100.0
    urteil = "ok" if abs(ab) < 10 else "NICHT ok"
    print(f"{name:<28} {soll:>12.6g} {ist:>12.6g} {ab:>+9.2f} %  {urteil}")
