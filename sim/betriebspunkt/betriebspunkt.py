#!/usr/bin/env python3
"""0D-Betriebspunkt des PEM-Stacks (50 kW, 250 Zellen, 280 cm2) — Luftgemisch, Gase, Waerme.

Liefert die Randbedingungen fuer die beiden 3D-Rechnungen:
  * sim/gas/      FluidX3D-Lauf (Kanalgeschwindigkeit, Re, Temperaturen)
  * sim/membran/  Elmer-FEM (Feuchte- und Temperaturhub der Membran, Druckdifferenz)

Aufruf:
    .venv/bin/python sim/betriebspunkt/betriebspunkt.py [--fall boden|fl100|fl250|heiss] [--i 1.0]
Ausgabe: sim/betriebspunkt/ergebnis.json (+ polarisation.png, luftkette.png); letzte stdout-Zeile = JSON.

Modellgrenzen (auch in BEFUNDE.md B-BZ-004):
  * Polarisationskurve ist ein Kennlinienmodell (Tafel + Ohm + Transport), auf 0,72 V bei 1 A/cm2
    kalibriert (Annahme aus Kap. 8 / cad/README.md), nicht gegen ein Datenblatt gemessen.
  * Waerme auf LHV-Basis (1,254 V thermoneutral, Produktwasser als Dampf).
  * Produktwasser vollstaendig auf die Kathode (Netto-Drag ~0, konservativ fuer Flutung).
"""
import argparse, json, math, os

HIER = os.path.dirname(os.path.abspath(__file__))
F = 96485.0          # C/mol
R = 8.314            # J/(mol K)
M_LUFT, M_H2O, M_O2, M_N2, M_H2 = 28.96e-3, 18.015e-3, 32.0e-3, 28.01e-3, 2.016e-3
X_O2 = 0.2095

# ---- Stack (cad/bz_stack.py, Bericht Kap. 8) ----------------------------------------------
STACK = dict(n_zellen=250, a_aktiv_cm2=280.0, kanal_b_mm=1.0, kanal_t_mm=0.4, steg_b_mm=1.0,
             n_kanaele=50, kanal_l_mm=280.0)

# ---- Betriebsparameter (Annahmen, automotive-typisch) ------------------------------------
BETRIEB = dict(lambda_kathode=2.0, lambda_anode=1.5, p_kathode_ein_bar=2.2, p_anode_ein_bar=2.4,
               t_luft_ein_C=70.0, rh_luft_ein=0.50, t_kuehl_ein_C=70.0, t_kuehl_aus_C=80.0,
               t_stack_C=80.0, eta_verdichter_is=0.70, eta_verdichter_mech=0.92,
               dp_llk_befeuchter_bar=0.10)

# ISA-Umgebung: Hoehe [m], T [K], p [bar]
FAELLE = {
    "boden": dict(h_m=0.0,    T_K=288.15, p_bar=1.01325, rh=0.6, text="ISA Boden 15 °C"),
    "heiss": dict(h_m=0.0,    T_K=313.15, p_bar=1.01325, rh=0.4, text="Heisstag Boden 40 °C"),
    "fl100": dict(h_m=3048.0, T_K=268.34, p_bar=0.6970, rh=0.3, text="FL100 (3048 m), ISA"),
    "fl250": dict(h_m=7620.0, T_K=238.62, p_bar=0.3760, rh=0.1, text="FL250 (7620 m), ISA"),
}


def p_sat_Pa(T_C):
    """Saettigungsdampfdruck Wasser (Buck 1996), gueltig -80..+100 °C."""
    if T_C >= 0:
        return 611.21 * math.exp((18.678 - T_C / 234.5) * (T_C / (257.14 + T_C)))
    return 611.15 * math.exp((23.036 - T_C / 333.7) * (T_C / (279.82 + T_C)))


def taupunkt_C(p_v_Pa):
    lo, hi = -80.0, 150.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if p_sat_Pa(mid) < p_v_Pa else (lo, mid)
    return 0.5 * (lo + hi)


# ---- Polarisationskurve -------------------------------------------------------------------
POL = dict(b_V_dec=0.070, i0_A_cm2=2.0e-7 * 1e3 / 1e3, r_ohm_cm2=0.060, i_lim_A_cm2=2.2, c_trans_V=0.045,
           i_x_A_cm2=0.002)   # i_x: Crossover-Aequivalent (Mischpotential)


def e_rev(T_K, p_h2_bar, p_o2_bar):
    return 1.229 - 0.846e-3 * (T_K - 298.15) + R * T_K / (2 * F) * math.log(p_h2_bar * math.sqrt(p_o2_bar))


def zellspannung(i, T_K, p_h2_bar, p_o2_bar, pol=POL):
    ie = i + pol["i_x_A_cm2"]
    eta_akt = pol["b_V_dec"] * math.log10(ie / pol["i0_A_cm2"])
    eta_ohm = i * pol["r_ohm_cm2"]
    eta_tr = -pol["c_trans_V"] * math.log(max(1e-6, 1 - i / pol["i_lim_A_cm2"]))
    return e_rev(T_K, p_h2_bar, p_o2_bar) - eta_akt - eta_ohm - eta_tr


def kalibriere_i0(ziel_V=0.72, i=1.0, T_K=353.15, p_h2=2.4 * 0.75, p_o2=2.2 * 0.21 * 0.7):
    """i0 so setzen, dass U(1 A/cm2) = 0,72 V (Annahme Kap. 8). Bisektion in log(i0)."""
    lo, hi = -12.0, -2.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        POL["i0_A_cm2"] = 10 ** mid
        u = zellspannung(i, T_K, p_h2, p_o2)
        lo, hi = (mid, hi) if u < ziel_V else (lo, mid)   # groesseres i0 -> hoehere Spannung
    POL["i0_A_cm2"] = 10 ** (0.5 * (lo + hi))
    return POL["i0_A_cm2"]


# ---- Luft (feucht) ------------------------------------------------------------------------
def mu_luft(T_K):        # Sutherland
    return 1.716e-5 * (T_K / 273.15) ** 1.5 * (273.15 + 110.4) / (T_K + 110.4)


def k_luft(T_K):
    return 0.0241 * (T_K / 273.15) ** 0.81


def kanal_fRe(alpha):
    """Laminar, Rechteckkanal (Shah & London): f_Darcy * Re."""
    a = min(alpha, 1 / alpha)
    return 96 * (1 - 1.3553 * a + 1.9467 * a**2 - 1.7012 * a**3 + 0.9564 * a**4 - 0.2537 * a**5)


def isa(h_m, dT_isa=0.0, rh=0.3):
    """ISA-Atmosphaere (Troposphaere bis 11 km): T [K], p [bar]."""
    T = 288.15 - 0.0065 * h_m
    p = 1.01325 * (T / 288.15) ** 5.2559
    return dict(h_m=h_m, T_K=T + dT_isa, p_bar=p, rh=rh, text="h=%.0f m, ISA%+.0f K" % (h_m, dT_isa))


PI_MAX = 4.0   # Druckverhaeltnis-Grenze E-Turboverdichter (einstufig, Annahme)


def betrieb_fuer(t_stack_C=80.0, rh_ein=0.5, lambda_k=2.0, p_soll_bar=2.2, p_umg_bar=1.01325):
    """Betriebsparameter abgeleitet aus Stacktemperatur; Kathodendruck durch PI_MAX begrenzt."""
    b = dict(BETRIEB)
    p_k = min(p_soll_bar, PI_MAX * p_umg_bar - b["dp_llk_befeuchter_bar"])
    b.update(t_stack_C=t_stack_C, t_kuehl_aus_C=t_stack_C, t_kuehl_ein_C=t_stack_C - 10.0,
             t_luft_ein_C=t_stack_C - 10.0, rh_luft_ein=rh_ein, lambda_kathode=lambda_k,
             p_kathode_ein_bar=p_k, p_anode_ein_bar=p_k + 0.2)
    return b


def rechne(fall="fl100", i=1.0, umgebung=None, betrieb=None):
    u_ = umgebung or FAELLE[fall]; b = betrieb or BETRIEB; s = STACK
    T_st = b["t_stack_C"] + 273.15
    I = i * s["a_aktiv_cm2"]                     # A
    N = s["n_zellen"]

    # --- Stoffstroeme (mol/s, ganzer Stack) ---
    n_o2_verbr = I * N / (4 * F)
    n_h2_verbr = I * N / (2 * F)
    n_h2o_prod = n_h2_verbr
    n_luft_tr = b["lambda_kathode"] * n_o2_verbr / X_O2     # trockene Luft
    m_luft_tr = n_luft_tr * M_LUFT                            # kg/s
    m_h2 = n_h2_verbr * M_H2

    # --- Verdichter (feuchte Umgebungsluft ~ trockene Luft) ---
    p1 = u_["p_bar"]; T1 = u_["T_K"]
    p2 = b["p_kathode_ein_bar"] + b["dp_llk_befeuchter_bar"]
    pi_v = p2 / p1
    kappa = 1.4
    T2s = T1 * pi_v ** ((kappa - 1) / kappa)
    T2 = T1 + (T2s - T1) / b["eta_verdichter_is"]
    cp = 1005.0
    P_verd = m_luft_tr * cp * (T2 - T1) / b["eta_verdichter_mech"]

    # --- LLK auf T_luft_ein, Befeuchter auf RH_ein ---
    T_ein = b["t_luft_ein_C"] + 273.15
    Q_llk = m_luft_tr * cp * (T2 - T_ein)
    p_ein = b["p_kathode_ein_bar"] * 1e5
    p_v_ein = b["rh_luft_ein"] * p_sat_Pa(b["t_luft_ein_C"])
    n_h2o_ein = n_luft_tr * p_v_ein / (p_ein - p_v_ein)
    p_v_umg = u_["rh"] * p_sat_Pa(T1 - 273.15)
    n_h2o_umg = n_luft_tr * p_v_umg / (p1 * 1e5 - p_v_umg)
    n_h2o_befeuchter = max(0.0, n_h2o_ein - n_h2o_umg)

    # --- Kanal: Geschwindigkeit, Re, Druckverlust (je Zelle, laminar) ---
    a_k = s["kanal_b_mm"] * s["kanal_t_mm"] * 1e-6
    d_h = 2 * s["kanal_b_mm"] * s["kanal_t_mm"] / (s["kanal_b_mm"] + s["kanal_t_mm"]) * 1e-3
    n_gas_ein = n_luft_tr + n_h2o_ein
    M_misch_ein = (n_luft_tr * M_LUFT + n_h2o_ein * M_H2O) / n_gas_ein
    rho_ein = p_ein * M_misch_ein / (R * T_ein)
    Q_zelle = n_gas_ein / N * R * T_ein / p_ein                       # m3/s je Zelle
    v_kanal = Q_zelle / (s["n_kanaele"] * a_k)
    mu = mu_luft(0.5 * (T_ein + T_st))
    Re = rho_ein * v_kanal * d_h / mu
    fRe = kanal_fRe(s["kanal_t_mm"] / s["kanal_b_mm"])
    L = s["kanal_l_mm"] * 1e-3
    dp_kanal = fRe / Re * L / d_h * rho_ein * v_kanal**2 / 2
    L_hyd = 0.05 * Re * d_h                                           # hydrodyn. Einlauflaenge
    Pr = 0.71
    alpha_th = k_luft(T_st) / (rho_ein * cp)
    L_th = 0.05 * Re * Pr * d_h                                       # therm. Einlauflaenge
    Nu = 4.44   # Rechteck 0,4:1, H1-Randbedingung (Shah & London, interpoliert)
    h_konv = Nu * k_luft(T_st) / d_h

    # --- Austritt: O2 verbraucht, Wasser zugefuehrt, T -> T_stack ---
    p_aus = p_ein - dp_kanal
    n_o2_aus = n_luft_tr * X_O2 - n_o2_verbr
    n_n2 = n_luft_tr * (1 - X_O2)
    n_h2o_aus = n_h2o_ein + n_h2o_prod
    n_aus = n_o2_aus + n_n2 + n_h2o_aus
    p_v_aus = n_h2o_aus / n_aus * p_aus
    rh_aus = p_v_aus / p_sat_Pa(b["t_stack_C"])
    # max. dampffoermig austragbares Wasser bei T_stack
    p_v_max = p_sat_Pa(b["t_stack_C"])
    n_h2o_dampf_max = (n_o2_aus + n_n2) * p_v_max / (p_aus - p_v_max)
    n_h2o_fluessig = max(0.0, n_h2o_aus - n_h2o_dampf_max)
    # Temperatur des Gemisches, bei der der Austritt gerade gesaettigt waere
    T_sat_aus = taupunkt_C(p_v_aus)

    # --- Zellspannung, Leistung, Waerme ---
    p_o2_mittel = p_ein / 1e5 * 0.5 * (X_O2 * n_luft_tr / n_gas_ein + n_o2_aus / n_aus)
    p_h2_mittel = b["p_anode_ein_bar"] * 0.75     # Anode befeuchtet + N2-Anreicherung (Annahme)
    # Grenzstrom ~ O2-Partialdruck (Diffusion durch GDL); kalibriert bei 2,2 bar(a)
    pol = dict(POL, i_lim_A_cm2=POL["i_lim_A_cm2"] * b["p_kathode_ein_bar"] / 2.2)
    U = zellspannung(i, T_st, p_h2_mittel, p_o2_mittel, pol)
    P_el = U * I * N
    Q_waerme = (1.254 - U) * I * N
    m_kuehl = Q_waerme * 0.95 / (3600.0 * (b["t_kuehl_aus_C"] - b["t_kuehl_ein_C"]))  # 50/50 WEG, cp~3,6 kJ/kgK
    eta_lhv = U / 1.254

    # Waermemenge, die das Gemisch im Kanal aufnimmt (fuehlbar)
    cp_misch = 1005.0 * (1 - 0.1) + 1900.0 * 0.1
    Q_luft_erw = (m_luft_tr + n_h2o_ein * M_H2O) * cp_misch * (T_st - T_ein)

    # Druckdifferenz Anode-Kathode ueber der Membran (Ein/Aus)
    dp_ak_ein = b["p_anode_ein_bar"] - b["p_kathode_ein_bar"]
    dp_ak_aus = (b["p_anode_ein_bar"] - 0.05) - p_aus / 1e5

    # Membranbefeuchtung: Wasseraktivitaet Ein/Aus (Kathode)
    a_ein = p_v_ein / p_sat_Pa(b["t_stack_C"])     # Gas trifft auf 80 °C warme Membran
    a_aus = min(rh_aus, 1.0)

    return dict(
        fall=fall, beschreibung=u_["text"], i_A_cm2=i, p_kathode_bar=b["p_kathode_ein_bar"],
        umgebung=dict(T_C=T1 - 273.15, p_bar=p1, rh=u_["rh"]),
        stack=dict(I_A=I, U_zelle_V=U, U_stack_V=U * N, P_el_kW=P_el / 1e3, eta_LHV=eta_lhv,
                   Q_waerme_kW=Q_waerme / 1e3, m_kuehl_kg_s=m_kuehl, E_rev_V=e_rev(T_st, p_h2_mittel, p_o2_mittel)),
        gase=dict(m_luft_g_s=m_luft_tr * 1e3, m_h2_g_h=m_h2 * 3.6e6, m_h2_g_s=m_h2 * 1e3,
                  m_wasser_prod_kg_h=n_h2o_prod * M_H2O * 3600, m_befeuchter_kg_h=n_h2o_befeuchter * M_H2O * 3600),
        luftkette=dict(T_umg_C=T1 - 273.15, p_umg_bar=p1, druckverhaeltnis=pi_v, T_nach_verdichter_C=T2 - 273.15,
                       P_verdichter_kW=P_verd / 1e3, Q_llk_kW=Q_llk / 1e3, T_stack_ein_C=T_ein - 273.15,
                       rh_ein=b["rh_luft_ein"], taupunkt_ein_C=taupunkt_C(p_v_ein),
                       T_stack_aus_C=b["t_stack_C"], rh_aus_rechn=rh_aus, taupunkt_aus_C=T_sat_aus,
                       wasser_fluessig_aus_kg_h=n_h2o_fluessig * M_H2O * 3600,
                       Q_gemisch_erwaermung_W=Q_luft_erw, x_o2_aus=n_o2_aus / n_aus, x_h2o_aus=n_h2o_aus / n_aus),
        kanal=dict(v_m_s=v_kanal, Re=Re, d_h_mm=d_h * 1e3, rho_kg_m3=rho_ein, mu_Pa_s=mu, fRe=fRe,
                   dp_kanal_kPa=dp_kanal / 1e3, Q_zelle_l_min=Q_zelle * 6e4, L_hyd_mm=L_hyd * 1e3,
                   L_therm_mm=L_th * 1e3, alpha_th_m2_s=alpha_th, h_konv_W_m2K=h_konv, Pr=Pr),
        membran=dict(dp_anode_kathode_ein_kPa=dp_ak_ein * 100, dp_anode_kathode_aus_kPa=dp_ak_aus * 100,
                     a_wasser_kathode_ein=a_ein, a_wasser_kathode_aus=a_aus, T_C=b["t_stack_C"]),
        annahmen=dict(BETRIEB, **{"i0_kalibriert_A_cm2": POL["i0_A_cm2"], "pol": dict(POL)}),
    )


def bilder(erg_alle):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    # Polarisation
    T = BETRIEB["t_stack_C"] + 273.15
    ii = [0.02 + 0.02 * k for k in range(100) if 0.02 + 0.02 * k < 2.1]
    uu = [zellspannung(i, T, 2.4 * 0.75, 2.2 * 0.21 * 0.7) for i in ii]
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.plot(ii, uu, color="#2a6fb0", lw=2, label="Zellspannung")
    ax2 = ax.twinx()
    ax2.plot(ii, [u * i for u, i in zip(uu, ii)], color="#c05a1c", lw=1.6, ls="--", label="Leistungsdichte")
    ax.axvline(1.0, color="gray", lw=0.8, ls=":"); ax.axhline(0.72, color="gray", lw=0.8, ls=":")
    ax.set_xlabel("Stromdichte i [A/cm²]"); ax.set_ylabel("U Zelle [V]"); ax2.set_ylabel("P [W/cm²]")
    ax.set_title("Polarisationskurve (kalibriert: 0,72 V bei 1 A/cm², 80 °C)")
    ax.grid(alpha=0.3); fig.tight_layout(); fig.savefig(os.path.join(HIER, "polarisation.png"), dpi=150); plt.close(fig)
    # Luftkette
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    stationen = ["Umgebung", "nach Verdichter", "nach LLK", "Stack ein", "Stack aus"]
    for f, e in erg_alle.items():
        lk = e["luftkette"]
        y = [lk["T_umg_C"], lk["T_nach_verdichter_C"], lk["T_stack_ein_C"], lk["T_stack_ein_C"], lk["T_stack_aus_C"]]
        ax.plot(stationen, y, marker="o", label="%s (π=%.1f)" % (e["beschreibung"], lk["druckverhaeltnis"]))
    ax.set_ylabel("Temperatur Luftgemisch [°C]"); ax.grid(alpha=0.3); ax.legend(fontsize=8)
    ax.set_title("Temperatur des Luftgemisches entlang der Kathodenluftkette")
    fig.tight_layout(); fig.savefig(os.path.join(HIER, "luftkette.png"), dpi=150); plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fall", default="alle", choices=["alle"] + list(FAELLE))
    ap.add_argument("--i", type=float, default=1.0)
    a = ap.parse_args()
    i0 = kalibriere_i0()
    faelle = list(FAELLE) if a.fall == "alle" else [a.fall]
    erg = {f: rechne(f, a.i) for f in faelle}
    with open(os.path.join(HIER, "ergebnis.json"), "w") as fh:
        json.dump(erg, fh, indent=1, ensure_ascii=False)
    if a.fall == "alle":
        bilder(erg)
    kurz = {f: dict(U=round(e["stack"]["U_zelle_V"], 3), P_kW=round(e["stack"]["P_el_kW"], 1),
                    T_verd_C=round(e["luftkette"]["T_nach_verdichter_C"], 1),
                    P_verd_kW=round(e["luftkette"]["P_verdichter_kW"], 2),
                    v=round(e["kanal"]["v_m_s"], 2), Re=round(e["kanal"]["Re"]),
                    rh_aus=round(e["luftkette"]["rh_aus_rechn"], 2)) for f, e in erg.items()}
    print(json.dumps(dict(i0=i0, faelle=kurz)))


if __name__ == "__main__":
    main()
