#!/usr/bin/env python3
"""Membran-Festigkeit: 2D-Querschnitt (ebener Dehnungszustand) Steg/Kanal einer PEM-Zelle.

    .venv/bin/python sim/membran/membran_fem.py [--membran nr211|verstaerkt] [--fall fl100] [--isotrop]

Modell (halbe Teilung, x = quer zum Kanal, y = Dicke, z = Kanalrichtung, eps_z = 0):
    y: Anoden-GDL 190 µm | Membran 25 µm (NR-211) bzw. 15 µm (ePTFE-verstaerkt) | Kathoden-GDL 190 µm
    x: 0..0,5 mm Steg (BPP-Kontakt oben und unten), 0,5..1,0 mm Kanal (Gasdruck), Symmetrie bei x = 0 und 1
Lastfaelle (Bezug: Montage 25 °C / 50 % r.F.):
    LF1 Montage (Verpressung), LF2 Betrieb nass (80 °C, a = 1), LF3 Betrieb trocken (80 °C, a = Kathode ein),
    LF4 = LF2 + Druckdifferenz Anode->Kathode, LF5 Abstellen trocken (25 °C, 30 % r.F., Flugzeug im Hangar)
Danach: 1D-Zyklenmodell (elastisch-ideal-plastisch) fuer Feucht-Trocken-Wechsel -> Restzugspannung.
Ausgabe: sim/membran/ergebnis_<membran>.json + Bilder; letzte stdout-Zeile = JSON.

Werkstoffwerte: Richtwerte in der Groessenordnung von Kusoglu et al. 2006 (J. Power Sources 161:987, Nafion
NR-111); die Tabellenwerte E(T,r.F.) und Fliessgrenze sind NICHT Punkt fuer Punkt aus der Quelle uebernommen
und muessen gegen Quelle/Datenblatt geprueft werden. Springer-Isotherme (1991) fuer lambda(a). -> B-BZ-006.
"""
import argparse, json, math, os
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

HIER = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(os.path.dirname(HIER))

# ---- Werkstoffe -------------------------------------------------------------------------------
def lam_springer(a, T_C=80.0):
    a = min(max(a, 0.0), 1.0)
    return 0.043 + 17.81 * a - 39.85 * a**2 + 36.0 * a**3


def eps_quell(lam, V_w=18.0, V_m=1100 / 1.98, f_ebene=1.0):
    """Freie lineare Quelldehnung aus Volumenzunahme (isotrop) * Faktor fuer die Ebene."""
    return f_ebene * ((1 + lam * V_w / V_m) ** (1 / 3) - 1)


# E [MPa] und Fliessgrenze [MPa] ueber (T, r.F.) — Richtwerte (Groessenordnung Kusoglu 2006), gegen Quelle pruefen
_T = [25.0, 45.0, 65.0, 85.0]
_RH = [0.3, 0.5, 0.7, 0.9]
_E = np.array([[197, 178, 154, 119], [169, 150, 128, 98], [131, 115, 96, 78], [94, 82, 71, 61]])   # [T][RH]
_SY = np.array([[8.6, 7.9, 7.0, 6.1], [7.2, 6.6, 5.9, 5.0], [5.6, 5.1, 4.5, 3.9], [4.2, 3.8, 3.4, 3.0]])

def _bilin(tab, T, rh):
    T = min(max(T, _T[0]), _T[-1]); rh = min(max(rh, _RH[0]), _RH[-1])
    i = min(np.searchsorted(_T, T) - 1, 2); i = max(i, 0)
    j = min(np.searchsorted(_RH, rh) - 1, 2); j = max(j, 0)
    tx = (T - _T[i]) / (_T[i + 1] - _T[i]); ty = (rh - _RH[j]) / (_RH[j + 1] - _RH[j])
    return ((1 - tx) * (1 - ty) * tab[i, j] + tx * (1 - ty) * tab[i + 1, j] + (1 - tx) * ty * tab[i, j + 1]
            + tx * ty * tab[i + 1, j + 1])

MEMBRANEN = {
    "nr211": dict(dicke_mm=0.0254, f_E=1.0, f_sy=1.0, f_quell_ebene=1.0, alpha_th=1.23e-4,
                  text="Nafion NR-211, 25 µm, unverstaerkt"),
    "verstaerkt": dict(dicke_mm=0.015, f_E=2.2, f_sy=2.0, f_quell_ebene=0.35, alpha_th=0.6e-4,
                       text="PFSA ePTFE-verstaerkt, 15 µm (Gore-Select-Klasse, Richtwerte)"),
}

def membran_werte(m, T_C, rh):
    M = MEMBRANEN[m]
    return dict(E=M["f_E"] * _bilin(_E, T_C, rh), sy=M["f_sy"] * _bilin(_SY, T_C, rh), nu=0.40)


GDL = dict(Ex=3000.0, Ey=8.0, Gxy=4.0, nu_xz=0.10, nu_xy=0.05, nu_yz=0.0003, dicke_mm=0.190)  # Kohlepapier, verpresst


def C_orthotrop(Ex, Ey, Ez, nu_xy, nu_xz, nu_yz, Gxy):
    """3D-Steifigkeit (x,y,z) aus Nachgiebigkeit; nu_ij = -eps_j/eps_i bei Last in i."""
    S = np.array([[1 / Ex, -nu_xy / Ex, -nu_xz / Ex],
                  [-nu_xy / Ex, 1 / Ey, -nu_yz / Ey],
                  [-nu_xz / Ex, -nu_yz / Ey, 1 / Ez]])
    C3 = np.linalg.inv(S)
    return C3, Gxy


def C_isotrop(E, nu):
    lam = E * nu / ((1 + nu) * (1 - 2 * nu)); mu = E / (2 * (1 + nu))
    C3 = np.full((3, 3), lam) + 2 * mu * np.eye(3)
    return C3, mu


# ---- FEM (Q4, ebener Dehnungszustand, Eigendehnung) ------------------------------------------
def netz(t_m, nx=80, ny_g=24, ny_m=8, t_g=GDL["dicke_mm"]):
    xs = np.linspace(0, 1.0, nx + 1)
    y_a = np.sort(t_g - (np.linspace(0, 1, ny_g + 1) ** 1.6) * t_g)
    y_m = np.linspace(t_g, t_g + t_m, ny_m + 1)
    y_c = t_g + t_m + (np.linspace(0, 1, ny_g + 1) ** 1.6) * t_g
    ys = np.unique(np.concatenate([y_a, y_m, y_c]))
    return xs, ys


def loese(xs, ys, mat_fn, eps0_fn, rb):
    nx, ny = len(xs) - 1, len(ys) - 1
    nn = (nx + 1) * (ny + 1)
    nid = lambda i, j: j * (nx + 1) + i
    gp = np.array([-1, 1]) / math.sqrt(3)
    K = sp.lil_matrix((2 * nn, 2 * nn)); Fv = np.zeros(2 * nn)
    elems = []
    for j in range(ny):
        for i in range(nx):
            xe = np.array([xs[i], xs[i + 1], xs[i + 1], xs[i]]); ye = np.array([ys[j], ys[j], ys[j + 1], ys[j + 1]])
            nodes = [nid(i, j), nid(i + 1, j), nid(i + 1, j + 1), nid(i, j + 1)]
            yc = 0.5 * (ys[j] + ys[j + 1]); xc = 0.5 * (xs[i] + xs[i + 1])
            C3, G = mat_fn(xc, yc); e0 = eps0_fn(xc, yc)
            D = np.zeros((3, 3)); D[:2, :2] = C3[:2, :2]; D[2, 2] = G
            s0 = np.array([C3[0] @ np.array([e0, e0, e0]), C3[1] @ np.array([e0, e0, e0]), 0.0])  # eps_z = 0, Eigendehnung isotrop
            ke = np.zeros((8, 8)); fe = np.zeros(8)
            for xi in gp:
                for eta in gp:
                    dN = 0.25 * np.array([[-(1 - eta), (1 - eta), (1 + eta), -(1 + eta)],
                                          [-(1 - xi), -(1 + xi), (1 + xi), (1 - xi)]])
                    J = dN @ np.column_stack([xe, ye]); dNx = np.linalg.solve(J, dN)
                    B = np.zeros((3, 8)); B[0, 0::2] = dNx[0]; B[1, 1::2] = dNx[1]; B[2, 0::2] = dNx[1]; B[2, 1::2] = dNx[0]
                    w = np.linalg.det(J)
                    ke += B.T @ D @ B * w; fe += B.T @ s0 * w
            dofs = np.array([[2 * n, 2 * n + 1] for n in nodes]).ravel()
            for a in range(8):
                Fv[dofs[a]] += fe[a]
                for b in range(8):
                    K[dofs[a], dofs[b]] += ke[a, b]
            elems.append((nodes, C3, G, e0, xc, yc))
    # Neumann: Druck auf Kanalflaechen
    for (seite, p) in rb.get("druck", []):
        j = 0 if seite == "unten" else ny
        sgn = 1.0 if seite == "unten" else -1.0
        for i in range(nx):
            xc = 0.5 * (xs[i] + xs[i + 1])
            if xc > 0.5:
                L = xs[i + 1] - xs[i]
                for n in (nid(i, j), nid(i + 1, j)):
                    Fv[2 * n + 1] += sgn * p * L / 2
    # Dirichlet
    fest = {}
    for i in range(nx + 1):
        x = xs[i]
        for j in (0, ny):
            if x <= 0.5 + 1e-9:            # Steg: Kontakt (haftend)
                fest[2 * nid(i, j)] = 0.0
                fest[2 * nid(i, j) + 1] = 0.0 if j == 0 else -rb["delta"]
    for j in range(ny + 1):                # Symmetrie
        fest[2 * nid(0, j)] = 0.0; fest[2 * nid(nx, j)] = 0.0
    K = K.tocsr()
    u = np.zeros(2 * nn)
    fd = np.array(sorted(fest)); fv = np.array([fest[k] for k in fd])
    frei = np.setdiff1d(np.arange(2 * nn), fd)
    u[fd] = fv
    rhs = Fv[frei] - K[frei][:, fd] @ fv
    u[frei] = spl.spsolve(K[frei][:, frei].tocsc(), rhs)
    # Spannungen im Elementmittelpunkt
    sig = []
    for (nodes, C3, G, e0, xc, yc) in elems:
        ue = np.array([[u[2 * n], u[2 * n + 1]] for n in nodes])
        i = int(np.searchsorted(xs, xc) - 1); j = int(np.searchsorted(ys, yc) - 1)
        xe = np.array([xs[i], xs[i + 1], xs[i + 1], xs[i]]); ye = np.array([ys[j], ys[j], ys[j + 1], ys[j + 1]])
        dN = 0.25 * np.array([[-1, 1, 1, -1], [-1, -1, 1, 1]])
        J = dN @ np.column_stack([xe, ye]); dNx = np.linalg.solve(J, dN)
        ex = dNx[0] @ ue[:, 0]; ey = dNx[1] @ ue[:, 1]; gxy = dNx[1] @ ue[:, 0] + dNx[0] @ ue[:, 1]
        e = np.array([ex - e0, ey - e0, -e0])
        s = C3 @ e
        sig.append((xc, yc, s[0], s[1], s[2], G * gxy))
    return u.reshape(-1, 2), np.array(sig)


def von_mises(sx, sy, sz, txy):
    return np.sqrt(0.5 * ((sx - sy) ** 2 + (sy - sz) ** 2 + (sz - sx) ** 2) + 3 * txy ** 2)


def lastfall(memb, T_C, a_w, delta, dp_MPa, isotrop=False, bezug=(25.0, 0.5)):
    M = MEMBRANEN[memb]; t_m = M["dicke_mm"]; t_g = GDL["dicke_mm"]
    xs, ys = netz(t_m)
    mw = membran_werte(memb, T_C, a_w)
    e_sw = eps_quell(lam_springer(a_w), f_ebene=M["f_quell_ebene"]) - eps_quell(lam_springer(bezug[1]), f_ebene=M["f_quell_ebene"])
    e_th = M["alpha_th"] * (T_C - bezug[0])
    e0m = e_sw + e_th
    Cm = C_isotrop(mw["E"], mw["nu"])
    Cg = C_isotrop(GDL["Ey"] * 5, 0.1) if isotrop else C_orthotrop(GDL["Ex"], GDL["Ey"], GDL["Ex"], GDL["nu_xy"], GDL["nu_xz"], GDL["nu_yz"], GDL["Gxy"])
    in_m = lambda y: t_g <= y <= t_g + t_m
    mat = lambda x, y: Cm if in_m(y) else Cg
    eps0 = lambda x, y: e0m if in_m(y) else 0.0
    rb = dict(delta=delta, druck=[("unten", dp_MPa)] if dp_MPa else [])
    u, s = loese(xs, ys, mat, eps0, rb)
    m = (s[:, 1] >= t_g) & (s[:, 1] <= t_g + t_m)
    sm = s[m]
    vm = von_mises(sm[:, 2], sm[:, 3], sm[:, 4], sm[:, 5])
    nx = len(xs) - 1
    # Durchbiegung der Membranmitte im Kanal (Knoten bei y = Membranmitte)
    jm = int(np.argmin(np.abs(ys - (t_g + t_m / 2))))
    uy_mem = u[jm * (nx + 1):(jm + 1) * (nx + 1), 1]
    # Verpressung GDL (Steg) = mittlerer sigma_y im Steg-GDL
    g_steg = s[(s[:, 0] < 0.5) & (s[:, 1] < t_g)]
    return dict(T_C=T_C, a_w=a_w, lam=lam_springer(a_w), eps_quell=e_sw, eps_therm=e_th, eps_eigen=e0m,
                E_MPa=mw["E"], sy_MPa=mw["sy"],
                sx_min=float(sm[:, 2].min()), sx_max=float(sm[:, 2].max()),
                sz_min=float(sm[:, 4].min()), sz_max=float(sm[:, 4].max()),
                sy_min=float(sm[:, 3].min()), sy_max=float(sm[:, 3].max()),
                txy_max=float(np.abs(sm[:, 5]).max()), vm_max=float(vm.max()),
                ausnutzung=float(vm.max() / mw["sy"]),
                durchbiegung_kanal_um=float((uy_mem[xs > 0.5].max() - uy_mem[xs <= 0.5].mean()) * 1e3),
                p_steg_MPa=float(-g_steg[:, 3].mean()),
                _felder=(xs, ys, u, s))


def zyklen(memb, T_C, a_nass, a_trocken, n=6, zustaende=None):
    """1D, biaxial in der Ebene (eps_x = eps_z = 0 gehalten): elastisch-ideal-plastisch, von Mises
    -> sigma_eq = |sigma|. Wechsel nass/trocken bei T_C; Rueckgabe: Spannung am Ende jeder Halbzyklus."""
    M = MEMBRANEN[memb]
    e = lambda a: eps_quell(lam_springer(a), f_ebene=M["f_quell_ebene"])
    eps_p = 0.0; verlauf = []
    for k in range(n):
        for (T_C, a) in (zustaende or [(T_C, a_nass), (T_C, a_trocken)]):
            mw = membran_werte(memb, T_C, a)
            Eb = mw["E"] / (1 - mw["nu"])           # biaxialer Modul
            s = -Eb * (e(a) - e(0.5) + M["alpha_th"] * (T_C - 25) - eps_p)
            if abs(s) > mw["sy"]:
                ueber = (abs(s) - mw["sy"]) / Eb
                eps_p += -ueber if s > 0 else ueber   # Druck -> plastische Stauchung (eps_p > 0 = Verkuerzung der Bezugslaenge)
                s = math.copysign(mw["sy"], s)
            verlauf.append(dict(zyklus=k, T_C=T_C, a=a, sigma_MPa=s, sy_MPa=mw["sy"], eps_p=eps_p))
    return verlauf


def bild(lf, name, titel):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    xs, ys, u, s = lf["_felder"]
    nx = len(xs) - 1
    fak = 0.15 / max(1e-9, np.abs(u[:, 1]).max())  # ueberhoeht
    polys, wert = [], []
    vm = von_mises(s[:, 2], s[:, 3], s[:, 4], s[:, 5])
    for k in range(len(s)):
        j, i = divmod(k, nx)
        nodes = [j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i]
        P = np.array([[xs[n % (nx + 1)], ys[n // (nx + 1)]] for n in nodes]) + fak * 0 * u[nodes]
        polys.append(P); wert.append(vm[k])
    fig, ax = plt.subplots(2, 1, figsize=(9, 6.5), gridspec_kw=dict(height_ratios=[2.2, 1]))
    pc = PolyCollection(polys, array=np.array(wert), cmap="turbo", edgecolor="none")
    ax[0].add_collection(pc); ax[0].set_xlim(0, 1); ax[0].set_ylim(ys[0], ys[-1]); ax[0].set_aspect(1.0)
    fig.colorbar(pc, ax=ax[0], label="von Mises [MPa]")
    ax[0].axvline(0.5, color="w", lw=0.8, ls="--"); ax[0].text(0.2, ys[-1] * 1.02, "Steg", ha="center"); ax[0].text(0.75, ys[-1] * 1.02, "Kanal", ha="center")
    ax[0].set_title(titel); ax[0].set_xlabel("x [mm]"); ax[0].set_ylabel("y [mm]")
    t_g = GDL["dicke_mm"]
    m = (s[:, 1] >= t_g) & (s[:, 1] <= ys[-1] - t_g)
    xm = s[m, 0]; o = np.argsort(xm)
    for kk, lab in ((2, "σx (quer)"), (4, "σz (Kanalrichtung)"), (3, "σy (Dicke)")):
        ax[1].plot(xm[o], s[m, kk][o], ".", ms=2, label=lab)
    ax[1].axhline(-lf["sy_MPa"], color="k", ls=":", lw=1); ax[1].axhline(lf["sy_MPa"], color="k", ls=":", lw=1, label="±Fließgrenze")
    ax[1].set_xlabel("x [mm]"); ax[1].set_ylabel("σ Membran [MPa]"); ax[1].legend(fontsize=7, ncol=4); ax[1].grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(os.path.join(HIER, name), dpi=140); plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--membran", default="nr211", choices=list(MEMBRANEN))
    ap.add_argument("--fall", default="fl100"); ap.add_argument("--isotrop", action="store_true")
    ap.add_argument("--delta_mm", type=float, default=0.06)
    a = ap.parse_args()
    bp = json.load(open(os.path.join(PROJ, "sim", "betriebspunkt", "ergebnis.json")))[a.fall]
    dp = bp["membran"]["dp_anode_kathode_ein_kPa"] * 1e-3
    a_tr = bp["membran"]["a_wasser_kathode_ein"]
    LF = {
        "LF1_montage": lastfall(a.membran, 25.0, 0.5, a.delta_mm, 0.0, a.isotrop),
        "LF2_nass_80C": lastfall(a.membran, 80.0, 1.0, a.delta_mm, 0.0, a.isotrop),
        "LF3_trocken_80C": lastfall(a.membran, 80.0, a_tr, a.delta_mm, 0.0, a.isotrop),
        "LF4_nass_dp": lastfall(a.membran, 80.0, 1.0, a.delta_mm, dp, a.isotrop),
        "LF5_abstellen_trocken": lastfall(a.membran, 25.0, 0.3, a.delta_mm, 0.0, a.isotrop),
    }
    tag = a.membran + ("_iso" if a.isotrop else "")
    bild(LF["LF2_nass_80C"], "lf2_%s.png" % tag, "LF2 Betrieb nass 80 °C – %s" % MEMBRANEN[a.membran]["text"])
    bild(LF["LF3_trocken_80C"], "lf3_%s.png" % tag, "LF3 Betrieb trocken 80 °C (a=%.2f) – %s" % (a_tr, MEMBRANEN[a.membran]["text"]))
    zy = zyklen(a.membran, 80.0, 1.0, a_tr)
    # Flugtag: Betrieb nass -> Betrieb trocken (Hoehe, trockene Luft) -> Abstellen 25 °C / 30 % r.F.
    zy_tag = zyklen(a.membran, 80.0, 1.0, a_tr, zustaende=[(80.0, 1.0), (80.0, a_tr), (25.0, 0.3)])
    erg = dict(membran=MEMBRANEN[a.membran], gdl=GDL, betriebspunkt=a.fall, dp_MPa=dp, delta_mm=a.delta_mm,
               isotrop=a.isotrop,
               lastfaelle={k: {kk: vv for kk, vv in v.items() if kk != "_felder"} for k, v in LF.items()},
               zyklen=zy, zyklen_flugtag=zy_tag, rest_zug_abstellen_MPa=zy_tag[-1]["sigma_MPa"],
               fliessgrenze_abstellen_MPa=zy_tag[-1]["sy_MPa"], rest_zug_trocken_MPa=zy[-1]["sigma_MPa"], fliessgrenze_trocken_MPa=zy[-1]["sy_MPa"])
    json.dump(erg, open(os.path.join(HIER, "ergebnis_%s.json" % tag), "w"), indent=1, ensure_ascii=False)
    print(json.dumps({k: dict(vm=round(v["vm_max"], 2), sy=round(v["sy_MPa"], 2), aus=round(v["ausnutzung"], 2),
                              sz=round(v["sz_min"], 2), w_um=round(v["durchbiegung_kanal_um"], 2),
                              p_steg=round(v["p_steg_MPa"], 2)) for k, v in LF.items()}))
    print(json.dumps(dict(membran=tag, rest_zug_trocken_MPa=round(zy[-1]["sigma_MPa"], 2),
                          sy_trocken=round(zy[-1]["sy_MPa"], 2),
                          rest_zug_abstellen=round(zy_tag[-1]["sigma_MPa"], 2), sy_abstellen=round(zy_tag[-1]["sy_MPa"], 2), eps_p=round(zy[-1]["eps_p"], 4))))


if __name__ == "__main__":
    main()
