#!/usr/bin/env python3
"""Stack unter Flugzeuglasten (Böe/Luftloch, harte Landung, Notlandung) und unter Temperatur/Feuchte:
Vorspannung der Verschraubung, Endplatten, Lagerung (User-Wünsche 26.10.).

    .venv/bin/python sim/stack_mechanik/stack_fem.py
        -> ergebnis.json, verformung.png, kennwerte.png, pressung.png, vorspannung.png

Warum ein Stackmodell und kein Membranmodell: Die Membran (25 µm, ~0,05 g/cm²) hat praktisch keine Masse. Was eine
Beschleunigung an ihr ankommen lässt, kommt über die Zellen: Schub zwischen den Zellen (Reibschluss GDL/BPP) und
Änderung der Pressung. Das rechnet dieses Modell und vergleicht es mit der Belastung durch Quellung (sim/membran).

Modell: 2D-Seitenansicht (ebener Spannungszustand, Dicke = Plattenbreite), Achse 1 = Stackachse (in Flugrichtung
eingebaut, Nassseite vorn), Achse 2 = senkrecht. Zellblock homogenisiert orthotrop, Endplatten Alu-Guss (verrippt),
Zugstangen als Stäbe mit Vorspannung. Lagerung am Rumpf: vordere Endplatte fest, hintere in Stackrichtung verschieblich
(Fest-/Loslager); ein Vergleichsfall mit beiden Füßen fest. Lineare Statik + Eigenfrequenzen.
Temperatur/Feuchte: Wärmedehnung (Zellen, Alu-Endplatten, Stahl-Zugstangen) und Quellung der Membran in der Dicke als
Eigendehnung, bezogen auf die Montage (20 °C, Membran bei 50 % r.F.).

Montage, Transport, Einbau (User-Wunsch 26.10.): ungleich angezogene Zugstangen und Überpressen in der Montage,
Heben am Kran (quer an zwei Ösen, hochkant an einer Endplatte), Transportlasten und das zulässige Lastvielfache je
Richtung (bis die Zellen rutschen oder die Dichtung zu wenig Pressung hat), Fallstoß, Einbau mit Lagetoleranz.

Werkstoff-/Lastwerte sind Richtwerte (Annahmen unten), keine Datenblatt- oder Zulassungswerte.
"""
import json, math, os
import numpy as np
import scipy.sparse as sp, scipy.sparse.linalg as spl
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HIER), "membran"))
import membran_fem as mf
G = 9810.0                        # mm/s²

# ---- Annahmen ---------------------------------------------------------------------------------
PITCH, N_Z = 1.3, 250
ZELLE = dict(
    E1=40.0,      # MPa, durch die Zellen: GDL (2 x 190 µm, ~25 MPa verpresst, 50 % Stegkontakt) dominiert
    E2=3000.0,    # MPa, in der Ebene (senkrecht): 2 x 0,1 mm Stahlfolie je Zelle, Prägung quer zu den Kanälen weich
    G12=7.0,      # MPa, Schub zwischen den Zellen: GDL-Querschub ~4 MPa auf 50 % Stegfläche
    nu12=0.05,
    m_zelle_kg_je_m2=0.11 / (0.380 * 0.140),   # 0,11 kg/Zelle bei 380 x 140 mm (Metall-BPP 2 x 0,1 mm + MEA)
)
ENDPLATTE = dict(E=35000.0, nu=0.33, rho_rel=0.45, d=30.0)   # Alu-Guss verrippt (Füllgrad 45 %) + PEEK/Cu 5 mm
# Gleitschicht zwischen Endplatte und Zellblock (Isolator/Stromabnehmer, reibschlüssig): trägt Druck, gleitet in der Ebene
GLEIT = dict(d=2.0, E1=3000.0, E2=10.0, G12=0.5, nu12=0.0)
STANGE = dict(E=210000.0, A=4 * 58.0, z=84.0)                 # 4 x M10 je Seite
P_VOR = 0.8         # MPa mittlere Pressung über die Plattenfläche nach dem Verspannen
MU = 0.2            # Reibwert GDL/BPP (Richtwert, Literatur 0,15-0,3)
MEMBRAN = dict(sigma_F=3.2, sigma_quell=11.2)   # MPa nass 80 °C (sim/membran, NR-211)
# Wärmedehnung [1/K]: Zellen durch die Dicke aus BPP-Stahl 0,9 mm (16e-6), GDL 0,38 mm (~10e-6), Membran (~120e-6)
ALPHA = dict(zelle_1=16.3e-6, zelle_2=16.0e-6, endplatte=25e-6,   # Alu-Guss 23e-6 + PEEK 3 mm (47e-6)
             stange=12e-6)                                        # Stahl 8.8
T_MONTAGE = 20.0
STANGE_RP02 = 640.0     # MPa, M10 8.8, Spannungsquerschnitt 58 mm²
ENDPLATTE_RP02 = 150.0  # MPa, AlSi10Mg-Guss (Richtwert)
P_DICHT_MIN = 0.5       # MPa mittlere Pressung, unter der Dichtungen/Kontaktwiderstand kritisch werden (Richtwert)
SETZEN = 0.15           # Vorspannungsverlust über die Lebensdauer durch Kriechen von GDL/Dichtung (Richtwert 10-20 %)
# Temperatur-/Feuchtefälle: T Zellen, T Endplatte innen/außen, T Zugstangen [°C], Wasseraktivität Membran, Lagerung
THERMISCH = [
    ("montage",        "Montage (20 °C, Referenz)",                 20, 20, 20, 20, 0.5, "fest_los"),
    ("betrieb",        "Betrieb am Boden (Stack 80 °C, Stangen 55 °C)", 80, 75, 55, 55, 1.0, "fest_los"),
    ("flug_kalt",      "Reiseflug FL100 (Stangen 0 °C)",            80, 70, 10, 0, 1.0, "fest_los"),
    ("kaltstart",      "Kaltstart −40 °C (Zellen schon 60 °C)",     60, 0, -40, -40, 1.0, "fest_los"),
    ("kalt_trocken",   "Abgestellt −40 °C, trocken",               -40, -40, -40, -40, 0.3, "fest_los"),
    ("betrieb_festfest", "Betrieb, beide Füße fest am Rumpf",       80, 75, 55, 55, 1.0, "fest_fest"),
]

# Montage: Vorspannung je Stangenreihe (unten, oben) relativ zum Soll. Drehmoment-Anziehen streut ±20-25 % (Richtwert).
MONTAGE = [
    ("soll",        "Soll (beide Reihen 100 %)",                  1.0, 1.0),
    ("streuung",    "Anziehstreuung: unten 80 %, oben 120 %",     0.8, 1.2),
    ("halb",        "Zwischenzustand: unten erst 50 % angezogen",  0.5, 1.0),
    ("ueberpresst", "Überpressen in der Presse (125 %)",         1.25, 1.25),
]
# Heben, Transport, Einbau: (Name, Text, n_z, n_x, Lagerung). n wie LASTFAELLE; Lagerung:
#   fest_los = Füße (Palette/Rumpf), kran_quer = zwei Ösen oben an den Endplatten, kran_hochkant = hängt an der vorderen
#   Endplatte (Stackachse senkrecht, Schwerkraft entlang der Achse: n_x < 0).
# Hubfaktor 2 (Ruck beim Anheben/Absetzen, Richtwert für Handhabung), Straße nach EN 12195-1 (0,8 g vor, 0,5 g zurück,
# 1 g senkrecht) plus Fahrbahnstöße bis 3 g senkrecht, Bahn-Rangierstoß 4 g längs, Luftfracht 1,5 g vor.
HANDHABUNG = [
    ("kran_quer",     "Heben an zwei Ösen (Hubfaktor 2)",            2.0, 0.0, "kran_quer"),
    ("kran_hochkant", "Heben hochkant an einer Endplatte (2 g)",     0.0, -2.0, "kran_hochkant"),
    ("lkw",           "Lkw: Fahrbahnstoß 3 g + Bremsen 0,8 g",        3.0, 0.8, "fest_los"),
    ("bahn",          "Bahn: Rangierstoß 4 g längs",                 1.0, 4.0, "fest_los"),
    ("luftfracht",    "Luftfracht: 1,5 g vor + 1,5 g ab",            1.5, 1.5, "fest_los"),
]
FALL_HOEHE_M = 0.3          # Fallhöhe beim Handhaben (Kante vom Wagen, Absetzen)
EINBAU_TOLERANZ_MM = 0.5    # Lagefehler der Rumpfanschlüsse (Bohrbild, Spant)

VARIANTEN = {"alt": dict(platte_x=380.0, membran="nr211", text="v1 Ausgangslage (Platte 380 mm, NR-211)"),
             "neu": dict(platte_x=410.0, membran="verstaerkt", text="v2 optimiert (Platte 410 mm, ePTFE 15 µm)")}

# Lastfälle: Lastvielfache in g zusätzlich zur Vorspannung. nz > 0: Trägheit nach unten; nx > 0: Trägheit nach vorn.
# Richtwerte in Anlehnung an CS-23 (Normal Category): Manöver/Böe +3,8 / -1,52 (Grenzlast), Landung >= 2,67 (Grenzlast),
# Notlandung für Massen (Bruchlast, CS-23.561): vorn 9,0 / unten 6,6 / oben 3,0. Zu prüfen gegen die gültige Fassung.
LASTFAELLE = [
    ("ruhe",            "Am Boden (1 g)",                       1.0, 0.0),
    ("boee",            "Böe / Abfangen (+3,8 g)",              3.8, 0.0),
    ("luftloch",        "Luftloch (−1,5 g)",                   -1.5, 0.0),
    ("harte_landung",   "Harte Landung (4 g + 1 g vorn)",       4.0, 1.0),
    ("not_vorn",        "Notlandung vorn (9 g)",                1.0, 9.0),
    ("not_unten",       "Notlandung unten (6,6 g)",             6.6, 0.0),
    ("not_oben",        "Notlandung oben (−3 g)",              -3.0, 0.0),
]


def C_ortho(E1, E2, G12, nu12):
    nu21 = nu12 * E2 / E1
    d = 1 - nu12 * nu21
    return np.array([[E1 / d, nu12 * E2 / d, 0], [nu12 * E2 / d, E2 / d, 0], [0, 0, G12]])


def rechne(var):
    px = var["platte_x"]; ep_x = px + 40.0
    L_z = N_Z * PITCH; d_ep = ENDPLATTE["d"]; L = L_z + 2 * d_ep
    # Netz: Knoten an allen Materialgrenzen
    dg = GLEIT["d"]
    y = np.unique(np.r_[np.linspace(0, d_ep - dg, 7), d_ep, np.linspace(d_ep, d_ep + L_z, 131), d_ep + L_z + dg,
                        np.linspace(d_ep + L_z + dg, L, 7)])
    z = np.unique(np.r_[np.linspace(-95, -84, 3), np.linspace(-84, -70, 4), np.linspace(-70, 70, 57),
                        np.linspace(70, 84, 4), np.linspace(84, 95, 3)])
    ny, nz = len(y), len(z)
    nid = lambda i, j: j * ny + i
    rho_z = ZELLE["m_zelle_kg_je_m2"] * (px * 140.0 * 1e-6) / (px * 140.0 * PITCH) * 1e-3   # t/mm³
    Cz = C_ortho(ZELLE["E1"], ZELLE["E2"], ZELLE["G12"], ZELLE["nu12"])
    Ee, nue = ENDPLATTE["E"], ENDPLATTE["nu"]
    Ce = Ee / (1 - nue ** 2) * np.array([[1, nue, 0], [nue, 1, 0], [0, 0, (1 - nue) / 2]])
    Cg = C_ortho(GLEIT["E1"], GLEIT["E2"], GLEIT["G12"], GLEIT["nu12"])
    rho_e = 2.7e-9 * ENDPLATTE["rho_rel"]
    memb = mf.MEMBRANEN[var["membran"]]
    ri, ci, kv = [], [], []; M = np.zeros(2 * ny * nz); elem = []
    gp = np.array([-1, 1]) / math.sqrt(3)
    for j in range(nz - 1):
        zc = 0.5 * (z[j] + z[j + 1])
        for i in range(ny - 1):
            yc = 0.5 * (y[i] + y[i + 1])
            zelle = d_ep < yc < d_ep + L_z
            if zelle and abs(zc) > 70: continue           # über/unter dem Zellblock: Luft
            gleit = (not zelle) and (d_ep - dg < yc < d_ep or d_ep + L_z < yc < d_ep + L_z + dg)
            if gleit and abs(zc) > 70: continue
            C, t, rho = (Cz, px, rho_z) if zelle else ((Cg, px, rho_e) if gleit else (Ce, ep_x, rho_e))
            ye = np.array([y[i], y[i + 1], y[i + 1], y[i]]); ze = np.array([z[j], z[j], z[j + 1], z[j + 1]])
            nd = [nid(i, j), nid(i + 1, j), nid(i + 1, j + 1), nid(i, j + 1)]
            ke = np.zeros((8, 8)); be = np.zeros((8, 3)); area = (y[i + 1] - y[i]) * (z[j + 1] - z[j])
            for xi in gp:
                for et in gp:
                    dN = 0.25 * np.array([[-(1 - et), (1 - et), (1 + et), -(1 + et)], [-(1 - xi), -(1 + xi), (1 + xi), (1 - xi)]])
                    J = dN @ np.c_[ye, ze]; dNx = np.linalg.solve(J, dN); w = np.linalg.det(J)
                    B = np.zeros((3, 8)); B[0, 0::2] = dNx[0]; B[1, 1::2] = dNx[1]; B[2, 0::2] = dNx[1]; B[2, 1::2] = dNx[0]
                    ke += B.T @ C @ B * w * t; be += B.T @ C * w * t
            dofs = np.array([[2 * n, 2 * n + 1] for n in nd]).ravel()
            ri.append(np.repeat(dofs, 8)); ci.append(np.tile(dofs, 8)); kv.append(ke.ravel())
            M[dofs] += rho * area * t / 4
            elem.append((nd, C, ye, ze, zelle, yc, zc, be, gleit))
    nn = ny * nz
    K = sp.coo_matrix((np.concatenate(kv), (np.concatenate(ri), np.concatenate(ci))), shape=(2 * nn, 2 * nn)).tocsr()
    # Zugstangen (oben/unten), von Außenfläche zu Außenfläche
    jz = {s: int(np.argmin(abs(z - s * STANGE["z"]))) for s in (-1, 1)}
    k_st = STANGE["E"] * STANGE["A"] / L
    stangen = [(nid(0, jz[s]), nid(ny - 1, jz[s])) for s in (-1, 1)]
    Ks = sp.lil_matrix((2 * nn, 2 * nn))
    for a, b in stangen:
        for p, q, sg in ((a, a, 1), (b, b, 1), (a, b, -1), (b, a, -1)):
            Ks[2 * p, 2 * q] += sg * k_st
    K = (K + Ks.tocsr()).tocsr()
    # Zwei Stufen: 1) Verspannen in der Montage (statisch bestimmt gelagert), 2) Einbau: Endplatten-Füße am Rumpf fest,
    # Fluglasten wirken zusätzlich. Gesamtzustand = Stufe 1 + Stufe 2 (linear).
    benutzt = {n for e in elem for n in e[0]}
    luft = [2 * n + c for n in range(nn) if n not in benutzt for c in (0, 1)]     # Knoten im Luftbereich
    def zerlege(fest):
        frei = np.setdiff1d(np.arange(2 * nn), fest)
        Kf = K[frei][:, frei].tocsc()
        return frei, Kf, spl.splu(Kf)
    iv = int(np.argmin(abs(y - (d_ep - dg) / 2))); ih = int(np.argmin(abs(y - (L - (d_ep - dg) / 2))))
    fuss_vorn = [2 * nid(iv, 0), 2 * nid(iv, 0) + 1]          # Festlager: Mitte Unterkante vordere Endplatte
    fuss_hinten_z = [2 * nid(ih, 0) + 1]                       # Loslager: hinten nur senkrecht gehalten
    fuss_hinten_y = [2 * nid(ih, 0)]
    fuesse = fuss_vorn + fuss_hinten_z                                               # Fest-/Loslager
    montage = [2 * nid(0, 0), 2 * nid(0, 0) + 1, 2 * nid(ny - 1, 0) + 1]           # Fest-/Loslager
    frei_m, _, lu_m = zerlege(luft + montage)
    frei, Kf, lu = zerlege(luft + fuesse)
    frei_ff, _, lu_ff = zerlege(luft + fuesse + fuss_hinten_y)                     # beide Füße fest

    def loese(F, montage_stufe=False, lagerung="fest_los"):
        fr, l = (frei_m, lu_m) if montage_stufe else ((frei_ff, lu_ff) if lagerung == "fest_fest" else (frei, lu))
        u = np.zeros(2 * nn); u[fr] = l.solve(F[fr]); return u

    def vorspann_kraft(eps, f=(1.0, 1.0)):
        F = np.zeros(2 * nn)
        for (a_, b_), fi in zip(stangen, f):          # Stange um eps*L verkürzen: zieht die Endplatten zusammen
            F[2 * a_] += k_st * eps * fi * L; F[2 * b_] -= k_st * eps * fi * L
        return F

    def stangenkraefte(u, eps, f=(1.0, 1.0)):
        return [k_st * ((u[2 * b_] - u[2 * a_]) + eps * fi * L) for (a_, b_), fi in zip(stangen, f)]

    # Vorspannung so skalieren, dass im Zellblock P_VOR mittlere Pressung herrscht
    eps1 = 1e-3; u1 = loese(vorspann_kraft(eps1), True); F1 = sum(stangenkraefte(u1, eps1))
    F_soll = P_VOR * px * 140.0; eps0 = eps1 * F_soll / F1
    u_vor = loese(vorspann_kraft(eps0), True)

    def spannungen(u):
        S = []
        for (nd, C, ye, ze, zelle, yc, zc, be, gleit) in elem:
            if not zelle: continue
            ue = u[np.array([[2 * n, 2 * n + 1] for n in nd]).ravel()]
            dN = 0.25 * np.array([[-1, 1, 1, -1], [-1, -1, 1, 1]]); J = dN @ np.c_[ye, ze]; dNx = np.linalg.solve(J, dN)
            B = np.zeros((3, 8)); B[0, 0::2] = dNx[0]; B[1, 1::2] = dNx[1]; B[2, 0::2] = dNx[1]; B[2, 1::2] = dNx[0]
            S.append((yc, zc, *(C @ (B @ ue)), (B @ ue)[2]))
        return np.array(S)    # y, z, s11, s22, t12, gamma12

    def mitten(u):
        """Elementmitte (y, z), Verschiebung (uy, uz), Zelle ja/nein — für die Bilder."""
        out = []
        for (nd, C, ye, ze, zelle, yc, zc, be, gleit) in elem:
            out.append((yc, zc, u[2 * np.array(nd)].mean(), u[2 * np.array(nd) + 1].mean(), zelle))
        return np.array(out)

    erg = {}; felder = {}
    for key, text, nz_, nx_ in LASTFAELLE:
        F = np.zeros(2 * nn)
        F[1::2] -= nz_ * G * M[1::2]        # Trägheit nach unten
        F[0::2] -= nx_ * G * M[0::2]        # Trägheit nach vorn (-y, Nassseite vorn)
        u_last = loese(F)
        u = u_vor + u_last; S = spannungen(u); SL = spannungen(u_last)
        s11 = S[:, 2]
        t12 = SL[:, 4]                      # Schub aus der Fluglast (der Verspann-Schub sitzt nur als Kantensingularität
                                            # in den Ecken Zellblock/Endplatte und ist in allen Lastfällen gleich)
        druck = np.maximum(-s11, 1e-9)
        rutsch = MU * druck / np.maximum(np.abs(t12), 1e-9)
        # Durchbiegung Mitte relativ zu den Endplatten, Zellversatz je Zelle
        jm = int(np.argmin(abs(z))); im = int(np.argmin(abs(y - L / 2)))
        w_mitte = u_last[2 * nid(im, jm) + 1] - 0.5 * (u_last[2 * nid(3, jm) + 1] + u_last[2 * nid(ny - 4, jm) + 1])
        gam = SL[:, 5]                      # Zellversatz nur aus der Fluglast
        fs = [f0 + f1 for f0, f1 in zip(stangenkraefte(u_vor, eps0), stangenkraefte(u_last, 0.0))]
        erg[key] = dict(text=text, nz=nz_, nx=nx_,
                        durchbiegung_mitte_um=float(w_mitte * 1e3),
                        zellversatz_max_um=float(np.abs(gam).max() * PITCH * 1e3),
                        tau_max_MPa=float(np.abs(t12).max()),
                        pressung_min_MPa=float(druck.min()), pressung_max_MPa=float(druck.max()),
                        rutschsicherheit_min=float(rutsch.min()),
                        stangenkraft_kN=[float(f / 1e3) for f in fs],
                        membran_tau_zu_tauF=float(np.abs(t12).max() / (MEMBRAN["sigma_F"] / math.sqrt(3))),
                        dp_flug_max_MPa=float(np.abs(SL[:, 2]).max()),
                        tau_vorspann_ecke_MPa=float(np.abs(S[:, 4] - t12).max()),
                        membran_dp_zu_quell=float(np.abs(SL[:, 2]).max() / MEMBRAN["sigma_quell"]))
        felder[key] = dict(mitten=mitten(u_last), S=np.c_[S[:, :4], t12, SL[:, 5]], rutsch=rutsch, druck=druck)
    # ---- Temperatur und Feuchte: Eigendehnungen gegenüber der Montage -------------------------------------
    lam0 = mf.lam_springer(0.5)
    def eps_dicke(a_w):     # Quellung der Membran in der Dicke, verschmiert auf die Zellteilung
        q = mf.eps_quell(mf.lam_springer(a_w), f_ebene=1.0) - mf.eps_quell(lam0, f_ebene=1.0)
        f_dicke = 1.0 if var["membran"] == "nr211" else 1.5      # verstärkt: in der Ebene behindert, quillt mehr in die Dicke
        return q * f_dicke * memb["dicke_mm"] / PITCH

    def eigendehnung(T_z, T_ei, T_ea, a_w):
        e0 = []
        for (nd, C, ye, ze, zelle, yc, zc, be, gleit) in elem:
            if zelle:
                dT = T_z - T_MONTAGE
                e0.append((ALPHA["zelle_1"] * dT + eps_dicke(a_w), ALPHA["zelle_2"] * dT, 0.0))
            else:
                s_ = min(yc, L - yc) / d_ep                          # 0 = außen, 1 = innen (zum Zellblock)
                dT = T_ea + (T_ei - T_ea) * s_ - T_MONTAGE
                e0.append((ALPHA["endplatte"] * dT, ALPHA["endplatte"] * dT, 0.0))
        return np.array(e0)

    def kraft_eigen(e0):
        F = np.zeros(2 * nn)
        for (nd, C, ye, ze, zelle, yc, zc, be, gleit), e in zip(elem, e0):
            dofs = np.array([[2 * n, 2 * n + 1] for n in nd]).ravel()
            F[dofs] += be @ e
        return F

    def spannung_alle(u, e0):
        """von Mises in den Endplatten (verschmiert) und Pressung im Zellblock."""
        vm_ep, s11_z = [], []
        for (nd, C, ye, ze, zelle, yc, zc, be, gleit), e in zip(elem, e0):
            ue = u[np.array([[2 * n, 2 * n + 1] for n in nd]).ravel()]
            dN = 0.25 * np.array([[-1, 1, 1, -1], [-1, -1, 1, 1]]); J = dN @ np.c_[ye, ze]; dNx = np.linalg.solve(J, dN)
            B = np.zeros((3, 8)); B[0, 0::2] = dNx[0]; B[1, 1::2] = dNx[1]; B[2, 0::2] = dNx[1]; B[2, 1::2] = dNx[0]
            sg = C @ (B @ ue - e)
            if zelle: s11_z.append((yc, zc, sg[0]))
            elif not gleit: vm_ep.append(math.sqrt(sg[0] ** 2 - sg[0] * sg[1] + sg[1] ** 2 + 3 * sg[2] ** 2))
        return np.array(vm_ep), np.array(s11_z)

    e_null = np.zeros((len(elem), 3))
    vm_ep_vor, _ = spannung_alle(u_vor, e_null)
    therm = {}
    for key, text, T_z, T_ei, T_ea, T_st, a_w, lager in THERMISCH:
        e0 = eigendehnung(T_z, T_ei, T_ea, a_w)
        eps_st = -ALPHA["stange"] * (T_st - T_MONTAGE)               # Stange dehnt sich: wirkt wie weniger Verkürzung
        F = kraft_eigen(e0) + vorspann_kraft(eps_st)
        u_t = loese(F, lagerung=lager)
        u = u_vor + u_t
        vm_ep, s11 = spannung_alle(u, e0)
        fs = [f0 + f1 for f0, f1 in zip(stangenkraefte(u_vor, eps0), stangenkraefte(u_t, eps_st))]
        druck = -s11[:, 2]
        mitte = np.abs(s11[:, 1]) < 3
        # Lagerkraft in Stackrichtung an den hinteren Füßen (nur bei beiden Füßen fest)
        R = K @ u_t - F
        lager_kN = float(sum(R[d] for d in fuss_hinten_y) / 1e3) if lager == "fest_fest" else 0.0
        dL_mm = float(np.mean([u_t[2 * nid(ny - 1, j)] - u_t[2 * nid(0, j)] for j in range(nz)]))
        therm[key] = dict(text=text, T_zellen=T_z, T_endplatte=[T_ei, T_ea], T_stangen=T_st, a_membran=a_w, lagerung=lager,
                          stangenkraft_kN=[float(f / 1e3) for f in fs],
                          stangenkraft_rel=float(sum(fs) / F_soll),
                          stangenspannung_MPa=float(max(fs) / STANGE["A"]),
                          stange_ausnutzung=float(max(fs) / STANGE["A"] / STANGE_RP02),
                          pressung_mittel_MPa=float(druck.mean()),
                          pressung_min_MPa=float(druck.min()), pressung_max_MPa=float(druck.max()),
                          pressung_min_nach_setzen_MPa=float(druck.min() - SETZEN * P_VOR),
                          endplatte_vm_verschmiert_MPa=float(vm_ep.max()),
                          endplatte_vm_rippe_MPa=float(vm_ep.max() / ENDPLATTE["rho_rel"]),
                          stacklaenge_aenderung_mm=dL_mm,
                          quellung_dicke_um_je_zelle=float(eps_dicke(a_w) * PITCH * 1e3),
                          lagerkraft_hinten_kN=lager_kN)
        felder["th_" + key] = dict(mitten=mitten(u_t), s11=s11)

    # ---- Montage, Transport, Einbau -------------------------------------------------------------------------
    # a) Anziehen: Vorspannung je Reihe unterschiedlich (Montagestufe, statisch bestimmt gelagert)
    montage_erg = {}
    for key, text, fu, fo in MONTAGE:
        u_m = loese(vorspann_kraft(eps0, (fu, fo)), True)
        S = spannungen(u_m); p = -S[:, 2]; mitte_y = np.abs(S[:, 0] - L / 2) < 3
        o = np.argsort(S[mitte_y, 1])
        fs = stangenkraefte(u_m, eps0, (fu, fo))
        montage_erg[key] = dict(text=text, faktor_unten_oben=[fu, fo], stangenkraft_kN=[float(f / 1e3) for f in fs],
                                stange_MPa=float(max(fs) / STANGE["A"]),
                                pressung_mitte_unten_MPa=float(p[mitte_y][o][0]), pressung_mitte_oben_MPa=float(p[mitte_y][o][-1]),
                                pressung_min_MPa=float(p.min()), pressung_max_MPa=float(p.max()),
                                pressung_min_nach_setzen_MPa=float(p.min() - SETZEN * P_VOR * min(fu, fo)))
        felder["mo_" + key] = dict(z=S[mitte_y, 1][o], p=p[mitte_y][o])
    # b) Heben und Transport: weitere Lagerungen (je statisch bestimmt)
    iv_o = nid(iv, nz - 1); ih_o = nid(ih, nz - 1)
    j1, j2 = int(np.argmin(abs(z + 50))), int(np.argmin(abs(z - 50)))
    lager_sets = dict(kran_quer=zerlege(luft + [2 * iv_o, 2 * iv_o + 1, 2 * ih_o + 1]),
                      kran_hochkant=zerlege(luft + [2 * nid(0, j1), 2 * nid(0, j1) + 1, 2 * nid(0, j2)]))
    def loese_h(F, lager):
        if lager == "fest_los": return loese(F)
        fr, _, l = lager_sets[lager]; u = np.zeros(2 * nn); u[fr] = l.solve(F[fr]); return u
    S0 = spannungen(u_vor); p0 = -S0[:, 2]
    def last(nz_, nx_):
        F = np.zeros(2 * nn); F[1::2] -= nz_ * G * M[1::2]; F[0::2] -= nx_ * G * M[0::2]; return F
    hand = {}
    for key, text, nz_, nx_, lager in HANDHABUNG:
        u_l = loese_h(last(nz_, nx_), lager); SL = spannungen(u_l)
        p = p0 - SL[:, 2]; t12 = SL[:, 4]
        fs = [f0 + f1 for f0, f1 in zip(stangenkraefte(u_vor, eps0), stangenkraefte(u_l, 0.0))]
        hand[key] = dict(text=text, nz=nz_, nx=nx_, lagerung=lager, rutschsicherheit_min=float((MU * p / np.maximum(np.abs(t12), 1e-9)).min()),
                         pressung_min_MPa=float(p.min()), pressung_max_MPa=float(p.max()), stangenkraft_kN=[float(f / 1e3) for f in fs],
                         zellversatz_max_um=float(np.abs(SL[:, 5]).max() * PITCH * 1e3),
                         membran_tau_zu_tauF=float(np.abs(t12).max() / (MEMBRAN["sigma_F"] / math.sqrt(3))))
        felder["ha_" + key] = dict(mitten=mitten(u_l), rutsch=MU * p / np.maximum(np.abs(t12), 1e-9))
    # c) Zulässiges Lastvielfaches je Richtung (auf den Füßen, linear): bis Rutschen (µp = |τ|) oder Dichtung < P_DICHT_MIN
    #    (nach Setzen). Je Element: n_rutsch = µ p0 / (|τ1| - µ dp1), n_dicht = (p0 - Setzen - p_min) / (-dp1).
    zul = {}
    for rk, (nz1, nx1) in dict(ab=(1, 0), auf=(-1, 0), vor=(0, 1), zurueck=(0, -1)).items():
        SL = spannungen(loese(last(nz1, nx1))); dp1 = -SL[:, 2]; t1 = np.abs(SL[:, 4])
        den = t1 - MU * dp1
        n_r = np.where(den > 1e-12, MU * p0 / np.maximum(den, 1e-12), np.inf)
        p0s = p0 - SETZEN * P_VOR
        n_d = np.where(dp1 < -1e-12, (p0s - P_DICHT_MIN) / np.maximum(-dp1, 1e-12), np.inf)
        zul[rk] = dict(n_rutschen=float(n_r.min()), n_dichtung=float(n_d.min()), n_zul=float(min(n_r.min(), n_d.min())))
    # d) Einbau: Lagefehler der Rumpfanschlüsse (hinterer Fuß um EINBAU_TOLERANZ_MM versetzt), Fest/Los gegen fest-fest
    frei_ff_, Kff_, lu_ff_ = zerlege(luft + fuesse + fuss_hinten_y)
    einbau = {}
    for key, dof, text in (("axial", fuss_hinten_y[0], "hinterer Fuß %.1f mm in Stackrichtung versetzt" % EINBAU_TOLERANZ_MM),
                           ("senkrecht", fuss_hinten_z[0], "hinterer Fuß %.1f mm höher" % EINBAU_TOLERANZ_MM)):
        for lager in ("fest_los", "fest_fest"):
            if lager == "fest_los" and key == "axial":
                einbau["%s_%s" % (key, lager)] = dict(text=text + ", Loslager gleitet", zwang_kN=0.0, stange_aenderung_kN=[0.0, 0.0],
                                                     pressung_aenderung_MPa=[0.0, 0.0]); continue
            fest_ = luft + fuesse + (fuss_hinten_y if lager == "fest_fest" else [])
            fr = np.setdiff1d(np.arange(2 * nn), fest_)
            up = np.zeros(2 * nn); up[dof] = -EINBAU_TOLERANZ_MM if key == "axial" else EINBAU_TOLERANZ_MM
            Kfr = K[fr][:, fr].tocsc(); u_e = up.copy(); u_e[fr] = spl.spsolve(Kfr, -(K[fr] @ up))
            R = K @ u_e
            SL = spannungen(u_e)
            einbau["%s_%s" % (key, lager)] = dict(
                text=text + (", beide Füße fest" if lager == "fest_fest" else ", Fest-/Loslager"),
                zwang_kN=float(np.hypot(R[fuss_hinten_y[0]], R[fuss_hinten_z[0]]) / 1e3),
                stange_aenderung_kN=[float(f / 1e3) for f in stangenkraefte(u_e, 0.0)],
                pressung_aenderung_MPa=[float((-SL[:, 2]).min()), float((-SL[:, 2]).max())])

    # Eigenfrequenzen (Vorspannung ändert die lineare Steifigkeit hier nicht)
    Mf = sp.diags(M[frei])
    w2, phi = spl.eigsh(Kf, k=4, M=Mf, sigma=0, which="LM")
    f_hz = np.sqrt(np.abs(w2)) / (2 * math.pi)
    modi = []
    for k in range(len(f_hz)):
        ph = np.zeros(2 * nn); ph[frei] = phi[:, k]
        modi.append(dict(f_Hz=float(f_hz[k]), richtung="senkrecht" if np.abs(ph[1::2]).max() > np.abs(ph[0::2]).max() else "Stackachse"))
        if modi[-1]["richtung"] == "senkrecht" and "modus1" not in felder:
            felder["modus1"] = dict(mitten=mitten(ph), f=float(f_hz[k]))
    masse = float(M[1::2].sum() * 1e3)
    return dict(platte_x=px, F_vor_kN=float(F_soll / 1e3), masse_kg=masse, eigenfrequenzen=modi, lastfaelle=erg,
                thermisch=therm, montage=montage_erg, handhabung=hand, zulaessig_g=zul, einbau=einbau, steifigkeit=dict(stack_kN_mm=float(ZELLE["E1"] * px * 140.0 / L_z / 1e3),
                                                  stangen_kN_mm=float(2 * k_st / 1e3))), \
        dict(y=y, z=z, ny=ny, nz=nz, felder=felder, L=L, d_ep=d_ep, L_z=L_z)


def bilder(alle, netze):
    # 1) Verformung (elementweise, überhöht): harte Landung (Rutschsicherheit), Notlandung vorn (Pressung), Eigenform 1
    n = netze["alt"]; fl = n["felder"]
    fig, axs = plt.subplots(3, 1, figsize=(10, 12))
    def zeichne(ax, m, farbe, cmap, vmin, vmax, label, ziel_mm=12.0):
        fak = ziel_mm / max(1e-12, np.abs(m[:, 2:4]).max())
        z_ = m[:, 4] > 0
        ax.scatter(m[~z_, 0] + fak * m[~z_, 2], m[~z_, 1] + fak * m[~z_, 3], c="#9aa0a6", s=6, marker="s")
        sc = ax.scatter(m[z_, 0] + fak * m[z_, 2], m[z_, 1] + fak * m[z_, 3], c=farbe, cmap=cmap, vmin=vmin, vmax=vmax, s=6, marker="s")
        for zz in (-84, 84): ax.plot([0, n["L"]], [zz, zz], "k--", lw=0.8)
        ax.add_patch(plt.Rectangle((0, -95), n["L"], 190, fc="none", ec="#ccc", lw=0.6, ls=":"))
        ax.text(2, -112, "vorn (Nassseite) · grau: Endplatten · gestrichelt: Zugstangen · gepunktet: unverformt", fontsize=7)
        ax.set_ylim(-118, 110); ax.set_aspect("equal"); ax.set_xlabel("Stackachse [mm]"); ax.set_ylabel("z [mm]")
        fig.colorbar(sc, ax=ax, label=label, shrink=0.8)
        return fak
    h = fl["harte_landung"]; lf = alle["alt"]["lastfaelle"]
    f1 = zeichne(axs[0], h["mitten"], np.minimum(h["rutsch"], 30), "RdYlGn", 0, 30, "Rutschsicherheit µ·p/τ")
    axs[0].set_title("Harte Landung (4 g ab, 1 g vor): Durchbiegung %.0f µm, %.0f× überhöht; Rutschsicherheit min %.1f"
                     % (-lf["harte_landung"]["durchbiegung_mitte_um"], f1, lf["harte_landung"]["rutschsicherheit_min"]), fontsize=9)
    v = fl["not_vorn"]
    f2 = zeichne(axs[1], v["mitten"], v["druck"], "viridis", 0.7, 0.9, "Pressung [MPa]")
    axs[1].set_title("Notlandung vorn (9 g): Zellen drücken nach vorn, %.0f× überhöht; Pressung %.2f–%.2f MPa"
                     % (f2, lf["not_vorn"]["pressung_min_MPa"], lf["not_vorn"]["pressung_max_MPa"]), fontsize=9)
    md = fl["modus1"]
    zeichne(axs[2], md["mitten"], np.hypot(md["mitten"][md["mitten"][:, 4] > 0, 2], md["mitten"][md["mitten"][:, 4] > 0, 3]),
            "magma", None, None, "Amplitude (relativ)")
    axs[2].set_title("Erste senkrechte Eigenform %.0f Hz: Zellblock schwingt als Schubbalken auf und ab "
                     "(darunter %.0f Hz: Stack in Längsrichtung auf dem Festlager)" % (md["f"], alle["alt"]["eigenfrequenzen"][0]["f_Hz"]), fontsize=9)
    fig.tight_layout(); fig.savefig(os.path.join(HIER, "verformung.png"), dpi=130); plt.close(fig)
    # 2) Kennwerte je Lastfall, alt gegen neu
    keys = [k for k, *_ in LASTFAELLE]; lab = [t.split(" (")[0] for _, t, *_ in LASTFAELLE]
    fig, axs = plt.subplots(2, 2, figsize=(12, 7.5))
    for ax, (g, titel, log) in zip(axs.ravel(), [("rutschsicherheit_min", "Rutschsicherheit zwischen den Zellen (min, >1 haftet)", True),
                                                  ("pressung_min_MPa", "kleinste Pressung im Zellblock [MPa] (Dichtung braucht > 0)", False),
                                                  ("zellversatz_max_um", "größter Zellversatz je Zelle [µm]", False),
                                                  ("membran_tau_zu_tauF", "Membran: Schub / Schub-Fließgrenze [–]", False)]):
        xx = np.arange(len(keys))
        for d, (v, farbe) in enumerate((("alt", "#c0392b"), ("neu", "#27ae60"))):
            ax.bar(xx + (d - 0.5) * 0.38, [alle[v]["lastfaelle"][k][g] for k in keys], 0.38, color=farbe, label=VARIANTEN[v]["text"])
        ax.set_xticks(xx); ax.set_xticklabels(lab, rotation=25, ha="right", fontsize=8); ax.set_title(titel, fontsize=9)
        if log: ax.set_yscale("log"); ax.axhline(1, c="k", lw=0.8)
        ax.grid(alpha=.3, axis="y")
    axs[0, 0].legend(fontsize=8)
    fig.suptitle("Stack unter Flugzeuglasten (Richtwerte CS-23): Grenzlast Böe/Landung, Bruchlast Notlandung", fontsize=11)
    fig.tight_layout(); fig.savefig(os.path.join(HIER, "kennwerte.png"), dpi=130); plt.close(fig)
    # 3) Pressung entlang der Stackachse (Mitte) für Ruhe, harte Landung, Notlandung vorn
    fig, ax = plt.subplots(figsize=(10, 3.8))
    for key, st in (("ruhe", "-"), ("harte_landung", "--"), ("not_vorn", ":")):
        S = n["felder"][key]["S"]
        m = np.abs(S[:, 1]) < 3
        o = np.argsort(S[m, 0])
        ax.plot(S[m, 0][o], -S[m, 2][o], st, label=alle["alt"]["lastfaelle"][key]["text"])
    ax.set_xlabel("Stackachse [mm] (0 = vorn)"); ax.set_ylabel("Pressung Mitte [MPa]"); ax.grid(alpha=.3); ax.legend(fontsize=8)
    ax.set_title("Pressung im Zellblock entlang des Stacks (Ausgangslage)", fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(HIER, "pressung.png"), dpi=130); plt.close(fig)


def bild_vorspannung(alle):
    keys = [k for k, *_ in THERMISCH]; lab = [t.split(" (")[0].replace(", beide", "\nbeide") for _, t, *_ in THERMISCH]
    xx = np.arange(len(keys))
    fig, axs = plt.subplots(1, 3, figsize=(15, 4.8))
    for d, (v, farbe) in enumerate((("alt", "#c0392b"), ("neu", "#27ae60"))):
        th = alle[v]["thermisch"]; off = (d - 0.5) * 0.38
        F0 = alle[v]["F_vor_kN"] / 2
        axs[0].bar(xx + off, [100 * min(th[k]["stangenkraft_kN"]) / F0 for k in keys], 0.38, color=farbe, label=VARIANTEN[v]["text"])
        axs[0].scatter(xx + off, [100 * max(th[k]["stangenkraft_kN"]) / F0 for k in keys], marker="^", color="k", s=18, zorder=3)
        if v == "alt":
            kf = keys.index("betrieb_festfest")
            axs[0].annotate("Rumpf nimmt\n%.0f kN auf" % abs(th["betrieb_festfest"]["lagerkraft_hinten_kN"]), (kf, 30),
                            ha="center", fontsize=8, color="#c0392b")
        axs[1].bar(xx + off, [th[k]["pressung_mittel_MPa"] for k in keys], 0.38, color=farbe)
        axs[1].scatter(xx + off, [th[k]["pressung_min_nach_setzen_MPa"] for k in keys], marker="v", color="k", s=18, zorder=3)
        axs[2].bar(xx + off, [th[k]["endplatte_vm_rippe_MPa"] for k in keys], 0.38, color=farbe)
    axs[0].axhline(100, c="k", lw=0.8); axs[0].set_title("Zugstangen: Balken schwächere, ▲ stärkere Seite [% der Montage]", fontsize=9)
    axs[1].axhline(P_DICHT_MIN, c="k", ls=":", lw=1); axs[1].text(-0.4, P_DICHT_MIN + 0.03, "Mindestpressung (Richtwert)", fontsize=7)
    axs[1].set_title("Pressung im Zellblock [MPa]: Balken Mittel, ▼ Minimum nach %d %% Setzen" % (100 * SETZEN), fontsize=9)
    axs[2].axhline(ENDPLATTE_RP02, c="k", ls=":", lw=1); axs[2].text(-0.4, ENDPLATTE_RP02 + 3, "Rp0,2 Alu-Guss", fontsize=7)
    axs[2].set_title("Endplatte: Spannung in den Rippen (geschätzt) [MPa]", fontsize=9)
    for ax in axs:
        ax.set_xticks(xx); ax.set_xticklabels(lab, rotation=30, ha="right", fontsize=8); ax.grid(alpha=.3, axis="y")
    axs[0].legend(fontsize=7, loc="lower left")
    fig.suptitle("Verschraubung des Stacks unter Temperatur und Feuchte (Montage 20 °C, Membran 50 % r.F.)", fontsize=11)
    fig.tight_layout(); fig.savefig(os.path.join(HIER, "vorspannung.png"), dpi=130); plt.close(fig)


def fall_antwort_g(h_m, s_mm, f_hz):
    """Fallstoß aus h_m auf ein Polster mit Federweg s_mm (lineare Feder: a_max = v²/s, Halbsinus T = π s/v),
    Antwort des Stacks als Einmassenschwinger f_hz. s_mm = 1: harter Boden (nur Nachgiebigkeit der Füße)."""
    v = math.sqrt(2 * 9.81 * h_m); s = s_mm * 1e-3
    a = v * v / s; T = math.pi * s / v
    return a / 9.81 * stossfaktor(f_hz, T)


def bild_handhabung(alle, netze):
    a = alle["alt"]; fl = netze["alt"]["felder"]
    fig, axs = plt.subplots(2, 2, figsize=(13, 9.5))
    # (a) Pressung über die Höhe, Montage
    ax = axs[0, 0]
    for (key, text, fu, fo), st in zip(MONTAGE, ("-", "--", ":", "-.")):
        ax.plot(fl["mo_" + key]["p"], fl["mo_" + key]["z"], st, lw=1.6, label=text)
    ax.axvline(P_DICHT_MIN, c="k", ls=":", lw=1); ax.text(P_DICHT_MIN + 0.01, -66, "Mindestpressung", fontsize=7)
    ax.set_xlabel("Pressung in Stackmitte [MPa]"); ax.set_ylabel("Höhe z [mm] (unten −70, oben +70)")
    ax.set_title("(a) Montage: Anziehen der Zugstangen (Reihe unten / oben)", fontsize=9, loc="left"); ax.legend(fontsize=7); ax.grid(alpha=.3)
    # (b) zulässige Lastvielfache je Richtung gegen Anforderungen
    ax = axs[0, 1]; ri = ["ab", "auf", "vor", "zurueck"]; xx = np.arange(4)
    for d, (v, farbe) in enumerate((("alt", "#c0392b"), ("neu", "#27ae60"))):
        z_ = alle[v]["zulaessig_g"]
        ax.bar(xx + (d - 0.5) * 0.36, [z_[r]["n_zul"] for r in ri], 0.36, color=farbe, label="zulässig " + VARIANTEN[v]["text"].split(" (")[0])
        ax.scatter(xx + (d - 0.5) * 0.36, [z_[r]["n_rutschen"] for r in ri], marker="_", s=200, color="k", zorder=3)
    anf = {"Lkw (3 g ab / 0,8 vor)": ([3, 1, 0.8, 0.5], "o"), "Bahn-Rangierstoß": ([1, 0, 4, 4], "s"),
           "Notlandung (Flugzeug)": ([6.6, 3, 9, np.nan], "D")}
    for lab, (w, mk) in anf.items(): ax.scatter(xx, w, marker=mk, s=30, color="#333", facecolor="none", label=lab, zorder=4)
    ax.set_xticks(xx); ax.set_xticklabels(["nach unten", "nach oben", "nach vorn", "nach hinten"]); ax.set_ylabel("Lastvielfaches [g]")
    ax.set_title(("(b) Zulässig je Richtung (Dichtung nach Setzen ≥ %.1f MPa; Strich: Zellen rutschen)" % P_DICHT_MIN).replace("0.5", "0,5"), fontsize=9, loc="left")
    ax.legend(fontsize=7, loc="upper right"); ax.grid(alpha=.3, axis="y"); ax.set_ylim(0, 45)
    # (c) Fallstoß
    ax = axs[1, 0]; H = np.linspace(0.01, 0.5, 25); f_ax = a["eigenfrequenzen"][0]["f_Hz"]
    for s_mm, st in ((1, "-"), (25, "--"), (50, "-."), (100, ":")):
        ax.plot(100 * H, [fall_antwort_g(h, s_mm, f_ax) for h in H], st, lw=1.6,
                label="harter Boden (1 mm)" if s_mm == 1 else "Polster %d mm Federweg" % s_mm)
    nz = a["fallstoss"]["n_rutschen_axial"]
    ax.axhline(nz, c="#c0392b", lw=1); ax.text(1, nz + 2, "Zellen rutschen (Stackachse) %.0f g" % nz, fontsize=7, color="#c0392b")
    ax.axhline(nz / 1.5, c="#c0392b", lw=0.8, ls=":"); ax.text(1, nz / 1.5 - 4, "mit Sicherheit 1,5", fontsize=7, color="#c0392b")
    ax.set_yscale("log"); ax.set_ylim(1, 400); ax.set_xlabel("Fallhöhe [cm]"); ax.set_ylabel("Antwort im Stack [g]")
    ax.set_title("(c) Absetzen/Fallen auf die Stirnseite: Antwort des Stacks (%.0f Hz)" % f_ax, fontsize=9, loc="left")
    ax.legend(fontsize=7); ax.grid(alpha=.3, which="both")
    # (d) Einbau mit Lagefehler
    ax = axs[1, 1]; e = a["einbau"]; F0 = a["F_vor_kN"] / 2
    fall = [("axial_fest_los", "Fest-/Loslager"), ("axial_fest_fest", "beide Füße fest")]
    for k, (key, lab) in enumerate(fall):
        d = e[key]["stange_aenderung_kN"]
        ax.bar(k - 0.18, F0 + d[0], 0.36, color="#2e86c1", label="untere Zugstangen" if k == 0 else None)
        ax.bar(k + 0.18, F0 + d[1], 0.36, color="#85c1e9", label="obere Zugstangen" if k == 0 else None)
        ax.text(k, max(F0 + d[0], F0 + d[1]) + 2, "Zwang %.0f kN" % e[key]["zwang_kN"], ha="center", fontsize=8)
    ax.axhline(0, c="k", lw=0.8); ax.axhline(F0, c="k", ls=":", lw=0.8); ax.text(1.45, F0 + 0.5, "Vorspannung", fontsize=7, ha="right")
    ax.set_xticks([0, 1]); ax.set_xticklabels([l for _, l in fall]); ax.set_ylabel("Stangenkraft je Reihe [kN]")
    ax.set_title(("(d) Einbau: hinterer Anschluss %.1f mm zu kurz (Bohrbild/Spant)" % EINBAU_TOLERANZ_MM).replace(".", ","), fontsize=9, loc="left")
    ax.text(1, -26, "negativ: Stange wird lose,\nDichtung unten öffnet", ha="center", fontsize=7, color="#c0392b")
    ax.legend(fontsize=7, loc="lower left"); ax.grid(alpha=.3, axis="y")
    fig.suptitle("Montage, Transport und Einbau des Stacks (Ausgangslage; Richtwerte)", fontsize=11)
    fig.tight_layout(); fig.savefig(os.path.join(HIER, "handhabung.png"), dpi=130); plt.close(fig)


def stossfaktor(f_hz, T_s, daempfung=0.03):
    """Dynamischer Überhöhungsfaktor eines Einmassenschwingers (f_hz) auf einen Halbsinus-Stoß der Dauer T_s."""
    w = 2 * math.pi * f_hz; dt = 1e-5; x = v = xm = 0.0
    for t in np.arange(0, T_s + 0.1, dt):
        a = math.sin(math.pi * t / T_s) if t < T_s else 0.0
        v += (-a - 2 * daempfung * w * v - w * w * x) * dt; x += v * dt; xm = max(xm, abs(x))
    return xm * w * w


def main():
    alle, netze = {}, {}
    for v, var in VARIANTEN.items():
        alle[v], netze[v] = rechne(var)
    f1 = alle["alt"]["eigenfrequenzen"][0]["f_Hz"]
    alle["stossfaktor_landung"] = {"%.0f ms" % (T * 1e3): stossfaktor(f1, T) for T in (0.05, 0.1, 0.2)}
    alle["annahmen"] = dict(zelle=ZELLE, endplatte=ENDPLATTE, stange=STANGE, p_vor_MPa=P_VOR, mu=MU, membran=MEMBRAN,
                            alpha=ALPHA, thermisch=THERMISCH, setzen=SETZEN, p_dicht_min=P_DICHT_MIN,
                            lastfaelle=LASTFAELLE)
    json.dump(alle, open(os.path.join(HIER, "ergebnis.json"), "w"), indent=1, ensure_ascii=False)
    for v in VARIANTEN:
        fa, fs_ = alle[v]["eigenfrequenzen"][0]["f_Hz"], [m["f_Hz"] for m in alle[v]["eigenfrequenzen"] if m["richtung"] == "senkrecht"][0]
        # Kurzer Stoß (ms): bleibender Schaden erst, wenn Zellen rutschen; kurzzeitig weniger Dichtpressung ist ohne Gas harmlos
        n_ax = min(alle[v]["zulaessig_g"][r]["n_rutschen"] for r in ("vor", "zurueck"))
        n_s = min(alle[v]["zulaessig_g"][r]["n_rutschen"] for r in ("ab", "auf"))
        def polster(n_grenze, f):      # nötiger Federweg für Fall aus FALL_HOEHE_M, Antwort <= n_grenze/1,5
            for s_mm in np.arange(1, 400, 1.0):
                if fall_antwort_g(FALL_HOEHE_M, s_mm, f) <= n_grenze / 1.5: return float(s_mm)
            return float("nan")
        v_zul = n_ax / 1.5 * 9.81 / (2 * math.pi * fa) / 2      # Impulsgrenze harter Stoß: a = ω Δv, Δv = 2 v (Rückprall)
        alle[v]["fallstoss"] = dict(h_m=FALL_HOEHE_M, hart_g_axial=fall_antwort_g(FALL_HOEHE_M, 1, fa),
                                    hart_g_senkrecht=fall_antwort_g(FALL_HOEHE_M, 1, fs_),
                                    polster_mm_axial=polster(n_ax, fa), polster_mm_senkrecht=polster(n_s, fs_),
                                    n_rutschen_axial=n_ax, n_rutschen_senkrecht=n_s, v_zul_hart_m_s=v_zul, h_zul_hart_mm=1e3 * v_zul ** 2 / (2 * 9.81))
    alle["annahmen"].update(montage=MONTAGE, handhabung=HANDHABUNG, fall_hoehe_m=FALL_HOEHE_M, einbau_toleranz_mm=EINBAU_TOLERANZ_MM)
    json.dump(alle, open(os.path.join(HIER, "ergebnis.json"), "w"), indent=1, ensure_ascii=False)
    bilder(alle, netze); bild_vorspannung(alle); bild_handhabung(alle, netze)
    kurz = {v: dict(masse_kg=round(alle[v]["masse_kg"], 1), f_Hz=[round(m["f_Hz"], 1) for m in alle[v]["eigenfrequenzen"]],
                    **{k: dict(rutsch=round(d["rutschsicherheit_min"], 1), p_min=round(d["pressung_min_MPa"], 2),
                               versatz_um=round(d["zellversatz_max_um"], 2), w_um=round(d["durchbiegung_mitte_um"], 1),
                               tau=round(d["tau_max_MPa"], 4), stange=[round(f, 1) for f in d["stangenkraft_kN"]])
                       for k, d in alle[v]["lastfaelle"].items()}) for v in VARIANTEN}
    print(json.dumps(kurz, indent=1))
    for v in VARIANTEN:
        print(v, alle[v]["steifigkeit"])
        for k, d in alle[v]["thermisch"].items():
            print("  %-17s F %5.1f %5.1f kN (%3.0f %%) σ_St %4.0f MPa  p %.2f [%.2f..%.2f] nach Setzen %.2f  EP %4.0f MPa  dL %+.3f mm  Quell %.2f µm  Lager %.1f kN"
                  % (k, *d["stangenkraft_kN"], 100 * d["stangenkraft_rel"], d["stangenspannung_MPa"], d["pressung_mittel_MPa"],
                     d["pressung_min_MPa"], d["pressung_max_MPa"], d["pressung_min_nach_setzen_MPa"], d["endplatte_vm_rippe_MPa"],
                     d["stacklaenge_aenderung_mm"], d["quellung_dicke_um_je_zelle"], d["lagerkraft_hinten_kN"]))


if __name__ == "__main__":
    main()
