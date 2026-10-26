#!/usr/bin/env python3
"""Ausgangslage (CAD v1) gegen optimierte Zelle (CAD v2, cad/bz_stack.py --variante=v2).

    .venv/bin/python sim/vergleich/vergleich_alt_neu.py  -> vergleich.json, zellplatte_alt_neu.png, kennzahlen_alt_neu.png

Was v2 aendert und woher die Zahlen kommen:
  Luftfuehrung   Z-Anordnung + Verteilerzone 25 mm   FluidX3D A_re27 gegen C_re27 (sim/gas/laeufe)
  Membran        ePTFE-verstaerkt 15 µm + Subgasket  sim/membran (ergebnis_*.json, ansicht_*.json)
                 im 0D-Modell: r_ohm -0,004 Ohm cm² (Schaetzung 25 -> 15 µm, PTFE-Anteil senkt Leitfaehigkeit),
                 H2-Crossover x 25/15 (Permeation ~ 1/Dicke)
  Lambda Luft    v2 kann mit lambda 1,8 statt 2,0 fahren: lambda_min im schlechtesten Kanal bleibt ueber v1
  Befeuchter     v1 hat keinen: r.F. am Eintritt aus Umgebungsfeuchte; v2 50 % wie in der Rechnung angenommen
  Kuehler        Netzflaeche 280x220 -> 560x440 mm; Anstroemung bei Heisstag-Start (Kuehlluft aus Surrogat)
"""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch

HIER = os.path.dirname(os.path.abspath(__file__)); SIM = os.path.dirname(HIER)
sys.path.insert(0, os.path.join(SIM, "betriebspunkt"))
import betriebspunkt as bpm

bpm.kalibriere_i0()          # i0 auf 0,72 V @ 1 A/cm² (wie betriebspunkt.py main), gilt für beide Varianten
POL0 = dict(bpm.POL)


def bp(fall, lam, membran):
    pol = dict(POL0)
    if membran == "verstaerkt":
        pol["r_ohm_cm2"] -= 0.004
        pol["i_x_A_cm2"] *= 25.0 / 15.0
    bpm.POL.clear(); bpm.POL.update(pol)
    u = bpm.FAELLE[fall]
    e = bpm.rechne(fall, 1.0, betrieb=bpm.betrieb_fuer(80.0, 0.5, lam, 2.2, u["p_bar"]))
    bpm.POL.clear(); bpm.POL.update(POL0)
    st, lk = e["stack"], e["luftkette"]
    return dict(U_zelle_V=st["U_zelle_V"], P_el_kW=st["P_el_kW"], P_verdichter_kW=lk["P_verdichter_kW"],
                P_netto_kW=st["P_el_kW"] - lk["P_verdichter_kW"], eta_LHV=st["eta_LHV"], m_h2_kg_h=e["gase"]["m_h2_g_h"] / 1e3,
                Q_waerme_kW=st["Q_waerme_kW"], m_luft_g_s=e["gase"]["m_luft_g_s"],
                eta_netto=(st["P_el_kW"] - lk["P_verdichter_kW"]) / st["P_el_kW"] * st["eta_LHV"])


def rh_ohne_befeuchter(fall):
    """r.F. am Stackeintritt (70 °C, 2,2 bar), wenn nur die Umgebungsfeuchte mitkommt (v1 ohne Befeuchter)."""
    u = bpm.FAELLE[fall]
    x = u["rh"] * bpm.p_sat_Pa(u["T_K"] - 273.15) / (u["p_bar"] * 1e5)      # Molenbruch Wasser aussen
    return x * 2.2e5 / bpm.p_sat_Pa(70.0)


def lade_lbm(name):
    e = json.load(open(os.path.join(SIM, "gas", "laeufe", name, "ergebnis.json")))
    return e


def kuehler(m_kuehlluft, flaeche_m2, T_C=40.0):
    """Anstroemgeschwindigkeit und Luefterleistung (Schaetzung: dp = 150 Pa bei 7 m/s, ~v², eta_Luefter 0,4)."""
    rho = 1.013e5 / (287.0 * (T_C + 273.15))
    V = m_kuehlluft / rho
    v = V / flaeche_m2
    dp = 150.0 * (v / 7.0) ** 2
    return dict(flaeche_m2=flaeche_m2, v_anstroem_m_s=v, dp_Pa=dp, P_luefter_kW=V * dp / 0.4 / 1e3)


def main():
    erg = dict(varianten=dict(
        alt="v1 Ausgangslage: U-Anordnung, Verteilerzone 10 mm, NR-211 25 µm, kein Befeuchter, Kühler 280x220 mm",
        neu_lam20="v2 optimiert, λ 2,0: Z-Anordnung, Zone 25 mm, ePTFE 15 µm + Subgasket, Befeuchter, Kühler 560x440 mm",
        neu_lam18="v2 optimiert, λ 1,8 (Gleichverteilung erlaubt weniger Luft)"))
    # --- Betriebspunkt FL100 und Heisstag-Boden
    erg["betriebspunkt"] = {f: dict(alt=bp(f, 2.0, "nr211"), neu_lam20=bp(f, 2.0, "verstaerkt"), neu_lam18=bp(f, 1.8, "verstaerkt"))
                            for f in ("fl100", "heiss")}
    erg["befeuchter"] = dict(rh_ein_ohne_befeuchter={f: rh_ohne_befeuchter(f) for f in ("boden", "heiss", "fl100", "fl250")},
                             rh_ein_mit=0.5, hinweis="0D-Modell rechnet in beiden Fällen mit 50 %; ohne Befeuchter trocknet der Eintritt aus (nicht im 0D-Modell)")
    # --- Verteilung (FluidX3D)
    A, C = lade_lbm("A_re27"), lade_lbm("C_re27")
    qA, qC = np.array(A["verteilung"]["q_norm"]), np.array(C["verteilung"]["q_norm"])
    erg["verteilung"] = dict(
        alt=dict(max_min=A["verteilung"]["maldistribution_max_min"], lambda_min_bei_2=2.0 * qA.min(), dp_Pa=A["druck"]["dp_manifold_Pa"]),
        neu=dict(max_min=C["verteilung"]["maldistribution_max_min"], lambda_min_bei_2=2.0 * qC.min(), lambda_min_bei_18=1.8 * qC.min(),
                 dp_Pa=C["druck"]["dp_manifold_Pa"]))
    # --- Membran
    mem = {}
    for k, m in (("alt", "nr211"), ("neu", "verstaerkt")):
        f = json.load(open(os.path.join(SIM, "membran", "ergebnis_%s.json" % m)))
        av = json.load(open(os.path.join(SIM, "membran", "ansicht_%s.json" % m)))
        mem[k] = dict(membran=m, roh=f, ausnutzung_querschnitt=av["querschnitt"]["vm_max"] / av["querschnitt"]["sy"],
                      ausnutzung_draufsicht_max=av["draufsicht"]["ausnutzung_max"])
    erg["membran_roh"] = mem
    # --- Kuehler (Heisstag-Start aus Surrogat-Mission)
    mh = json.load(open(os.path.join(SIM, "surrogat", "mission_heisstag.json")))
    start = [p for p in mh["phasen"] if p["phase"] == "Start"][0]
    erg["kuehler"] = dict(m_kuehlluft_kg_s=start["m_kuehlluft_kg_s"], Q_kW=start["Q_gesamt_kW"],
                          alt=kuehler(start["m_kuehlluft_kg_s"], 0.280 * 0.220), neu=kuehler(start["m_kuehlluft_kg_s"], 0.560 * 0.440))
    erg["geometrie"] = dict(alt=dict(platte_mm=[380, 140], zone_mm=10), neu=dict(platte_mm=[410, 140], zone_mm=25),
                            plattenflaeche_rel=410 / 380)
    json.dump(erg, open(os.path.join(HIER, "vergleich.json"), "w"), indent=1, ensure_ascii=False, default=float)
    bild_platte(qA, qC, erg)
    return erg


def platte(ax, zone, z_aus, titel):
    """Kathodenseite einer Zellplatte in der Draufsicht (mm), nach cad/bz_stack.py."""
    mx = 140 + zone + 15; px = mx + 25
    ax.add_patch(Rectangle((-px, -70), 2 * px, 140, fc="#d9d9de", ec="k", lw=1.2))
    ax.add_patch(Rectangle((-140, -50), 280, 100, fc="#f4f4f6", ec="none"))
    for k in range(50):
        ax.plot([-140, 140], [-49.5 + 2 * k + 0.5] * 2, c="#9aa0aa", lw=0.5)
    for sx in (-1, 1):
        ax.add_patch(Rectangle((sx * 140 if sx > 0 else -140 - zone, -50), zone, 100, fc="#c8d8ee", ec="#4a6fa5", lw=0.6))
    for (x, z, b, h, farbe, txt) in ((-mx, 40, 30, 40, "#1f5fbf", "Luft\nein"), (-mx, 0, 30, 24, "#2e9d4b", "Kühl.\nein"),
                                     (-mx, -40, 30, 24, "#d4a017", "H₂\naus"), (mx, z_aus, 30, 40, "#1f5fbf", "Luft\naus"),
                                     (mx, 0, 30, 24, "#2e9d4b", "Kühl.\naus"), (mx, -z_aus, 30, 24, "#d4a017", "H₂\nein")):
        ax.add_patch(Rectangle((x - b / 2, z - h / 2), b, h, fc=farbe, ec="k", lw=0.6, alpha=0.85))
        ax.text(x, z, txt, ha="center", va="center", fontsize=6.5, color="w", weight="bold")
    ax.annotate("", (-140 - zone / 2, -35), (-mx + 8, 40), arrowprops=dict(arrowstyle="->", color="#1f5fbf", lw=1.5,
                connectionstyle="arc3,rad=0.25"))
    ax.annotate("", (mx - 8, z_aus), (140 + zone / 2, -z_aus * 0.9), arrowprops=dict(arrowstyle="->", color="#1f5fbf", lw=1.5,
                connectionstyle="arc3,rad=0.25"))
    ax.text(0, -63, "Verteilerzone %d mm · Platte %d × 140 mm" % (zone, 2 * px), ha="center", fontsize=8)
    ax.set_xlim(-215, 215); ax.set_ylim(-75, 75); ax.set_aspect("equal"); ax.axis("off"); ax.set_title(titel, fontsize=10)


def bild_platte(qA, qC, erg):
    fig = plt.figure(figsize=(12, 7.2))
    g = fig.add_gridspec(2, 2, width_ratios=[2.3, 1], hspace=0.25, wspace=0.05)
    platte(fig.add_subplot(g[0, 0]), 10, 40, "ALT (CAD v1): Luft ein und aus oben — U-Anordnung")
    platte(fig.add_subplot(g[1, 0]), 25, -40, "NEU (CAD v2): Luft aus diagonal unten — Z-Anordnung, Zone 25 mm")
    for gi, q, lam, farbe in ((g[0, 1], qA, 2.0, "#c0392b"), (g[1, 1], qC, 2.0, "#27ae60")):
        ax = fig.add_subplot(gi)
        k = np.arange(50)             # Kanal 0 = unten (sim/gas/lauf_fluidx3d.py), y wie in der Platte
        ax.barh(k, lam * q, color=farbe, height=0.8)
        ax.axvline(lam, c="k", lw=0.8, ls="--"); ax.axvline(1.5, c="grey", lw=0.8, ls=":")
        ax.set_xlim(0, 3.4); ax.set_yticks([0, 49]); ax.set_yticklabels(["unten", "oben"])
        ax.set_xlabel("λ Luft je Kanal (Mittel %.1f)" % lam, fontsize=8)
        ax.set_title("min %.2f · max/min %.2f" % (lam * q.min(), q.max() / q.min()), fontsize=9)
    fig.suptitle("Kathodenseite der Zellplatte: alt gegen neu, mit Luftverteilung je Kanal (FluidX3D, Re-Leiter 27)", fontsize=11)
    fig.savefig(os.path.join(HIER, "zellplatte_alt_neu.png"), dpi=140, bbox_inches="tight"); plt.close(fig)


if __name__ == "__main__":
    e = main()
    b = e["betriebspunkt"]["fl100"]
    print(json.dumps(dict(fl100={k: {z: round(v, 3) for z, v in d.items()} for k, d in b.items()},
                          verteilung=e["verteilung"], kuehler=e["kuehler"], befeuchter=e["befeuchter"]), indent=1, default=float))
