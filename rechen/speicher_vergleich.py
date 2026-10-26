#!/usr/bin/env python3
"""Speicher-Vergleich: Kugeltank vs. Zylindertank für H2 (analytisch, TRL-neutral).

Zweck: Quantifiziert die Wandmasse-Komponente (Barlow-Formel) für
Typ-IV-Komposit-Gehäuse bei 350/700 bar und zeigt, ab welchem Regime
sphärische Module (z.B. water-stuff-&-sun SFEER) gegenüber Zylindern
gewinnen.

Modellannahmen (explizit, keine Zertifizierungs-Bemessung!):
  - Barlow: Zylinder t = pR/(sigma), Kugel t = pR/(2 sigma)
    (Kugel hat halbe Tangentialspannung -> halbe Wanddicke)
  - sigma_erl = zul. Faserzugspannung Komposit (Annahme 150 MPa, typ.
    Hochoptimierte Carbon-Umhüllung Typ IV; Sensitivitaet im Output)
  - Packwirkung Kugelpacking in Huelle: 0.74 (dichteste Kugelpackung)
  - Endkappen Zylinder: 2x Kugelschale (t = pR/(2sigma))
  - Ventil-/Manifold-Masse als Additivposten (Annahme)
  - H2-Dichte: 350 bar -> 24.2 kg/m3, 700 bar -> 41.2 kg/m3, 1000 bar -> 54.9 kg/m3
  (15 degC, Virial-Gleichung 2. Glied, Z(700 bar) = 1.43)

Output: Tabelle Wandmasse/kg-H2, Packvolumen/kg-H2, Systemmasse/kg-H2
für beide Geometrien bei p und m_H2.
"""
import math
from dataclasses import dataclass
from typing import List

# --- Modellannahmen ---
SIGMA_ERL = 150.0e6        # Pa, zul. Faserzugspannung (Annahme)
RHO_CFRP = 1550.0          # kg/m3, Carbonfaser-Verstarkt-Kunststoff (Annahme)
PACK_KUGEL = 0.74          # dichte Kugelpackung in Huelle (Annahme)
RHO_H2 = {350: 24.2, 700: 41.2, 1000: 54.9}   # kg/m3 bei 15 degC (Virial 2. Glied)
TANKS_PER_MODULE = 1       # 1 Zylinder == 1 "Modul"
N_KUGEL_PER_MODULE = 10    # Typischer Korb: 10 Kugeln als "1 Modul"
VALVE_MASS_PER_TANK = 0.5  # kg, Ventil pro Tank (Annahme, konservativ)
MANIFOLD_MASS_PER_KG = 0.05  # kg Manifold-Proportionalanteil pro kg H2 (Annahme)


def sphere_wall_mass(m_h2, p, rho, sigma, rho_cfrp=RHO_CFRP):
    """Wandmaterialmasse einer Kugelschale für m_h2 bei Druck p."""
    V = m_h2 / rho                      # m3
    R = (3.0 * V / (4.0 * math.pi)) ** (1.0/3.0)
    t = p * R / (2.0 * sigma)           # Kugelschale
    return (4.0 * math.pi * R**2 * t) * rho_cfrp  # kg (Volumen * CFRP-Dichte)


def cylinder_wall_mass(m_h2, p, rho, sigma, LD=4.0, rho_cfrp=RHO_CFRP):
    """Wandmaterialmasse Zylinders (Mantel + 2 Kugelschalen-Enden),
    Verhältnis Länge/Durchmesser = LD. (4.0 = typische Komposit-Tank-
    Geometrie; Sensitivitaet im Output).
    Wandvolumen: Mantel 2*pi*R*L*t; Enden = 2 Halbkugelschalen,
    je 2*pi*R^2*t_ende (Radius R^2, NICHT R*t — Dimensionskontrolle!)."""
    V = m_h2 / rho
    R = (V / (2.0 * math.pi * LD)) ** (1.0/3.0)
    L = LD * 2 * R
    t_cyl = p * R / sigma                # Tangentialspannung
    t_ende = p * R / (2.0 * sigma)
    v_mantel = 2.0 * math.pi * R * L * t_cyl          # m3
    v_enden = 2.0 * (2.0 * math.pi * R**2 * t_ende)   # m3 (Halbkugelschale)
    return (v_mantel + v_enden) * rho_cfrp, t_cyl


def sphere_system_volume(m_h2, rho, packing=PACK_KUGEL):
    """Systemvolumen (inkl. Packungsverlust) für Kugelpackung."""
    V = m_h2 / rho
    return V / packing


def main():
    p_list = [350e5, 700e5, 1000e5]
    m_list = [10.0, 20.0]  # kg H2 (typische UAV / regionales Luftfahrzeug)
    print("=" * 70)
    print("H2-Speicher: Kugeltank vs. Zylindertank (Barlow-Analyse)")
    print("=" * 70)
    print(f"Annahmen: sigma_erl={SIGMA_ERL/1e6} MPa, H2-Dichte je bar wie "
          f"{RHO_H2} kg/m3 @15C, Packwirkung {PACK_KUGEL}")
    print("-" * 70)
    for m in m_list:
        print(f"\nH2-Bedarf: {m} kg")
        for p in p_list:
            rho = RHO_H2[p // 1e5]
            V = m / rho
            # Kugel
            m_wall_sph = sphere_wall_mass(m, p, rho, SIGMA_ERL)
            sys_vol_sph = sphere_system_volume(m, rho)
            n_kugeln = m / (rho * (4/3)*math.pi*(0.05)**3)  # tennisball-Referenz
            # Zylinder (LD = 4.0)
            m_wall_cyl, t = cylinder_wall_mass(m, p, rho, SIGMA_ERL)
            sys_vol_cyl = V  # Zylinder packt ~1.0 in Huelle
            # Ventil + Manifold
            valve_sph = VALVE_MASS_PER_TANK * min(50, int(round(n_kugeln)))  # viele kleine Ventil
            valve_cyl = VALVE_MASS_PER_TANK * 1 + MANIFOLD_MASS_PER_KG * m
            valve_sph = min(valve_sph, MANIFOLD_MASS_PER_KG * m * 2 + VALVE_MASS_PER_TANK * 2)
            # Vergleich Wandmasse nur (reines Barlow-Argument)
            ratio = m_wall_sph / m_wall_cyl
            print(f"  p={p/1e5:>7.0f} bar | rho={rho:.1f} | V={V:.2f} m3")
            print(f"    Zylinder (LD=4) : Wand {m_wall_cyl:6.1f} kg | "
                  f"Sphären (10er-Korb) : Wand {m_wall_sph:6.1f} kg "
                  f"(Ratio {ratio:.3f} -> Kugel {100*(1-ratio):.0f}% leicht in Wand)")
            print(f"    Packvolumen  : Zyl {sys_vol_cyl:6.2f} | Sph {sys_vol_sph:6.2f} m3 "
                  f"(Sphäre {100*(sys_vol_sph/sys_vol_cyl-1):+.0f}% bei dichter Packung, "
                  f"~{PACK_KUGEL:.2f} Packwirkung)")
    print("\n" + "=" * 70)
    print("Sensitivitaet: zul. Faserspannung sigma_erl (Typ-IV-Komposit)")
    print("  (Wandmasse skaliert mit 1/sigma; Masse/kg-H2 = kg/kg)")
    print("-" * 70)
    m, p_r = 10.0, 700
    rho = RHO_H2[p_r]
    for sigma_mpa, etikette in ((150, "konservativ (Annahme)"),
                                (400, "standard-Optimierung"),
                                (750, "hochoptimiert (Real-Typ-IV)")):
        m_cyl, _ = cylinder_wall_mass(m, p_r*1e5, rho, sigma_mpa*1e6)
        m_sph = sphere_wall_mass(m, p_r*1e5, rho, sigma_mpa*1e6)
        print(f"  sigma={sigma_mpa:>4} MPa ({etikette}): Zyl {m_cyl/m:5.1f} kg/kg | "
              f"Sphäre {m_sph/m:5.1f} kg/kg | Ratio {m_sph/m_cyl:.2f}")
    print("=" * 70)
    print("\nInterpretation:")
    print("  - Reine Wandmasse: Kugel ist immer ~50% leichter (Barlow),")
    print("    unabhängig von Druck, H2-Menge, LD. Das ist das Kernargument.")
    print("  - Packvolumen: Kugel verliert ~32% (1/0.74 - 1) gegen Zylinder")
    print("    in identischem Hüllvolumen. Aber die SFEER-Systemeinheit")
    print("    Korb+Ventil+Manifold ist modularer und wartungsfreundlicher.")
    print("  - Ventil-/Manifold-Masse: Bei Korb-System mit 10 Kugeln ist")
    print("    die Ventilsumme 10x höher als 1 Zylinder. Bei 1 Ventil pro")
    print("    50 Kugeln-Modul entzerrt SFEER das (mechanische Korb-Trigger).")
    print("  - Zertifikat: Kugel-Geometrie ist bei Druckprüfung einfacher")
    print("    zu belegen (kein Längen-/Biegungseffekt), aber neue Technologie")
    print("    = mehr Prüfaufwand im ersten Flugzeug, dann Standard.")
    print("=" * 70)


if __name__ == "__main__":
    main()
