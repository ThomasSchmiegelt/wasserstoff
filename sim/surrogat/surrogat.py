#!/usr/bin/env python3
"""Surrogat des BZ-Stacks fuer den Flugzeugeinsatz (Gauss-Prozess je Ausgabe, trainiert auf dem Vollmodell).

Befehle (.venv/bin/python sim/surrogat/surrogat.py ...):
    doe        --n 300 [--prozesse 6]   Versuchsplan (LHS) mit dem Vollmodell rechnen -> proben.json (fortsetzbar)
    trainiere                            GP je Ausgabe, 5-fach-Kreuzvalidierung -> modell.pkl, kreuzvalidierung.json/.png
    vorhersage --P_el_kW 40 --h_m 3048 --dT_isa_K 0 --T_stack_C 80 --rh_ein 0.5 [--pruefen]
                                         Vorhersage (ms) + optional echte Nachrechnung mit dem Vollmodell
    missionsbild                         ISA + Heisstag uebereinander -> mission_vergleich.png (Bericht)
    mission    [--datei mission.json]    Flugmission: H2-Verbrauch, Waerme, Membran je Phase -> mission.json/.png
    karte                                Kennfelder (Hoehe x Leistung) -> karten.png
    verbrauch  [--dT_isa_K 25]           alt gegen neu: Netto-Mission (Antriebsleistung vorgegeben), H2 inkl. Durchtritt,
                                         Verdichter + Kuehlerluefter -> verbrauch_alt_neu.json/.png, verbrauch_karten.png
Variante: doe/trainiere/vorhersage --variante neu (Standard alt) -> proben_neu.json, modell_neu.pkl.
Ablage: sim/surrogat/ (proben.json, modell.pkl, *.png). Letzte stdout-Zeile = JSON.
"""
import argparse, json, os, pickle, sys, time
import numpy as np

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import vollmodell as vm

PARAM = list(vm.PARAMETER)
ZIELE = [a for a in vm.AUSGABEN if not a.startswith("lambda_min")]
def PROBEN_(v="alt"): return os.path.join(HIER, "proben.json" if v == "alt" else "proben_%s.json" % v)
def MODELL_(v="alt"): return os.path.join(HIER, "modell.pkl" if v == "alt" else "modell_%s.pkl" % v)
def KV_(v="alt"): return "kreuzvalidierung" + ("" if v == "alt" else "_" + v)


def lhs(n, seed=1):
    rng = np.random.default_rng(seed)
    X = np.zeros((n, len(PARAM)))
    for j, p in enumerate(PARAM):
        lo, hi = vm.PARAMETER[p][:2]
        X[:, j] = lo + (hi - lo) * (rng.permutation(n) + rng.random(n)) / n
    return X


def _probe(x, variante="alt"):
    try:
        r = vm.rechne(*x, variante=variante)
        return dict(x=list(map(float, x)), y=r, ok=True)
    except Exception as e:      # Befund statt Absturz
        return dict(x=list(map(float, x)), ok=False, fehler=repr(e))


def doe(n, prozesse, variante="alt"):
    from multiprocessing import Pool
    from functools import partial
    PROBEN = PROBEN_(variante)
    alt = json.load(open(PROBEN)) if os.path.exists(PROBEN) else []
    X = lhs(n)[len(alt):]
    t0 = time.time()
    with Pool(prozesse) as pool:
        for k, r in enumerate(pool.imap(partial(_probe, variante=variante), X, chunksize=2)):
            alt.append(r)
            if k % 20 == 0 or k == len(X) - 1:
                json.dump(alt, open(PROBEN, "w"))
                print("Probe %d/%d (%.0f s)" % (len(alt), n, time.time() - t0), flush=True)
    ok = sum(p["ok"] for p in alt)
    return dict(proben=len(alt), ok=ok, dauer_s=time.time() - t0)


def _norm(X):
    lo = np.array([vm.PARAMETER[p][0] for p in PARAM]); hi = np.array([vm.PARAMETER[p][1] for p in PARAM])
    return (np.asarray(X) - lo) / (hi - lo)


def trainiere(variante="alt"):
    from sklearn.gaussian_process import GaussianProcessRegressor
    from sklearn.gaussian_process.kernels import RBF, WhiteKernel, ConstantKernel as C
    from sklearn.model_selection import KFold
    P = [p for p in json.load(open(PROBEN_(variante))) if p["ok"]]
    X = _norm([p["x"] for p in P])
    modelle, cv = {}, {}
    for z in ZIELE:
        y = np.array([float(p["y"][z]) for p in P])
        mu, sd = y.mean(), y.std() or 1.0
        k = C(1.0) * RBF(length_scale=[0.5] * len(PARAM), length_scale_bounds=(1e-2, 1e2)) + WhiteKernel(1e-4, (1e-8, 1e-1))
        fehler = []
        for tr, te in KFold(5, shuffle=True, random_state=0).split(X):
            g = GaussianProcessRegressor(k, normalize_y=False, n_restarts_optimizer=0).fit(X[tr], (y[tr] - mu) / sd)
            fehler.append(np.c_[y[te], g.predict(X[te]) * sd + mu])
        f = np.vstack(fehler)
        g = GaussianProcessRegressor(k, normalize_y=False, n_restarts_optimizer=2).fit(X, (y - mu) / sd)
        modelle[z] = (g, mu, sd)
        r2 = 1 - ((f[:, 0] - f[:, 1]) ** 2).sum() / ((f[:, 0] - f[:, 0].mean()) ** 2).sum()
        cv[z] = dict(R2=float(r2), rmse=float(np.sqrt(((f[:, 0] - f[:, 1]) ** 2).mean())),
                     max_abw=float(np.abs(f[:, 0] - f[:, 1]).max()), spanne=[float(y.min()), float(y.max())],
                     _paare=f.tolist())
    pickle.dump(dict(modelle=modelle, param=PARAM, ziele=ZIELE, n=len(P), variante=variante), open(MODELL_(variante), "wb"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    n = len(ZIELE); nc = 5; nr = int(np.ceil(n / nc))
    fig, axs = plt.subplots(nr, nc, figsize=(3.1 * nc, 2.9 * nr))
    for ax, z in zip(axs.ravel(), ZIELE):
        f = np.array(cv[z]["_paare"]); ax.plot(f[:, 0], f[:, 1], ".", ms=3)
        l = [f.min(), f.max()]; ax.plot(l, l, "k-", lw=0.6)
        ax.set_title("%s\nR²=%.4f" % (z, cv[z]["R2"]), fontsize=8); ax.tick_params(labelsize=6)
    for ax in axs.ravel()[n:]: ax.axis("off")
    fig.suptitle("Surrogat %s: 5-fach-Kreuzvalidierung (x: Vollmodell, y: GP), n=%d" % (variante, len(P)))
    fig.tight_layout(); fig.savefig(os.path.join(HIER, KV_(variante) + ".png"), dpi=120); plt.close(fig)
    for z in cv: cv[z].pop("_paare")
    json.dump(cv, open(os.path.join(HIER, KV_(variante) + ".json"), "w"), indent=1)
    return {z: round(v["R2"], 4) for z, v in cv.items()}


_M = {}
def vorhersage(x, variante="alt", nur=None, mit_sd=True):
    if variante not in _M: _M[variante] = pickle.load(open(MODELL_(variante), "rb"))
    Xn = _norm(np.atleast_2d(x))
    out = {}
    for z, (g, mu, sd) in _M[variante]["modelle"].items():
        if nur and z not in nur: continue
        if not mit_sd:
            out[z] = g.predict(Xn) * sd + mu; continue
        m, s = g.predict(Xn, return_std=True)
        out[z] = m * sd + mu; out[z + "_sd"] = s * sd
    for v in ("A", "B"):
        out["lambda_min_" + v] = np.full(len(Xn), 2.0 * vm.q_min(v, 1e9))
    va = vm.VARIANTEN[variante]
    out["lambda_min"] = np.full(len(Xn), va["lam"] * vm.q_min(va["vert"], 1e9))
    return out


MISSION = [  # Phase, Dauer [min], P_el [kW], Hoehe [m] (Mittel), dT_ISA
    ("Rollen", 10, 12, 0, 0), ("Start", 2, 55, 100, 0), ("Steigflug", 12, 48, 1600, 0),
    ("Reiseflug FL100", 90, 36, 3048, 0), ("Sinkflug", 15, 14, 1600, 0), ("Warteschleife", 10, 25, 900, 0),
    ("Landung/Rollen", 8, 12, 0, 0)]


def mission(T_stack=80.0, rh=0.5, dT=0.0, name="mission"):
    X = np.array([[P, h, dt + dT, T_stack, rh] for (_, _, P, h, dt) in MISSION])
    v = vorhersage(X)
    phasen, h2 = [], 0.0
    for k, (ph, dauer, P, h, dt) in enumerate(MISSION):
        m = float(v["m_H2_kg_h"][k]) * dauer / 60
        h2 += m
        phasen.append(dict(phase=ph, dauer_min=dauer, P_el_kW=P, h_m=h, m_H2_kg=m,
                           **{z: float(v[z][k]) for z in ("U_zelle_V", "eta_LHV", "P_verdichter_kW", "P_netto_kW",
                                                         "Q_waerme_kW", "Q_gesamt_kW", "m_kuehlluft_kg_s", "T_nach_verdichter_C", "rh_aus",
                                                         "membran_ausnutzung", "membran_v_ausnutzung")}))
    erg = dict(T_stack_C=T_stack, rh_ein=rh, dT_isa_K=dT, phasen=phasen, H2_gesamt_kg=h2,
               dauer_min=sum(p[1] for p in MISSION), E_el_kWh=sum(p[1] * p[2] for p in MISSION) / 60)
    json.dump(erg, open(os.path.join(HIER, name + ".json"), "w"), indent=1, ensure_ascii=False)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    t = np.cumsum([0] + [p[1] for p in MISSION])
    fig, ax = plt.subplots(5, 1, figsize=(9, 9.6), sharex=True)
    def stufe(a, werte, **kw): a.step(t, list(werte) + [werte[-1]], where="post", **kw)
    stufe(ax[0], [p[3] for p in MISSION], color="#555"); ax[0].set_ylabel("Höhe [m]")
    stufe(ax[1], [p[2] for p in MISSION], label="P_el"); stufe(ax[1], [p["P_netto_kW"] for p in phasen], label="P_netto (− Verdichter)")
    ax[1].set_ylabel("kW"); ax[1].legend(fontsize=8)
    stufe(ax[2], [p["m_H2_kg"] / p["dauer_min"] * 60 for p in phasen], color="#c05a1c"); ax[2].set_ylabel("H₂ [kg/h]")
    stufe(ax[3], [p["Q_gesamt_kW"] for p in phasen], label="Abwärme gesamt [kW]", color="#8e44ad")
    stufe(ax[3], [10 * p["m_kuehlluft_kg_s"] for p in phasen], label="Kühlluft ×10 [kg/s]", color="#16a085")
    ax[3].set_ylabel("Wärme"); ax[3].legend(fontsize=8)
    stufe(ax[4], [p["membran_ausnutzung"] for p in phasen], label="NR-211 25 µm")
    stufe(ax[4], [p["membran_v_ausnutzung"] for p in phasen], label="verstärkt 15 µm"); ax[4].axhline(1, c="k", ls=":")
    ax[4].set_ylabel("σ_vM/σ_F Membran (nass)"); ax[4].legend(fontsize=8); ax[4].set_xlabel("Zeit [min]")
    for a in ax: a.grid(alpha=.3)
    ax[0].set_title("Flugmission (Surrogat): H₂ gesamt %.2f kg, T_Stack %.0f °C, ISA%+.0f K" % (h2, T_stack, dT))
    fig.tight_layout(); fig.savefig(os.path.join(HIER, name + ".png"), dpi=130); plt.close(fig)
    return dict(H2_gesamt_kg=round(h2, 3), E_el_kWh=round(erg["E_el_kWh"], 1), dauer_min=erg["dauer_min"])


def missionsbild(namen=("mission", "mission_heisstag"), aus="mission_vergleich"):
    """Bericht-Bild: ISA und Heisstag uebereinander, Phasen beschriftet, Teilbilder (a)-(e)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ms = [json.load(open(os.path.join(HIER, n + ".json"))) for n in namen]
    t = np.cumsum([0] + [p[1] for p in MISSION])
    fig, ax = plt.subplots(5, 1, figsize=(10, 12.5), sharex=True)
    def stufe(a, werte, **kw): a.step(t, list(werte) + [werte[-1]], where="post", **kw)
    stile = [dict(ls="--", lw=1.4), dict(ls="-", lw=1.8)]
    for k, ph in enumerate(MISSION):
        for a in ax:
            if k % 2: a.axvspan(t[k], t[k + 1], color="#eee", zorder=0)
        ax[0].text(0.5 * (t[k] + t[k + 1]), 1.02 if k != 1 else 1.12, ph[0].replace("Warteschleife", "Warte-\nschleife").replace("Landung/Rollen", "Landung"),
                   transform=ax[0].get_xaxis_transform(), ha="center", va="bottom", fontsize=7, color="#333")
    hoehe = [p[3] for p in MISSION]
    stufe(ax[0], hoehe, color="#555", lw=1.8); ax[0].set_ylabel("Höhe [m]"); ax[0].set_ylim(-200, 4400)
    a2 = ax[0].twinx()
    for m, st in zip(ms, stile):
        lab = "ISA%+.0f K" % m["dT_isa_K"] if m["dT_isa_K"] else "ISA"
        stufe(a2, [15 - 6.5e-3 * h + m["dT_isa_K"] for h in hoehe], color="#2e86c1", label="T außen " + lab, **st)
    a2.set_ylabel("T außen [°C]", color="#2e86c1"); a2.legend(fontsize=7, loc="lower center", ncol=2)
    for m, st in zip(ms, stile):
        lab = " (ISA%+.0f K)" % m["dT_isa_K"] if m["dT_isa_K"] else " (ISA)"
        ph = m["phasen"]
        if m is ms[0]: stufe(ax[1], [p["P_el_kW"] for p in ph], color="#1f4e79", lw=1.8, label="P_el Stack (Vorgabe)")
        stufe(ax[1], [p["P_netto_kW"] for p in ph], color="#e67e22", label="P_netto = P_el − Verdichter" + lab, **st)
        stufe(ax[1], [p["P_verdichter_kW"] for p in ph], color="#c0392b", label="P_Verdichter" + lab, **st)
        stufe(ax[2], [p["m_H2_kg"] / p["dauer_min"] * 60 for p in ph], color="#c05a1c", label="H₂-Strom" + lab, **st)
        stufe(ax[3], [p["Q_gesamt_kW"] for p in ph], color="#8e44ad", label="Abwärme gesamt [kW]" + lab, **st)
        stufe(ax[3], [10 * p["m_kuehlluft_kg_s"] for p in ph], color="#16a085", label="Kühlluft ×10 [kg/s]" + lab, **st)
        stufe(ax[4], [p["membran_ausnutzung"] for p in ph], color="#1f77b4", label="NR-211 25 µm" + lab, **st)
        stufe(ax[4], [p["membran_v_ausnutzung"] for p in ph], color="#ff7f0e", label="ePTFE-verstärkt 15 µm" + lab, **st)
    kum = np.cumsum([0] + [p["m_H2_kg"] for p in ms[0]["phasen"]])
    a3 = ax[2].twinx(); a3.plot(t, kum, "k-", lw=1); a3.set_ylabel("H₂ kumuliert [kg]")
    a3.text(t[-1] - 2, kum[-1] - 0.35, "%.2f kg" % kum[-1], ha="right", fontsize=8)
    ax[4].axhline(1, c="k", ls=":"); ax[4].text(1, 1.08, "Fließgrenze", fontsize=7)
    tit = ["(a) Flugprofil (Annahme) und Außentemperatur", "(b) Leistung: Stack, Verdichter, netto für den Antrieb",
           "(c) Wasserstoffverbrauch (Strom und Summe; ISA = Heißtag)", "(d) Wärme, die der Kühler abführen muss, und Kühlluftbedarf",
           "(e) Membran nass: von-Mises-Spannung / Fließgrenze"]
    ylab = ["Höhe [m]", "kW", "H₂ [kg/h]", "kW  |  kg/s ×10", "σ_vM / σ_F [–]"]
    for a, tt, yl in zip(ax, tit, ylab):
        a.set_title(tt, fontsize=9, loc="left", pad=26 if a is ax[0] else 6); a.set_ylabel(yl); a.grid(alpha=.3)
    for a in ax[1:]: a.legend(fontsize=7, loc="upper right", ncol=2)
    ax[2].legend(fontsize=7, loc="upper center", ncol=2)
    ax[4].set_ylim(0, 4.2); ax[-1].set_xlabel("Zeit [min]"); ax[-1].set_xlim(0, t[-1])
    fig.suptitle("Flugmission mit dem 50-kW-Stack aus dem Surrogat — gestrichelt ISA, durchgezogen Heißtag", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.98)); fig.savefig(os.path.join(HIER, aus + ".png"), dpi=130); plt.close(fig)
    return dict(datei=aus + ".png")


def karte():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    P = np.linspace(10, 55, 46); H = np.linspace(0, 7620, 40)
    PP, HH = np.meshgrid(P, H)
    X = np.c_[PP.ravel(), HH.ravel(), np.zeros(PP.size), np.full(PP.size, 80.0), np.full(PP.size, 0.5)]
    v = vorhersage(X)
    fig, axs = plt.subplots(2, 2, figsize=(11, 8))
    for ax, (z, t, cm) in zip(axs.ravel(), [("m_H2_kg_h", "H₂-Verbrauch [kg/h]", "viridis"), ("eta_LHV", "Wirkungsgrad Stack (LHV)", "plasma"),
                                           ("P_verdichter_kW", "Verdichterleistung [kW]", "magma"), ("m_kuehlluft_kg_s", "Kühlluftbedarf [kg/s] (Q_gesamt, ε=0,6)", "inferno")]):
        c = ax.contourf(PP, HH, v[z].reshape(PP.shape), 18, cmap=cm); fig.colorbar(c, ax=ax)
        ax.set_title(t); ax.set_xlabel("P_el [kW]"); ax.set_ylabel("Flughöhe [m]")
    fig.suptitle("Kennfelder aus dem Surrogat (ISA, T_Stack 80 °C, r.F. 50 %)")
    fig.tight_layout(); fig.savefig(os.path.join(HIER, "karten.png"), dpi=130); plt.close(fig)
    return dict(datei="karten.png")


# ---- Verbrauch alt gegen neu ------------------------------------------------------------------------------
# Netto-Mission: vorgegeben ist die Leistung, die der Antrieb braucht. Der Stack muss zusaetzlich Verdichter und
# Kuehlerluefter versorgen. So zeigt sich, was die Zellvariante am H2-Verbrauch aendert.
NETTO_MISSION = [  # Phase, Dauer [min], P_Antrieb [kW], Hoehe [m], Fluggeschwindigkeit [m/s]
    ("Rollen", 10, 10, 0, 8), ("Start", 2, 42, 100, 40), ("Steigflug", 12, 38, 1600, 55),
    ("Reiseflug FL100", 90, 29, 3048, 75), ("Sinkflug", 15, 10, 1600, 70), ("Warteschleife", 10, 19, 900, 55),
    ("Landung/Rollen", 8, 10, 0, 8)]
KUEHLER_M2 = dict(alt=0.280 * 0.220, neu=0.560 * 0.440)     # Stirnflaeche aus cad/bz_stack.py
ETA_LUEFTER, ETA_STAU = 0.4, 0.5                            # Luefterwirkungsgrad, nutzbarer Anteil des Staudrucks
FARBE = dict(alt="#c0392b", neu="#27ae60")


def luefter_kW(m_kuehlluft, h_m, dT, V_flug, flaeche):
    """Kuehlerluefter: dp = 150 Pa bei 7 m/s Anstroemung (wie sim/vergleich), ~rho v²; der Staudruck im Flug hilft."""
    h_m = np.asarray(h_m, float); T = 288.15 - 0.0065 * h_m           # ISA wie betriebspunkt.isa, vektoriell
    rho = 1.01325e5 * (T / 288.15) ** 5.2559 / (287.0 * (T + np.asarray(dT, float)))
    Vd = m_kuehlluft / rho; v = Vd / flaeche
    dp = 150.0 * (rho / 1.127) * (v / 7.0) ** 2
    dp_f = np.maximum(0.0, dp - ETA_STAU * 0.5 * rho * np.asarray(V_flug, float) ** 2)
    return Vd * dp_f / ETA_LUEFTER / 1e3


def netto_punkt(variante, P_bedarf, h, dT, V, T_stack=80.0, rh=0.5):
    """P_el so suchen, dass P_el - Verdichter - Luefter = P_bedarf (Bisektion, vektoriell). Oberhalb 55 kW: Defizit."""
    P_bedarf, h, dT, V = (np.broadcast_to(np.asarray(q, float), np.shape(P_bedarf)).ravel() for q in (P_bedarf, h, dT, V))
    nur = ("P_verdichter_kW", "m_kuehlluft_kg_s")
    def netto(P):
        X = np.c_[P, h, dT, np.full_like(P, T_stack), np.full_like(P, rh)]
        v = vorhersage(X, variante, nur, mit_sd=False)
        pl = luefter_kW(v["m_kuehlluft_kg_s"], h, dT, V, KUEHLER_M2[variante])
        return P - v["P_verdichter_kW"] - pl
    lo, hi = np.full_like(P_bedarf, 10.0), np.full_like(P_bedarf, 55.0)
    for _ in range(30):
        mid = 0.5 * (lo + hi); zu_wenig = netto(mid) < P_bedarf
        lo = np.where(zu_wenig, mid, lo); hi = np.where(zu_wenig, hi, mid)
    P = 0.5 * (lo + hi)
    X = np.c_[P, h, dT, np.full_like(P, T_stack), np.full_like(P, rh)]
    v = vorhersage(X, variante, ("m_H2_gesamt_kg_h", "m_H2_kg_h", "P_verdichter_kW", "m_kuehlluft_kg_s", "eta_LHV",
                                 "lambda_min", "membran_ausnutzung", "membran_v_ausnutzung", "Q_gesamt_kW"))
    v["P_el_kW"] = P
    v["P_luefter_kW"] = luefter_kW(v["m_kuehlluft_kg_s"], h, dT, V, KUEHLER_M2[variante])
    v["P_netto_kW"] = P - v["P_verdichter_kW"] - v["P_luefter_kW"]
    v["defizit_kW"] = np.maximum(0.0, P_bedarf - v["P_netto_kW"])
    v["membran"] = v["membran_ausnutzung"] if variante == "alt" else v["membran_v_ausnutzung"]
    return v


def verbrauch(dT=0.0, name="verbrauch_alt_neu"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    M = NETTO_MISSION
    Pb = np.array([p[2] for p in M], float); h = np.array([p[3] for p in M], float); V = np.array([p[4] for p in M], float)
    dauer = np.array([p[1] for p in M], float)
    erg = dict(dT_isa_K=dT, mission=[dict(phase=p[0], dauer_min=p[1], P_antrieb_kW=p[2], h_m=p[3], V_m_s=p[4]) for p in M],
               annahmen=dict(kuehler_m2=KUEHLER_M2, eta_luefter=ETA_LUEFTER, eta_stau=ETA_STAU, T_stack_C=80, rh_ein=0.5,
                             varianten={k: v["text"] for k, v in vm.VARIANTEN.items()}), varianten={})
    R = {}
    for var in ("alt", "neu"):
        v = netto_punkt(var, Pb, h, np.full_like(h, dT), V); R[var] = v
        m = v["m_H2_gesamt_kg_h"] * dauer / 60
        sd = v["m_H2_gesamt_kg_h_sd"] * dauer / 60
        erg["varianten"][var] = dict(
            H2_gesamt_kg=float(m.sum()), H2_sd_kg=float(np.sqrt((sd ** 2).sum())),
            H2_durchtritt_kg=float(((v["m_H2_gesamt_kg_h"] - v["m_H2_kg_h"]) * dauer / 60).sum()),
            E_antrieb_kWh=float((np.minimum(Pb, v["P_netto_kW"]) * dauer / 60).sum()),
            E_verdichter_kWh=float((v["P_verdichter_kW"] * dauer / 60).sum()), E_luefter_kWh=float((v["P_luefter_kW"] * dauer / 60).sum()),
            defizit_max_kW=float(v["defizit_kW"].max()),
            phasen=[dict(phase=M[k][0], P_el_kW=float(v["P_el_kW"][k]), P_verdichter_kW=float(v["P_verdichter_kW"][k]),
                         P_luefter_kW=float(v["P_luefter_kW"][k]), defizit_kW=float(v["defizit_kW"][k]), m_H2_kg=float(m[k]),
                         H2_kg_h=float(v["m_H2_gesamt_kg_h"][k]), lambda_min=float(v["lambda_min"][k]), membran_ausnutzung=float(v["membran"][k]))
                    for k in range(len(M))])
        erg["varianten"][var]["g_H2_je_kWh_antrieb"] = 1e3 * erg["varianten"][var]["H2_gesamt_kg"] / erg["varianten"][var]["E_antrieb_kWh"]
    a_, n_ = erg["varianten"]["alt"], erg["varianten"]["neu"]
    erg["ersparnis_kg"] = a_["H2_gesamt_kg"] - n_["H2_gesamt_kg"]
    erg["ersparnis_rel"] = erg["ersparnis_kg"] / a_["H2_gesamt_kg"]
    json.dump(erg, open(os.path.join(HIER, name + ".json"), "w"), indent=1, ensure_ascii=False)

    t = np.cumsum([0] + list(dauer))
    fig, ax = plt.subplots(5, 1, figsize=(10, 13), sharex=True)
    def stufe(a, w, **kw): a.step(t, list(w) + [w[-1]], where="post", **kw)
    for k, ph in enumerate(M):
        for a in ax:
            if k % 2: a.axvspan(t[k], t[k + 1], color="#eee", zorder=0)
        ax[0].text(0.5 * (t[k] + t[k + 1]), 1.02 if k != 1 else 1.12, ph[0].replace("Warteschleife", "Warte-\nschleife").replace("Landung/Rollen", "Landung"),
                   transform=ax[0].get_xaxis_transform(), ha="center", va="bottom", fontsize=7)
    stufe(ax[0], h, color="#555", lw=1.8); ax[0].set_ylabel("Höhe [m]"); ax[0].set_ylim(-200, 4400)
    a2 = ax[0].twinx(); stufe(a2, V * 3.6, color="#2e86c1", ls="--"); a2.set_ylabel("Fluggeschw. [km/h]", color="#2e86c1")
    stufe(ax[1], Pb, color="k", lw=2.2, label="Bedarf Antrieb (Vorgabe)")
    for var, ls in (("alt", "--"), ("neu", "-")):
        v = R[var]; c = FARBE[var]
        stufe(ax[1], v["P_el_kW"], color=c, lw=1.6, ls=ls, label="P_el Stack " + var)
        stufe(ax[2], v["P_verdichter_kW"], color=c, lw=1.6, ls=ls, label="Verdichter " + var)
        stufe(ax[2], v["P_luefter_kW"], color=c, lw=1.0, ls=":", label="Kühlerlüfter " + var)
        stufe(ax[3], v["m_H2_gesamt_kg_h"], color=c, lw=1.6, ls=ls, label="H₂ %s: %.2f kg" % (var, erg["varianten"][var]["H2_gesamt_kg"]))
        stufe(ax[4], v["lambda_min"], color=c, lw=1.6, ls=ls, label="λ im schlechtesten Kanal " + var)
    ax[1].axhline(55, c="grey", ls=":", lw=0.8); ax[1].text(0.5, 56, "Stackgrenze 55 kW", fontsize=7, color="grey")
    if a_["defizit_max_kW"] > 0.1:
        k = int(np.argmax(R["alt"]["defizit_kW"]))
        ax[1].annotate("alt: %.1f kW fehlen beim %s" % (a_["defizit_max_kW"], M[k][0]), (t[k + 1], 54), (t[k + 1] + 14, 51),
                       arrowprops=dict(arrowstyle="->", color=FARBE["alt"]), fontsize=8, color=FARBE["alt"], va="center")
    a3 = ax[3].twinx()
    for var, ls in (("alt", "--"), ("neu", "-")):
        a3.plot(t, np.cumsum([0] + [p["m_H2_kg"] for p in erg["varianten"][var]["phasen"]]), color=FARBE[var], lw=0.9, ls=ls)
    a3.set_ylabel("H₂ kumuliert [kg]")
    ax[4].axhline(1.5, c="grey", ls=":"); ax[4].text(1, 1.52, "Richtwert O₂-Mangel", fontsize=7, color="grey"); ax[4].set_ylim(1.0, 2.2)
    tit = ["(a) Flugprofil (Annahme)", "(b) Leistung: Bedarf des Antriebs und dafür nötige Stackleistung",
           "(c) Eigenbedarf: Verdichter und Kühlerlüfter (Staudruck hilft im Flug)",
           "(d) Wasserstoffverbrauch inkl. Durchtritt durch die Membran", "(e) Luftversorgung im schlechtesten Kanal (FluidX3D)"]
    for a, tt in zip(ax, tit):
        a.set_title(tt, fontsize=9, loc="left", pad=26 if a is ax[0] else 6); a.grid(alpha=.3)
        if a is not ax[0]: a.legend(fontsize=7, loc="upper right", ncol=2)
    for a, yl in zip(ax[1:], ["kW", "kW", "H₂ [kg/h]", "λ_min [–]"]): a.set_ylabel(yl)
    ax[-1].set_xlabel("Zeit [min]"); ax[-1].set_xlim(0, t[-1])
    fig.suptitle("Verbrauch alt gegen neu (Surrogate), ISA%s: H₂ %.2f → %.2f kg (%+.1f %%)" % (
        "%+.0f K" % dT if dT else "", a_["H2_gesamt_kg"], n_["H2_gesamt_kg"], -100 * erg["ersparnis_rel"]), fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.98)); fig.savefig(os.path.join(HIER, name + ".png"), dpi=130); plt.close(fig)
    if dT == 0.0:
        verbrauch_karten()
    return dict(H2_alt_kg=round(a_["H2_gesamt_kg"], 3), H2_neu_kg=round(n_["H2_gesamt_kg"], 3),
                ersparnis_proz=round(100 * erg["ersparnis_rel"], 2), defizit_alt_kW=round(a_["defizit_max_kW"], 2),
                defizit_neu_kW=round(n_["defizit_max_kW"], 2))


def verbrauch_karten(V_flug=70.0):
    """Spezifischer Verbrauch g H2 je kWh Antrieb ueber Antriebsleistung und Hoehe, alt / neu / Differenz."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    Pb = np.linspace(8, 45, 38); H = np.linspace(0, 7620, 32); PP, HH = np.meshgrid(Pb, H)
    spez, defi = {}, {}
    for var in ("alt", "neu"):
        v = netto_punkt(var, PP.ravel(), HH.ravel(), 0.0, V_flug)
        spez[var] = (1e3 * v["m_H2_gesamt_kg_h"] / PP.ravel()).reshape(PP.shape)
        defi[var] = (v["defizit_kW"] > 0.1).reshape(PP.shape)
    fig, axs = plt.subplots(1, 3, figsize=(16, 4.8))
    lev = np.arange(50, 78, 2)
    for ax, var in zip(axs[:2], ("alt", "neu")):
        c = ax.contourf(PP, HH, np.where(defi[var], np.nan, spez[var]), lev, cmap="viridis"); fig.colorbar(c, ax=ax, label="g H₂ / kWh Antrieb")
        if defi[var].any(): ax.contourf(PP, HH, defi[var].astype(float), [0.5, 1.5], colors="none", hatches=["//"])
        ax.set_title("%s: spezifischer Verbrauch%s" % (var, " (schraffiert: 55 kW reichen nicht)" if defi[var].any() else ""), fontsize=9)
    d = 100 * (spez["neu"] - spez["alt"]) / spez["alt"]
    ok = ~(defi["alt"] | defi["neu"])
    c = axs[2].contourf(PP, HH, np.where(ok, d, np.nan), np.arange(-8, 2.5, 1), cmap="RdYlGn_r"); fig.colorbar(c, ax=axs[2], label="neu gegen alt [%]")
    axs[2].set_title("Differenz: negativ = neu braucht weniger", fontsize=9)
    for ax in axs: ax.set_xlabel("Antriebsleistung [kW]"); ax.set_ylabel("Flughöhe [m]")
    fig.suptitle("H₂-Verbrauch je kWh Antriebsenergie aus den Surrogaten (ISA, %.0f km/h, Stack 80 °C, inkl. Verdichter, Lüfter, Durchtritt)" % (V_flug * 3.6), fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(HIER, "verbrauch_karten.png"), dpi=130); plt.close(fig)
    return dict(diff_min=float(np.nanmin(np.where(ok, d, np.nan))), diff_max=float(np.nanmax(np.where(ok, d, np.nan))))


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("doe"); d.add_argument("--n", type=int, default=300); d.add_argument("--prozesse", type=int, default=6)
    t = sub.add_parser("trainiere"); sub.add_parser("karte"); sub.add_parser("missionsbild")
    vb = sub.add_parser("verbrauch"); vb.add_argument("--dT_isa_K", type=float, default=0.0); vb.add_argument("--name", default="verbrauch_alt_neu")
    for q in (d, t): q.add_argument("--variante", default="alt", choices=list(vm.VARIANTEN))
    m = sub.add_parser("mission"); m.add_argument("--T_stack_C", type=float, default=80.0); m.add_argument("--dT_isa_K", type=float, default=0.0)
    m.add_argument("--rh_ein", type=float, default=0.5); m.add_argument("--name", default="mission")
    v = sub.add_parser("vorhersage")
    for k, (lo, hi, e, t) in vm.PARAMETER.items(): v.add_argument("--" + k, type=float, default=0.5 * (lo + hi))
    v.add_argument("--pruefen", action="store_true"); v.add_argument("--variante", default="alt", choices=list(vm.VARIANTEN))
    a = ap.parse_args()
    if a.cmd == "doe": r = doe(a.n, a.prozesse, a.variante)
    elif a.cmd == "trainiere": r = trainiere(a.variante)
    elif a.cmd == "verbrauch": r = verbrauch(a.dT_isa_K, a.name)
    elif a.cmd == "mission": r = mission(a.T_stack_C, a.rh_ein, a.dT_isa_K, a.name)
    elif a.cmd == "karte": r = karte()
    elif a.cmd == "missionsbild": r = missionsbild()
    else:
        x = [getattr(a, k) for k in PARAM]
        t0 = time.time(); p = vorhersage(x, a.variante); dt = time.time() - t0
        r = {z: round(float(p[z][0]), 4) for z in p if not z.endswith("_sd")}
        r["dauer_ms"] = round(dt * 1e3, 1)
        if a.pruefen:
            echt = vm.rechne(*x, variante=a.variante)
            r["pruefung"] = {z: dict(surrogat=r[z], voll=round(float(echt[z]), 4)) for z in ZIELE}
    print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
