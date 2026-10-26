#!/usr/bin/env python3
"""Einzelkanal 1 x 0,4 mm bei REALER Re (FluidX3D, 25 µm Gitter): Reibung f*Re und thermischer Einlauf
der Kathodenluft (Temperatur des Luftgemisches). Ergaenzt die Plattenlaeufe (dort Re_lbm << Re_real).

    .venv/bin/python sim/gas/kanal_thermisch.py [--laenge_mm 30] [--fall fl100]
Ergebnis: sim/gas/laeufe/kanal_re<Re>/ergebnis.json + kanal_thermisch.png; letzte stdout-Zeile = JSON.
Wandtemperatur: wandnahe Fluidlage als TYPE_T (TYPE_S|TYPE_T an Festkoerpern wirkt adiabat, B-BZ-005).
"""
import argparse, json, os, sys
import numpy as np
from string import Template

HIER = os.path.dirname(os.path.abspath(__file__)); PROJ = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, HIER)
import lauf_fluidx3d as lf

ap = argparse.ArgumentParser()
ap.add_argument("--laenge_mm", type=float, default=30.0); ap.add_argument("--dx_mm", type=float, default=0.025)
ap.add_argument("--u", type=float, default=0.05); ap.add_argument("--schritte", type=int, default=0); ap.add_argument("--fall", default="fl100")
ap.add_argument("--t_bpp", type=float, default=80.0); ap.add_argument("--t_gdl", type=float, default=83.0)
a = ap.parse_args()
bp = json.load(open(os.path.join(PROJ, "sim", "betriebspunkt", "ergebnis.json")))[a.fall]
k = bp["kanal"]; Re = k["Re"]; Pr = k["Pr"]; dx = a.dx_mm
nyi, nzi = int(round(1.0 / dx)), int(round(0.4 / dx))
dh = 2 * nyi * nzi / (nyi + nzi)
nu = a.u * dh / Re; alpha = nu / Pr
nx = int(round(a.laenge_mm / dx)); schritte = a.schritte or int(2.5 * nx / a.u)
aus = os.path.join(HIER, "laeufe", "kanal_re%d" % round(Re)); os.makedirs(aus, exist_ok=True)
x_heiz = int(round(1.0 / dx))
code = Template(open(os.path.join(HIER, "kanal_vorlage.cpp")).read()).substitute(
    NX="%du" % nx, NY="%du" % (nyi + 2), NZ="%du" % (nzi + 2), NU="%.7ff" % nu, ALPHA="%.7ff" % alpha, U="%.5ff" % a.u,
    SCHRITTE="%dull" % schritte, AUS=aus, T_EIN="%.2ff" % bp["luftkette"]["T_stack_ein_C"], X_HEIZ="%du" % (x_heiz if a.t_bpp > 0 else 10 * nx),
    DRHO="%.6ff" % (3 * k["fRe"] * nu * a.u * nx / (2 * dh ** 2)), T_GDL="%.2ff" % a.t_gdl, T_BPP="%.2ff" % a.t_bpp)
lf.FX = os.path.join(HIER, "fluidx3d_kanal")
log = lambda m: print(m, flush=True)
f = dict(subgrid=False, trt=True)
lf.uebersetzen(code, f, log)
lf.rechnen(aus, log)

d = np.genfromtxt(os.path.join(aus, "kanal.csv"), delimiter=",", names=True)
x_mm = (d["x"] - x_heiz) * dx
tl = lambda t: 75.0 + 50.0 * (t - 1.0)
Tm = tl(d["T_misch_lbm"]); Tk = tl(d["T_misch_kern_lbm"])
# Reibung im voll entwickelten Bereich (letzte 40 %, ohne Auslassrand)
m = (x_mm > 0.55 * a.laenge_mm) & (x_mm < 0.95 * a.laenge_mm)
dpdx = -np.polyfit(d["x"][m], d["rho_mittel"][m] / 3.0, 1)[0]
um = d["u_mittel"][m].mean()
fRe = 2 * dpdx * dh ** 2 / (nu * um)
# Wand-Mitteltemperatur (Umfangsgewichtet: BPP 3 Seiten = 1,8 mm, GDL 1 Seite = 1,0 mm)
Tw = (1.8 * a.t_bpp + 1.0 * a.t_gdl) / 2.8
T_end = float(Tm[-2])
def lauflaenge(dK):
    i = np.where((x_mm > 0) & (np.abs(Tw - Tm) < dK))[0]
    return float(x_mm[i[0]]) if len(i) else None
# lokale Nusselt-Zahl aus Energiebilanz: Nu = u D^2/(4 alpha) * dTm/dx / (Tw - Tm) (D, x in Zellen)
dT = np.gradient(Tm, d["x"])
Nu = um * dh ** 2 / (4 * alpha) * dT / np.maximum(Tw - Tm, 1e-3)
Nu_end = float(np.median(Nu[(x_mm > 10) & (x_mm < 0.9 * a.laenge_mm) & (Tw - Tm > 0.2)])) if np.any((x_mm > 10) & (Tw - Tm > 0.2)) else None
v_phys = k["v_m_s"]
erg = dict(Re=Re, Pr=Pr, dx_mm=dx, gitter=[nx, nyi + 2, nzi + 2], tau=3 * nu + 0.5, Ma=a.u * 3 ** 0.5, schritte=schritte,
           fRe_lbm=float(fRe), fRe_analytisch=k["fRe"], fRe_abweichung=float(fRe / k["fRe"] - 1),
           T_ein_C=bp["luftkette"]["T_stack_ein_C"], T_bpp_C=a.t_bpp, T_gdl_C=a.t_gdl, T_wand_mittel_C=Tw,
           T_misch_1mm_C=float(np.interp(1, x_mm, Tm)), T_misch_3mm_C=float(np.interp(3, x_mm, Tm)),
           T_misch_10mm_C=float(np.interp(10, x_mm, Tm)), T_misch_ende_C=T_end,
           L_1K_mm=lauflaenge(1.0), L_0_2K_mm=lauflaenge(0.2), L_therm_analytisch_mm=k["L_therm_mm"],
           Nu_hinten=Nu_end, Nu_analytisch_H1=4.44,
           verweilzeit_ms_1K=(lauflaenge(1.0) or 0) * 1e-3 / v_phys * 1e3)
json.dump(erg, open(os.path.join(aus, "ergebnis.json"), "w"), indent=1)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
q = np.loadtxt(os.path.join(aus, "querschnitt.csv")); uq, tq = q[:, 0::2], tl(q[:, 1::2])
fig, ax = plt.subplots(1, 3, figsize=(13, 3.6), gridspec_kw=dict(width_ratios=[1.6, 1, 1]))
ax[0].plot(x_mm, Tm, label="Mischtemperatur Gemisch"); ax[0].axhline(Tw, ls="--", c="gray", label="Wand-Mittel")
ax[0].axvline(k["L_therm_mm"], ls=":", c="r", label="L_th analytisch")
ax[0].set_xlabel("Lauflänge ab Heizbeginn [mm]"); ax[0].set_ylabel("T [°C]"); ax[0].legend(fontsize=8); ax[0].grid(alpha=.3)
ax[0].set_title("Thermischer Einlauf, Re=%.0f (FluidX3D)" % Re)
im = ax[1].imshow(uq[1:-1, 1:-1] / a.u * v_phys, origin="lower", extent=[0, 1, 0, .4], aspect="equal", cmap="viridis")
fig.colorbar(im, ax=ax[1], label="u [m/s]", shrink=.7); ax[1].set_title("Querschnitt u (x=3/4 L)"); ax[1].set_xlabel("y [mm]"); ax[1].set_ylabel("z [mm] (oben GDL)")
im = ax[2].imshow(tq[1:-1, 1:-1], origin="lower", extent=[0, 1, 0, .4], aspect="equal", cmap="inferno")
fig.colorbar(im, ax=ax[2], label="T [°C]", shrink=.7); ax[2].set_title("Querschnitt T"); ax[2].set_xlabel("y [mm]")
fig.tight_layout(); fig.savefig(os.path.join(aus, "kanal_thermisch.png"), dpi=140); plt.close(fig)
print(json.dumps({kk: (round(v, 3) if isinstance(v, float) else v) for kk, v in erg.items()}))
