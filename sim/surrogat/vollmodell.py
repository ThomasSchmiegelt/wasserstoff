#!/usr/bin/env python3
"""Vollmodell einer Surrogat-Probe: Flugzustand + Leistungsanforderung -> Stack, H2, Luftkette, Membran, Verteilung.

Eingaben (Flugzeug-Sicht):
    P_el_kW     elektrische Stackleistung (Anforderung)          10 .. 55 kW
    h_m         Flughoehe (ISA)                                    0 .. 7620 m (FL250)
    dT_isa_K    Abweichung Umgebungstemperatur von ISA          -15 .. +25 K
    T_stack_C   Stacktemperatur (Kuehlmittel aus)                60 .. 85 °C
    rh_ein      relative Feuchte Kathodenluft am Stackeintritt   0,3 .. 0,8
Ausgaben: siehe AUSGABEN. Rechenweg: sim/betriebspunkt (0D) + sim/membran (2D-FEM, orthotrop) +
sim/gas (FluidX3D-Verteilungsfaktor, Variante A = CAD, B = diagonal).
Variante (Zelle): alt = CAD v1 (U, NR-211, lambda 2,0); neu = CAD v2 (Z + 25-mm-Zone, ePTFE 15 µm, lambda 1,8),
Aenderungen wie sim/vergleich/vergleich_alt_neu.py.

    .venv/bin/python sim/surrogat/vollmodell.py --P_el_kW 50 --h_m 3048 --dT_isa_K 0 --T_stack_C 80 --rh_ein 0.5 [--variante neu]
"""
import argparse, glob, json, os, sys
import numpy as np

HIER = os.path.dirname(os.path.abspath(__file__)); SIM = os.path.dirname(HIER)
sys.path.insert(0, os.path.join(SIM, "betriebspunkt")); sys.path.insert(0, os.path.join(SIM, "membran"))
import betriebspunkt as bpm
import membran_fem as mf

PARAMETER = {   # Name: (min, max, Einheit, Text)
    "P_el_kW": (10.0, 55.0, "kW", "elektrische Stackleistung"),
    "h_m": (0.0, 7620.0, "m", "Flughoehe (ISA)"),
    "dT_isa_K": (-15.0, 25.0, "K", "Umgebung: Abweichung von ISA"),
    "T_stack_C": (60.0, 85.0, "°C", "Stacktemperatur"),
    "rh_ein": (0.3, 0.8, "-", "r.F. Kathodenluft Stackeintritt"),
}
AUSGABEN = ["i_A_cm2", "U_zelle_V", "eta_LHV", "m_H2_kg_h", "m_H2_gesamt_kg_h", "lambda_min", "P_verdichter_kW", "P_netto_kW", "p_kathode_bar",
            "T_nach_verdichter_C", "Q_waerme_kW", "Q_llk_kW", "Q_gesamt_kW", "m_kuehlluft_kg_s", "Q_spez_kW_K", "rh_aus", "wasser_fluessig_kg_h", "Re_kanal",
            "membran_vm_MPa", "membran_ausnutzung", "membran_restzug_MPa", "membran_restzug_ausnutzung",
            "membran_v_vm_MPa", "membran_v_ausnutzung", "lambda_min_A", "lambda_min_B"]

bpm.kalibriere_i0()
POL0 = dict(bpm.POL)
# Zellvariante: lambda Luft, Aenderung der Polarisation, FluidX3D-Verteilung (Schluessel aus verteilung_tabelle)
VARIANTEN = {
    "alt": dict(lam=2.0, d_r_ohm=0.0, f_i_x=1.0, vert="A", text="CAD v1: U-Anordnung, Zone 10 mm, NR-211 25 µm, lambda 2,0"),
    "neu": dict(lam=1.8, d_r_ohm=-0.004, f_i_x=25.0 / 15.0, vert="B25",
                text="CAD v2: Z-Anordnung, Zone 25 mm, ePTFE 15 µm, lambda 1,8"),
}


def verteilung_tabelle():
    """q_min (Kanal mit kleinstem Luftstrom / Mittel) je Variante und Re_lbm aus den FluidX3D-Laeufen."""
    tab = {}
    for f in glob.glob(os.path.join(SIM, "gas", "laeufe", "*_re*", "ergebnis.json")):
        e = json.load(open(f))
        if e.get("divergiert") or "variante" not in e:
            continue
        re = e.get("Re_lbm_erreicht") or e["Re_lbm"]
        key = e["variante"] + ("25" if e.get("zone_breite_mm", 10) > 10 else "")
        tab.setdefault(key, []).append((re, e["verteilung"]["min"]))
    return {k: sorted(v) for k, v in tab.items()}

_VT = verteilung_tabelle()


def q_min(variante, re):
    """Interpolation in log(Re); ausserhalb des gerechneten Bereichs: konstant (Re-Trend s. B-BZ-005)."""
    pts = _VT.get(variante)
    if not pts:
        return float("nan")
    r = np.log([p[0] for p in pts]); q = [p[1] for p in pts]
    return float(np.interp(np.log(max(re, 1e-3)), r, q))


def rechne(P_el_kW, h_m, dT_isa_K, T_stack_C, rh_ein, membran_fem=True, variante="alt"):
    va = VARIANTEN[variante]
    bpm.POL.clear(); bpm.POL.update(POL0, r_ohm_cm2=POL0["r_ohm_cm2"] + va["d_r_ohm"], i_x_A_cm2=POL0["i_x_A_cm2"] * va["f_i_x"])
    try:
        return _rechne(P_el_kW, h_m, dT_isa_K, T_stack_C, rh_ein, membran_fem, va)
    finally:
        bpm.POL.clear(); bpm.POL.update(POL0)


def _rechne(P_el_kW, h_m, dT_isa_K, T_stack_C, rh_ein, membran_fem, va):
    u = bpm.isa(h_m, dT_isa_K, rh=0.6 if h_m < 1000 else 0.2)
    b = bpm.betrieb_fuer(T_stack_C, rh_ein, va["lam"], p_umg_bar=u["p_bar"])
    # i so suchen, dass P_el erreicht wird (Bisektion; oberhalb Leistungsmaximum -> Rand)
    lo, hi = 0.02, 2.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        e = bpm.rechne(i=mid, umgebung=u, betrieb=b)
        if e["stack"]["P_el_kW"] < P_el_kW and e["stack"]["U_zelle_V"] > 0.45:
            lo = mid
        else:
            hi = mid
    e = bpm.rechne(i=lo, umgebung=u, betrieb=b)
    st, lk, ka, me = e["stack"], e["luftkette"], e["kanal"], e["membran"]
    out = dict(i_A_cm2=lo, U_zelle_V=st["U_zelle_V"], eta_LHV=st["eta_LHV"], m_H2_kg_h=e["gase"]["m_h2_g_h"] / 1e3,
               # Verbrauch inkl. H2-Durchtritt durch die Membran (i_x als Crossover-Strom, geht verloren)
               m_H2_gesamt_kg_h=e["gase"]["m_h2_g_h"] / 1e3 * (lo + bpm.POL["i_x_A_cm2"]) / lo,
               P_verdichter_kW=lk["P_verdichter_kW"], P_netto_kW=st["P_el_kW"] - lk["P_verdichter_kW"],
               p_kathode_bar=e["p_kathode_bar"], T_nach_verdichter_C=lk["T_nach_verdichter_C"],
               Q_waerme_kW=st["Q_waerme_kW"], Q_llk_kW=lk["Q_llk_kW"], rh_aus=lk["rh_aus_rechn"],
               wasser_fluessig_kg_h=lk["wasser_fluessig_aus_kg_h"], Re_kanal=ka["Re"],
               # Abwaerme ans Flugzeug: Stack + Ladeluftkuehler (+ 5 % Leistungselektronik/BOP, Annahme)
               Q_gesamt_kW=st["Q_waerme_kW"] + lk["Q_llk_kW"] + 0.05 * st["P_el_kW"],
               # Kuehler: Kuehlluftmassenstrom bei Wirksamkeit 0,6 bezogen auf (T_Kuehlmittel_aus - T_Umgebung)
               m_kuehlluft_kg_s=(st["Q_waerme_kW"] + lk["Q_llk_kW"] + 0.05 * st["P_el_kW"]) * 1e3
                                / (1005.0 * 0.6 * max(5.0, T_stack_C - lk["T_umg_C"])),
               Q_spez_kW_K=(st["Q_waerme_kW"] + lk["Q_llk_kW"] + 0.05 * st["P_el_kW"]) / max(5.0, T_stack_C - lk["T_umg_C"]),
               P_erreicht=bool(st["P_el_kW"] > 0.98 * P_el_kW))
    if membran_fem:
        a_tr = me["a_wasser_kathode_ein"]
        for tag, memb in (("", "nr211"), ("_v", "verstaerkt")):
            lf = mf.lastfall(memb, T_stack_C, 1.0, 0.06, 0.0)
            zy = mf.zyklen(memb, T_stack_C, 1.0, a_tr, n=3, zustaende=[(T_stack_C, 1.0), (T_stack_C, a_tr), (25.0, 0.3)])
            out["membran%s_vm_MPa" % tag] = lf["vm_max"]; out["membran%s_ausnutzung" % tag] = lf["ausnutzung"]
            if tag == "":
                out["membran_restzug_MPa"] = zy[-1]["sigma_MPa"]
                out["membran_restzug_ausnutzung"] = zy[-1]["sigma_MPa"] / zy[-1]["sy_MPa"]
    # Verteilung: FluidX3D-Plattenlaeufe nur bis Re_lbm ~ 27 stabil (Re_real 100..300) -> Wert der hoechsten
    # gerechneten Re verwenden (B-BZ-005); die Lastabhaengigkeit steckt dann nur in lambda selbst.
    for v in ("A", "B"):
        out["lambda_min_" + v] = 2.0 * q_min(v, 1e9)
    out["lambda_min"] = b["lambda_kathode"] * q_min(va["vert"], 1e9)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for k, (lo, hi, ein, txt) in PARAMETER.items():
        ap.add_argument("--" + k, type=float, default=0.5 * (lo + hi), help="%s [%s]" % (txt, ein))
    ap.add_argument("--ohne_fem", action="store_true"); ap.add_argument("--variante", default="alt", choices=list(VARIANTEN))
    a = ap.parse_args()
    r = rechne(a.P_el_kW, a.h_m, a.dT_isa_K, a.T_stack_C, a.rh_ein, not a.ohne_fem, a.variante)
    print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}))
