#!/usr/bin/env python3
"""Anschauliche Membranbilder (User-Frage 26.10.: "Sehe ich die gesamte Membran? Sie muss doch eingespannt sein").

1) querschnitt_erklaert.png : Lage des Schnitts in der Zelle (Draufsicht) + Querschnitt ueber 3 Teilungen mit
   Bipolarplatten-Stegen (Einspannung), Schichten, Verformung UEBERHOEHT, Spannung in der Membran.
2) draufsicht_membran.png   : GANZE Membran (Draufsicht, ebener Spannungszustand), Rand in der Dichtung eingespannt,
   Feuchte entlang der Kanaele aus dem Betriebspunkt (trocken am Lufteintritt -> nass am Austritt).
   Grenzfall "GDL haelt nicht" (Membran nur am Rand gehalten). Der Querschnitt ist der andere Grenzfall (ueberall gehalten).
   Streifen unter der Dichtung (10 mm, ausserhalb der aktiven Flaeche): kein Gas, kein Produktwasser -> bleibt im
   Montagezustand (a = 0,5, quillt nicht). v1 liess ihn mitquellen -> kein Uebergang an der Dichtungskante (User-Hinweis).
    .venv/bin/python sim/membran/membran_ansicht.py [--fall fl100]
"""
import argparse, json, math, os, sys
import numpy as np
import scipy.sparse as sp, scipy.sparse.linalg as spl
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.collections import PolyCollection

HIER = os.path.dirname(os.path.abspath(__file__)); PROJ = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, HIER); sys.path.insert(0, os.path.join(PROJ, "sim", "betriebspunkt"))
import membran_fem as mf
import betriebspunkt as bpm

ap = argparse.ArgumentParser(); ap.add_argument("--fall", default="fl100"); ap.add_argument("--membran", default="nr211")
ap.add_argument("--h_mm", type=float, default=0.5, help="Elementgroesse Draufsicht")
a = ap.parse_args()
SUF = "" if a.membran == "nr211" else "_" + a.membran     # v1-Dateinamen bleiben unverändert
bp = json.load(open(os.path.join(PROJ, "sim", "betriebspunkt", "ergebnis.json")))[a.fall]
M = mf.MEMBRANEN[a.membran]

# ------------------------------------------------------------------ 1) Querschnitt erklaert
lf = mf.lastfall(a.membran, 80.0, 1.0, 0.06, bp["membran"]["dp_anode_kathode_ein_kPa"] * 1e-3)
xs, ys, u, s = lf["_felder"]; nx = len(xs) - 1
tg, tm = mf.GDL["dicke_mm"], M["dicke_mm"]; H = ys[-1]
vm = mf.von_mises(s[:, 2], s[:, 3], s[:, 4], s[:, 5])
fig = plt.figure(figsize=(13, 9))
g = fig.add_gridspec(3, 2, height_ratios=[1.15, 1.5, 0.9], width_ratios=[1, 1.5])
# a) Draufsicht der Zelle mit Schnittlage
ax = fig.add_subplot(g[0, 0])
ax.add_patch(Rectangle((-190, -70), 380, 140, fc="#d9d9d9", ec="k", lw=1))
ax.add_patch(Rectangle((-150, -50), 300, 110, fc="#8c2d19", alpha=0.25, ec="#8c2d19", lw=1.2, ls="--"))
ax.text(-185, -66, "Dichtung / Rand: Membran hier eingespannt", fontsize=7, color="#8c2d19")
for k in range(50):
    y0 = -50 + 2 * k + 0.5
    ax.add_patch(Rectangle((-140, y0), 280, 1.0, fc="#2a6fb0", ec="none", alpha=0.55))
for (x0, y0, w, h, t, c) in [(-180, 20, 30, 40, "Luft ein", "#2a6fb0"), (150, 20, 30, 40, "Luft aus", "#2a6fb0"),
                              (-180, -60, 30, 24, "H₂ aus", "#d4a017"), (150, -60, 30, 24, "H₂ ein", "#d4a017"),
                              (-180, -12, 30, 24, "Kühl.", "#27ae60"), (150, -12, 30, 24, "Kühl.", "#27ae60")]:
    ax.add_patch(Rectangle((x0, y0), w, h, fc=c, alpha=0.5, ec="k", lw=0.5)); ax.text(x0 + w / 2, y0 + h / 2, t, ha="center", va="center", fontsize=6)
ax.plot([0, 0], [-52, 52], "r-", lw=2); ax.annotate("Schnitt A–A\n(quer zu den Kanälen)", (0, 52), (40, 62), fontsize=7, color="r",
                                                      arrowprops=dict(arrowstyle="->", color="r"))
ax.set_xlim(-195, 195); ax.set_ylim(-72, 75); ax.set_aspect("equal"); ax.set_title("Draufsicht Zelle (Schnittlage A–A), 50 Luftkanäle", fontsize=9)
ax.set_xlabel("mm", fontsize=7); ax.tick_params(labelsize=6)
# b) Erklaerung Schichtaufbau
ax = fig.add_subplot(g[0, 1]); ax.axis("off")
ax.text(0, 0.95, "Was rechnet das Modell?", fontsize=11, weight="bold", va="top")
ax.text(0, 0.78, "• Schnitt A–A durch die Zelle, quer zu den Kanälen. Gerechnet wird EINE Teilung\n"
        "  (½ Steg + ½ Kanal = 1 mm); links/rechts Symmetrie = die Teilung wiederholt sich 50×.\n"
        "• Schichten: Bipolarplatte (Steg, starr) | GDL 190 µm | Membran %d µm | GDL 190 µm | Bipolarplatte.\n"
        "• Einspannung: die Stege der Bipolarplatten pressen GDL + Membran zusammen (60 µm Verpressung,\n"
        "  ≈1,25 MPa) und halten sie durch Haftung fest. In Kanalrichtung (senkrecht zum Bild) ist die\n"
        "  Membran ebenfalls gehalten (ebener Dehnungszustand).\n"
        "• Last: die Membran will beim Befeuchten um %.1f %% wachsen (λ 3,5 → 14) — sie darf nicht.\n"
        "  Folge: Druckspannung in der Ebene ≈ E·ε/(1−ν). Die GDL ist in der Ebene sehr steif (3 GPa)." %
        (round(tm * 1000), 100 * lf["eps_eigen"]), fontsize=8, va="top", family="sans-serif")
# c) Querschnitt ueber 3 Teilungen, verformt (ueberhoeht)
ax = fig.add_subplot(g[1, :])
fak = 4.0
def element_polys(dx_off, spiegel):
    P, W = [], []
    for k in range(len(s)):
        j, i = divmod(k, nx)
        nd = [j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i]
        xy = np.array([[xs[n % (nx + 1)], ys[n // (nx + 1)]] for n in nd]) + fak * u[nd]
        if spiegel: xy[:, 0] = -xy[:, 0]
        xy[:, 0] += dx_off
        P.append(xy); W.append(vm[k])
    return P, W
P, W = [], []
for k in range(3):        # Teilung = 2 mm: [Steg | Kanal | Steg] gespiegelt aneinandergesetzt
    for off, sp_ in ((2 * k, False), (2 * k + 2, True)):
        p, w = element_polys(off, sp_); P += p; W += w
pc = PolyCollection(P, array=np.array(W), cmap="turbo", edgecolor="none"); ax.add_collection(pc)
cb = fig.colorbar(pc, ax=ax, pad=0.01); cb.set_label("von Mises [MPa]")
for k in range(4):        # Stege der Bipolarplatten (Steg-Mitten bei 0, 2, 4, 6 mm, Breite 1 mm)
    xc = 2 * k
    for (y0, h) in ((-0.12, 0.12), (H - fak * 0.06, 0.12)):
        ax.add_patch(Rectangle((xc - 0.5, y0), 1.0, h, fc="#9e9e9e", ec="k", hatch="////", lw=0.6))
    ax.annotate("", (xc, H - fak * 0.06 + 0.005), (xc, H - fak * 0.06 + 0.16), arrowprops=dict(arrowstyle="->", lw=1.2))
    ax.annotate("", (xc, -0.005), (xc, -0.16), arrowprops=dict(arrowstyle="->", lw=1.2))
for k in range(3):
    ax.text(2 * k + 1, H + 0.02, "Kanal (Luft)", ha="center", fontsize=7, color="#2a6fb0")
    ax.text(2 * k + 1, -0.07, "Kanal (H₂)", ha="center", fontsize=7, color="#b8860b")
ax.text(0, H + 0.13, "Steg BPP (Einspannung)", ha="center", fontsize=7)
ax.text(6.55, tg + tm / 2, "← Membran", fontsize=8, va="center"); ax.text(6.55, tg / 2, "← GDL Anode", fontsize=7, va="center")
ax.text(6.55, tg + tm + tg / 2, "← GDL Kathode", fontsize=7, va="center")
ax.set_xlim(-0.6, 7.3); ax.set_ylim(-0.25, H + 0.25); ax.set_aspect(2.5)
ax.set_xlabel("x quer zu den Kanälen [mm]"); ax.set_ylabel("Dicke y [mm] (2,5× gestreckt)")
ax.set_title("Schnitt A–A, Betrieb nass 80 °C: Verformung %.0f× überhöht (GDL unter den Stegen gestaucht, im Kanal frei)" % fak, fontsize=9)
# d) Spannungsverlauf in der Membranmitte
ax = fig.add_subplot(g[2, :])
m = (s[:, 1] > tg) & (s[:, 1] < tg + tm)
xm = s[m, 0]
for kk, lab, c in ((2, "σx quer zu den Kanälen", "#2a6fb0"), (4, "σz in Kanalrichtung", "#c05a1c"), (3, "σy durch die Dicke", "#27ae60")):
    xx, yy = [], []
    for k in range(3):
        for off, sg in ((2 * k, 1), (2 * k + 2, -1)):
            xx += list(off + sg * xm); yy += list(s[m, kk])
    o = np.argsort(xx); ax.plot(np.array(xx)[o], np.array(yy)[o], ".", ms=2, color=c, label=lab)
ax.axhline(-lf["sy_MPa"], c="k", ls=":"); ax.text(6.1, -lf["sy_MPa"] + 0.4, "−Fließgrenze %.1f MPa" % lf["sy_MPa"], fontsize=7)
for k in range(4): ax.axvspan(2 * k - 0.5, 2 * k + 0.5, color="#9e9e9e", alpha=0.15)
ax.set_xlim(-0.6, 7.3); ax.set_xlabel("x [mm] (grau = unter Steg)"); ax.set_ylabel("σ Membran [MPa]")
ax.set_title("Membran (%s): σ_vM ≈ %.0f MPa, %.1f× über der Fließgrenze %.1f MPa → sie fließt (bleibende Verformung)"
             % (M["text"].split(",")[0], lf["vm_max"], lf["vm_max"] / lf["sy_MPa"], lf["sy_MPa"]), fontsize=9)
ax.legend(fontsize=7, ncol=3, loc="lower left"); ax.grid(alpha=.3)
fig.tight_layout(); fig.savefig(os.path.join(HIER, "querschnitt_erklaert%s.png" % SUF), dpi=140); plt.close(fig)

# ------------------------------------------------------------------ 2) Draufsicht ganze Membran
# Feuchte entlang der Kanaele: Wasserdampf nimmt linear mit dem Strom zu, T_Kuehl 70 -> 80 °C
lk = bp["luftkette"]; ak = 280.0
def a_wasser(x_mm):
    s_ = np.clip((x_mm + 140) / ak, 0, 1)
    T = 70 + 10 * s_
    p = bp["annahmen"]["p_kathode_ein_bar"] * 1e5
    n_tr = 1.0; x_o2 = 0.2095; lam = bp["annahmen"]["lambda_kathode"]
    pv_ein = lk["rh_ein"] * bpm.p_sat_Pa(lk["T_stack_ein_C"])
    n_w0 = pv_ein / (p - pv_ein)                           # mol H2O je mol trockene Luft am Eintritt
    n_prod = 2 * x_o2 / lam * s_                            # Produktwasser (2 H2O je O2)
    n_o2 = x_o2 * (1 - s_ / lam)
    n_ges = (1 - x_o2) + n_o2 + n_w0 + n_prod
    pv = (n_w0 + n_prod) / n_ges * p
    return np.minimum(pv / np.array([bpm.p_sat_Pa(t) for t in np.atleast_1d(T)]), 1.0), T
LX, LY, rand = 300.0, 120.0, 10.0      # Membranzuschnitt (aktiv 280 x 100 + 10 mm bis zur Dichtung)
nxe, nye = int(round(LX / a.h_mm)), int(round(LY / a.h_mm))
X = np.linspace(-LX / 2, LX / 2, nxe + 1); Y = np.linspace(-LY / 2, LY / 2, nye + 1)
nn = (nxe + 1) * (nye + 1); nid = lambda i, j: j * (nxe + 1) + i
xc_e = 0.5 * (X[:-1] + X[1:]); yc_e = 0.5 * (Y[:-1] + Y[1:]); aw_e, T_e = a_wasser(xc_e)
lam_ref = mf.lam_springer(0.5)
aktiv = lambda x, y: abs(x) < ak / 2 and abs(y) < 50.0
ri, ci, vv = [], [], []; Fv = np.zeros(2 * nn)
gp = np.array([-1, 1]) / math.sqrt(3); info = []
for j in range(nye):
    for i in range(nxe):
        T = float(T_e[i])
        aw = float(aw_e[i]) if aktiv(xc_e[i], yc_e[j]) else 0.5      # unter der Dichtung: Montagezustand
        mw = mf.membran_werte(a.membran, T, aw); E, nu = mw["E"], mw["nu"]
        e0 = mf.eps_quell(mf.lam_springer(aw), f_ebene=M["f_quell_ebene"]) - mf.eps_quell(lam_ref, f_ebene=M["f_quell_ebene"]) + M["alpha_th"] * (T - 25)
        D = E / (1 - nu ** 2) * np.array([[1, nu, 0], [nu, 1, 0], [0, 0, (1 - nu) / 2]])   # ebener Spannungszustand
        xe = np.array([X[i], X[i + 1], X[i + 1], X[i]]); ye = np.array([Y[j], Y[j], Y[j + 1], Y[j + 1]])
        nd = [nid(i, j), nid(i + 1, j), nid(i + 1, j + 1), nid(i, j + 1)]
        ke = np.zeros((8, 8)); fe = np.zeros(8)
        for xi in gp:
            for et in gp:
                dN = 0.25 * np.array([[-(1 - et), (1 - et), (1 + et), -(1 + et)], [-(1 - xi), -(1 + xi), (1 + xi), (1 - xi)]])
                J = dN @ np.c_[xe, ye]; dNx = np.linalg.solve(J, dN); w = np.linalg.det(J)
                B = np.zeros((3, 8)); B[0, 0::2] = dNx[0]; B[1, 1::2] = dNx[1]; B[2, 0::2] = dNx[1]; B[2, 1::2] = dNx[0]
                ke += B.T @ D @ B * w; fe += B.T @ D @ np.array([e0, e0, 0]) * w
        dofs = np.array([[2 * n, 2 * n + 1] for n in nd]).ravel()
        np.add.at(Fv, dofs, fe); ri.append(np.repeat(dofs, 8)); ci.append(np.tile(dofs, 8)); vv.append(ke.ravel())
        info.append((nd, D, e0, xe, ye, mw["sy"]))
K = sp.coo_matrix((np.concatenate(vv), (np.concatenate(ri), np.concatenate(ci))), shape=(2 * nn, 2 * nn))
fest = set()
for i in range(nxe + 1):
    for j in (0, nye): fest |= {2 * nid(i, j), 2 * nid(i, j) + 1}
for j in range(nye + 1):
    for i in (0, nxe): fest |= {2 * nid(i, j), 2 * nid(i, j) + 1}
fest = np.array(sorted(fest)); frei = np.setdiff1d(np.arange(2 * nn), fest)
K = K.tocsr(); uu = np.zeros(2 * nn); uu[frei] = spl.spsolve(K[frei][:, frei].tocsc(), Fv[frei])
S = []
for (nd, D, e0, xe, ye, sy) in info:
    ue = uu[np.array([[2 * n, 2 * n + 1] for n in nd]).ravel()]
    dN = 0.25 * np.array([[-1, 1, 1, -1], [-1, -1, 1, 1]]); J = dN @ np.c_[xe, ye]; dNx = np.linalg.solve(J, dN)
    B = np.zeros((3, 8)); B[0, 0::2] = dNx[0]; B[1, 1::2] = dNx[1]; B[2, 0::2] = dNx[1]; B[2, 1::2] = dNx[0]
    sg = D @ (B @ ue - np.array([e0, e0, 0])); S.append((*sg, sy))
S = np.array(S).reshape(nye, nxe, 4)
vm2 = np.sqrt(S[..., 0] ** 2 - S[..., 0] * S[..., 1] + S[..., 1] ** 2 + 3 * S[..., 2] ** 2)
smax = np.maximum(S[..., 0], S[..., 1])     # groesste Normalspannung (Zug > 0)
fig, axs = plt.subplots(4, 1, figsize=(11, 14))
ext = [-LX / 2, LX / 2, -LY / 2, LY / 2]
axs[0].plot(xc_e + 0, aw_e, label="Wasseraktivität a (Kathode)"); axs[0].set_ylabel("a [-]")
ax2 = axs[0].twinx(); ax2.plot(xc_e, T_e, "r--", label="T [°C]"); ax2.set_ylabel("T [°C]", color="r")
axs[0].set_title("Feuchte entlang der Kanäle (%s): Lufteintritt links trocken, ab x ≈ %.0f mm gesättigt" % (bp["beschreibung"], xc_e[np.argmax(aw_e >= 0.999)]))
axs[0].set_xlim(-LX / 2, LX / 2); axs[0].grid(alpha=.3)
im = axs[1].imshow(S[..., 0], origin="lower", extent=ext, cmap="RdBu_r", vmin=-np.abs(S[..., 0]).max(), vmax=np.abs(S[..., 0]).max())
fig.colorbar(im, ax=axs[1], label="σx [MPa] (rot = Zug, blau = Druck)")
axs[1].set_title("Draufsicht ganze Membran, ringsum in der Dichtung eingespannt — σx in Kanalrichtung")
im = axs[2].imshow(vm2 / S[..., 3], origin="lower", extent=ext, cmap="turbo")
fig.colorbar(im, ax=axs[2], label="σ_vM / σ_F (>1: fließt)")
axs[2].set_title("Ausnutzung von Mises / Fließgrenze (Grenzfall: GDL hält die Membran nicht, nur der Rand)")
for ax in axs[1:3]:
    ax.add_patch(Rectangle((-LX / 2, -LY / 2), LX, LY, fill=False, ec="k", lw=3))
    ax.add_patch(Rectangle((-140, -50), 280, 100, fill=False, ec="w", lw=1, ls="--"))
    ax.text(-LX / 2 + 2, LY / 2 - 8, "eingespannt (Dichtung)", fontsize=7, color="k", backgroundcolor="w")
    ax.text(-138, -48, "aktive Fläche", fontsize=7, color="w")
    ax.annotate("Luft ein", (-150, 40), (-148, 35), fontsize=7, color="k"); ax.set_xlabel("x [mm] (Kanalrichtung)"); ax.set_ylabel("y [mm]")
ix = int(np.argmin(abs(xc_e - 100.0)))          # Schnitt quer zu den Kanaelen im nassen Bereich
for k_, lab in ((0, "σx (Kanalrichtung)"), (1, "σy (quer)"), (2, "τxy (Schub)")):
    axs[3].plot(yc_e, S[:, ix, k_], label=lab)
axs[3].plot(yc_e, -S[:, ix, 3], "k:", label="−Fließgrenze")
for yy in (-50, 50): axs[3].axvline(yy, c="grey", ls="--")
axs[3].text(51, axs[3].get_ylim()[0] * 0.9 if axs[3].get_ylim()[0] < 0 else 0, "Dichtung", fontsize=8)
axs[3].text(-59, 0.5, "Dichtung", fontsize=8)
axs[3].set_xlim(-LY / 2, LY / 2); axs[3].set_xlabel("y [mm] (quer zu den Kanälen)"); axs[3].set_ylabel("σ [MPa]")
axs[3].set_title("Schnitt bei x = 100 mm über die gestrichelte Linie: Sprung an der Kante der aktiven Fläche")
axs[3].legend(fontsize=8, ncol=4); axs[3].grid(alpha=.3)
fig.tight_layout(); fig.savefig(os.path.join(HIER, "draufsicht_membran%s.png" % SUF), dpi=130); plt.close(fig)
jm, im_ = np.unravel_index(np.argmax(vm2 / S[..., 3]), vm2.shape)
erg = dict(querschnitt=dict(vm_max=lf["vm_max"], sy=lf["sy_MPa"]),
           draufsicht=dict(a_ein=float(aw_e[0]), x_gesaettigt_mm=float(xc_e[np.argmax(aw_e >= 0.999)]),
                           sx_min=float(S[..., 0].min()), sx_max=float(S[..., 0].max()), sy_min=float(S[..., 1].min()),
                           ausnutzung_max=float((vm2 / S[..., 3]).max()), ausnutzung_min=float((vm2 / S[..., 3]).min()),
                           ort_max_mm=[float(xc_e[im_]), float(yc_e[jm])], tau_max=float(np.abs(S[..., 2]).max()),
                           h_mm=a.h_mm))
json.dump(erg, open(os.path.join(HIER, "ansicht_%s.json" % a.membran), "w"), indent=1)
print(json.dumps(erg))
