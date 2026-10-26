#!/usr/bin/env python3
"""FluidX3D-Lauf: Luftverteilung und Gemischtemperatur im Kathoden-Flowfield einer Zelle.

    .venv/bin/python sim/gas/lauf_fluidx3d.py sim/gas/faelle/A_cad.json [--nur-auswertung] [--setze k=v ...]

Ablauf: Falldatei + Betriebspunkt (sim/betriebspunkt/ergebnis.json) -> setup.cpp erzeugen ->
defines.hpp setzen -> uebersetzen (nur wenn geaendert, ~40 s) -> rechnen (GPU) -> auswerten.
Ergebnis: sim/gas/laeufe/<name>/ergebnis.json (+ verteilung.png, felder.png, zeitreihe.png).
Letzte stdout-Zeile = kompaktes JSON. Lizenz FluidX3D: s. sim/gas/fluidx3d/HERKUNFT.txt.
"""
import argparse, hashlib, json, os, re, subprocess, sys, time
from string import Template
import numpy as np

HIER = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(os.path.dirname(HIER))
FX = os.path.join(HIER, "fluidx3d")

DEF_AN = ["FP16S", "EQUILIBRIUM_BOUNDARIES", "TEMPERATURE"]
DEF_AUS = ["SURFACE", "PARTICLES", "GRAPHICS", "INTERACTIVE_GRAPHICS", "INTERACTIVE_GRAPHICS_ASCII",
           "FP16C", "MOVING_BOUNDARIES", "FORCE_FIELD", "BENCHMARK", "VOLUME_FORCE"]

VORGABE = dict(
    variante="A",            # A: Ein/Aus oben (wie cad/bz_stack.py, U-Anordnung); B: Aus unten (Z-Anordnung)
    zone_breite_mm=10.0,     # Verteilerzone zwischen Manifold und aktiver Flaeche (CAD: 10 mm)
    dx_mm=0.1, u_ziel=0.02, re_faktor=1.0, re_lbm=None, drho_ziel=0.04, regeln=False, subgrid=False, trt=True,
    pruef=2000, min_schritte=60000, max_schritte=400000, regel_ab=20000,
    t_gdl_plus_K=3.0, betriebspunkt="fl100",
)


def defines_setzen(an, aus):
    p = os.path.join(FX, "src", "defines.hpp")
    t = open(p).read()
    for n in an:
        t = re.sub(r"(?m)^//\s*#define\s+%s\b" % n, "#define %s" % n, t)
    for n in aus:
        t = re.sub(r"(?m)^#define\s+%s\b" % n, "//#define %s" % n, t)
    open(p, "w").write(t)
    return sorted(set(re.findall(r"(?m)^#define\s+([A-Z0-9_]+)\s*(?://|$)", t)))


def geometrie(f):
    """Plattenkoordinaten in mm nach cad/bz_stack.py (MANIFOLDS, AKTIV_X/Z, Kanal/Steg)."""
    ax, ay = 280.0, 100.0
    zb = f["zone_breite_mm"]
    x_akt0, x_akt1 = -0.5 * ax, 0.5 * ax
    # Loch 30 x 40 mm, Mitte y = +40 (oben), Abstand zur aktiven Flaeche = Zonenbreite
    ein_loch = (x_akt0 - zb - 30.0, x_akt0 - zb, 20.0, 60.0)
    ein_zone = (x_akt0 - zb, x_akt0, -0.5 * ay, 60.0)
    if f["variante"] == "A":
        aus_loch = (x_akt1 + zb, x_akt1 + zb + 30.0, 20.0, 60.0)
        aus_zone = (x_akt1, x_akt1 + zb, -0.5 * ay, 60.0)
    else:   # B: diagonal (Z-Anordnung), Auslass unten rechts
        aus_loch = (x_akt1 + zb, x_akt1 + zb + 30.0, -60.0, -20.0)
        aus_zone = (x_akt1, x_akt1 + zb, -60.0, 0.5 * ay)
    rand = 2.0
    x0 = ein_loch[0] - rand; x1 = aus_loch[1] + rand
    y0 = -62.0; y1 = 62.0
    return dict(aktiv_x=ax, aktiv_y=ay, ein_loch=ein_loch, ein_zone=ein_zone, aus_loch=aus_loch,
                aus_zone=aus_zone, x0=x0, x1=x1, y0=y0, y1=y1, kanal_b=1.0, steg_b=1.0, n_kanal=50, tiefe=0.4)


def setup_erzeugen(f, bp, aus):
    g = geometrie(f)
    dx = f["dx_mm"]
    nx = int(round((g["x1"] - g["x0"]) / dx)); ny = int(round((g["y1"] - g["y0"]) / dx))
    nz = int(round(g["tiefe"] / dx)) + 2
    k = bp["kanal"]
    re_real = k["Re"]
    dh = 2 * g["kanal_b"] * g["tiefe"] / (g["kanal_b"] + g["tiefe"]) / dx       # Zellen
    L = g["aktiv_x"] / dx
    if f.get("re_lbm"):
        # Re-Leiter bei festem Kanal-Druckabfall drho_ziel (Kompressibilitaet):
        # drho = 1,5 fRe L u nu / dh^2,  Re = u dh / nu  ->  nu = sqrt(drho dh^3 / (1,5 fRe L Re))
        re = f["re_lbm"]
        nu = (f["drho_ziel"] * dh ** 3 / (1.5 * k["fRe"] * L * re)) ** 0.5
        f["u_ziel"] = re * nu / dh
    else:
        re = re_real * f["re_faktor"]
        nu = f["u_ziel"] * dh / re
    alpha = nu / k["Pr"]
    eu = k["fRe"] / re * (g["aktiv_x"] / dx) / dh                              # Kanal-Eulerzahl (analytisch)
    drho0 = 3.0 * eu * 0.5 * f["u_ziel"] ** 2
    lk = bp["luftkette"]
    sub = dict(NAME=f["name"], DX_MM="%.6ff" % dx, X0_MM="%.4ff" % g["x0"], Y0_MM="%.4ff" % g["y0"],
               N_KANAL=g["n_kanal"], KANAL_B="%.4ff" % g["kanal_b"], STEG_B="%.4ff" % g["steg_b"],
               AKTIV_X="%.4ff" % g["aktiv_x"], AKTIV_Y="%.4ff" % g["aktiv_y"],
               EIN_LOCH=", ".join("%.4ff" % v for v in g["ein_loch"]), EIN_ZONE=", ".join("%.4ff" % v for v in g["ein_zone"]),
               AUS_LOCH=", ".join("%.4ff" % v for v in g["aus_loch"]), AUS_ZONE=", ".join("%.4ff" % v for v in g["aus_zone"]),
               T_KUEHL_EIN="%.3ff" % 70.0, T_KUEHL_AUS="%.3ff" % 80.0, T_LUFT_EIN="%.3ff" % lk["T_stack_ein_C"],
               DT_GDL="%.3ff" % f["t_gdl_plus_K"], NX="%du" % nx, NY="%du" % ny, NZ="%du" % nz,
               NU_LBM="%.8ff" % nu, ALPHA_LBM="%.8ff" % alpha, U_ZIEL="%.6f" % f["u_ziel"],
               DRHO_START="%.6ff" % drho0, PRUEF="%dull" % f["pruef"], MIN_SCHRITTE="%dull" % f["min_schritte"],
               MAX_SCHRITTE="%dull" % f["max_schritte"], REGELN="true" if f["regeln"] else "false", SNAP="%dull" % f.get("snap", 0), REGEL_AB="%dull" % f["regel_ab"], AUSGABE=aus)
    code = Template(open(os.path.join(HIER, "setup_vorlage.cpp")).read()).substitute(sub)
    meta = dict(nx=nx, ny=ny, nz=nz, zellen=nx * ny * nz, nu_lbm=nu, tau=3 * nu + 0.5, alpha_lbm=alpha,
                Re_real=re_real, Re_lbm=re, dh_zellen=dh, eu_kanal_analytisch=eu, drho_start=drho0,
                geometrie=g, Ma=f["u_ziel"] * 3 ** 0.5)
    return code, meta


def uebersetzen(code, f, log):
    an = DEF_AN + (["SUBGRID"] if f["subgrid"] else []) + (["TRT"] if f["trt"] else ["SRT"])
    aus = DEF_AUS + ([] if f["subgrid"] else ["SUBGRID"]) + (["SRT"] if f["trt"] else ["TRT"])
    aktiv = defines_setzen(an, aus)
    sp = os.path.join(FX, "src", "setup.cpp")
    stempel = hashlib.sha1((code + ",".join(aktiv)).encode()).hexdigest()
    sha = os.path.join(FX, "bin", "setup.sha1")
    exe = os.path.join(FX, "bin", "FluidX3D")
    if os.path.exists(exe) and os.path.exists(sha) and open(sha).read() == stempel:
        log("Uebersetzung aktuell (%s)" % stempel[:8]); return aktiv
    open(sp, "w").write(code)
    src = sorted(os.path.join("src", s) for s in os.listdir(os.path.join(FX, "src")) if s.endswith(".cpp"))
    cmd = ["g++", "-std=c++17", "-pthread", "-O", "-Wno-comment", "-I./src/OpenCL/include", "-o", "bin/FluidX3D"] + src + \
          ["-L./src/OpenCL/lib", "-lOpenCL"]
    t0 = time.time()
    r = subprocess.run(cmd, cwd=FX, capture_output=True, text=True)
    if r.returncode:
        sys.stderr.write(r.stderr[-4000:]); raise SystemExit("Uebersetzen fehlgeschlagen")
    open(sha, "w").write(stempel)
    log("uebersetzt in %.0f s, defines: %s" % (time.time() - t0, ",".join(aktiv)))
    return aktiv


def rechnen(aus, log):
    t0 = time.time()
    with open(os.path.join(aus, "fluidx3d.log"), "w") as lf:
        p = subprocess.Popen([os.path.join(FX, "bin", "FluidX3D")], cwd=os.path.join(FX, "bin"),
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        for zeile in p.stdout:
            lf.write(zeile)
            for m in re.findall(r"FX3D_(STAGE|STEP):([^\n\r]*)", zeile):
                log("%s %s" % m)
        p.wait()
    log("Rechenzeit %.1f min" % ((time.time() - t0) / 60))
    return time.time() - t0


def auswerten(aus, f, meta, bp):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    g = meta["geometrie"]; nx, ny, nz = meta["nx"], meta["ny"], meta["nz"]; dx = f["dx_mm"]
    lies = lambda n: np.fromfile(os.path.join(aus, n), dtype=np.float32).reshape(ny, nx)
    qx, qy, qt, rho, T, fl = (lies(n) for n in ("qx.bin", "qy.bin", "qt.bin", "rho.bin", "T.bin", "fluid.bin"))
    kl = json.load(open(os.path.join(aus, "kennwerte_lbm.json")))
    xs = g["x0"] + (np.arange(nx) + 0.5) * dx; ys = g["y0"] + (np.arange(ny) + 0.5) * dx
    ix = lambda x_mm: int((x_mm - g["x0"]) / dx)
    # Kanal-Zuordnung (Teilung 2 mm, Kanal in der Mitte)
    yy = ys + 0.5 * g["aktiv_y"]
    kan = np.where((yy >= 0) & (yy < g["aktiv_y"]) & (np.mod(yy, 2.0) >= 0.5) & (np.mod(yy, 2.0) < 1.5),
                   np.floor(yy / 2.0).astype(int), -1)
    def kanalstroeme(x_mm):
        s = qx[:, ix(x_mm)]
        return np.array([s[kan == k].sum() for k in range(g["n_kanal"])])
    Q = {x: kanalstroeme(x) for x in (-120.0, 0.0, 120.0)}
    q = Q[0.0]; qn = q / q.mean()
    # Mischtemperatur je Kanal am Ende und Verlauf entlang x (alle Kanaele zusammen)
    tl = lambda tlbm: 75.0 + 50.0 * (tlbm - 1.0)
    def t_misch(x_mm, maske=None):
        c = ix(x_mm); m = (kan >= 0) if maske is None else maske
        return tl(qt[m, c].sum() / qx[m, c].sum())
    x_lauf = np.arange(-139.0, 140.0, 1.0)
    t_lauf = np.array([t_misch(x) for x in x_lauf])
    t_kanal_end = np.array([t_misch(138.0, kan == k) for k in range(g["n_kanal"])])
    t_wand = 70.0 + 10.0 * np.clip((x_lauf + 140) / 280, 0, 1)
    # Druck: p_lbm = rho/3; physikalisch ueber Euler-Aehnlichkeit (gleiche Re-Zahl)
    k = bp["kanal"]; u_phys = k["v_m_s"]; rho_phys = k["rho_kg_m3"]
    u_lbm = kl["u_kanal"]
    # Druck: viskose Aehnlichkeit (Re_lbm << Re_real, Kanal- und Hele-Shaw-Zonenverlust ~ mu u):
    # p_phys = p_lbm * (mu u / dx)_phys / (nu u)_lbm, p_lbm = rho/3 -> Pa je Einheit rho_lbm
    p_skala = k["mu_Pa_s"] * u_phys / (dx * 1e-3) / (meta["nu_lbm"] * u_lbm) / 3.0
    rp = lambda x_mm, y_mm: rho[int((y_mm - g["y0"]) / dx), ix(x_mm)]
    # Kanal-Druckgradient in der Mitte (Kanal 25), voll entwickelt -> f*Re
    kk = 25; ym = -0.5 * g["aktiv_y"] + 2 * kk + 1.0
    xa, xb = -60.0, 60.0
    dpdx = (rp(xa, ym) - rp(xb, ym)) / 3.0 / ((xb - xa) / dx)
    dh = meta["dh_zellen"]; nu = meta["nu_lbm"]
    um_k = q[kk] / ((g["kanal_b"] / dx) * (g["tiefe"] / dx))            # Mittelgeschw. Kanal kk
    fRe_lbm = 2 * dpdx * dh ** 2 / (nu * um_k) if um_k > 0 else float("nan")
    # Druckverlust Manifold ein -> aus, und Anteil der Verteilerzonen
    p_ein_loch = rp(g["ein_loch"][0] + 15, 40.0); p_aus_loch = rp(g["aus_loch"][0] + 15, 40.0 if f["variante"] == "A" else -40.0)
    dp_total = (p_ein_loch - p_aus_loch) / 3.0 * p_skala * 3
    # Kopfzonen-Druckprofil (y) mittig in der Ein-/Auslasszone
    xe = 0.5 * (g["ein_zone"][0] + g["ein_zone"][1]); xa_ = 0.5 * (g["aus_zone"][0] + g["aus_zone"][1])
    yk = np.arange(-49.5, 50.0, 1.0)
    p_ein_y = np.array([rp(xe, y) for y in yk]); p_aus_y = np.array([rp(xa_, y) for y in yk])

    erg = dict(
        fall=f["name"], variante=f["variante"], zone_breite_mm=f["zone_breite_mm"], schritte=kl["schritte"],
        divergiert=kl["divergiert"], gitter=[nx, ny, nz], zellen=meta["zellen"], tau=meta["tau"],
        Re_real=meta["Re_real"], Re_lbm=meta["Re_lbm"], Re_lbm_erreicht=float(meta["Re_lbm"] * kl["u_kanal"] / f["u_ziel"]), Ma=meta["Ma"], drho=kl["drho"],
        verteilung=dict(min=float(qn.min()), max=float(qn.max()), std=float(qn.std()),
                        maldistribution_max_min=float(qn.max() / max(qn.min(), 1e-9)),
                        kanal_min=int(qn.argmin()), kanal_max=int(qn.argmax()),
                        anteil_kanaele_unter_90pct=float((qn < 0.9).mean()),
                        q_norm=[round(float(v), 4) for v in qn],
                        massenbilanz_rel=float(abs(Q[-120.0].sum() - Q[120.0].sum()) / Q[0.0].sum())),
        stoech_lokal=dict(lambda_mittel=bp["annahmen"]["lambda_kathode"],
                          lambda_min=float(bp["annahmen"]["lambda_kathode"] * qn.min()),
                          hinweis="lambda je Kanal = lambda_mittel * q_norm (bei gleichmaessiger Stromdichte)"),
        druck=dict(dp_manifold_Pa=float(dp_total), dp_kanal_analytisch_Pa=float(k["dp_kanal_kPa"] * 1e3),
                   fRe_lbm=float(fRe_lbm), fRe_analytisch=float(k["fRe"]),
                   p_ein_zone_spanne_Pa=float((p_ein_y.max() - p_ein_y.min()) / 3.0 * p_skala * 3),
                   p_aus_zone_spanne_Pa=float((p_aus_y.max() - p_aus_y.min()) / 3.0 * p_skala * 3)),
        temperatur=dict(hinweis="Pe_lbm << Pe_real und TYPE_S|TYPE_T wirkt adiabat (B-BZ-005): Plattenlauf nicht fuer T auswerten",t_ein_C=bp["luftkette"]["T_stack_ein_C"], t_misch_aus_C=float(t_lauf[-1]),
                        t_misch_x10mm_C=float(t_misch(-130.0)), t_misch_x30mm_C=float(t_misch(-110.0)),
                        t_wand_aus_C=80.0, t_kanal_aus_min_C=float(t_kanal_end.min()),
                        t_kanal_aus_max_C=float(t_kanal_end.max()),
                        abweichung_wand_max_K=float(np.max(np.abs(t_lauf - t_wand)))),
    )
    json.dump(erg, open(os.path.join(aus, "ergebnis.json"), "w"), indent=1, ensure_ascii=False)

    # --- Bilder ---
    fig, axs = plt.subplots(1, 3, figsize=(13, 3.8))
    axs[0].bar(np.arange(g["n_kanal"]), qn, color="#2a6fb0")
    axs[0].axhline(1, color="k", lw=0.8); axs[0].set_xlabel("Kanal (0 = unten, 49 = oben)"); axs[0].set_ylabel("Q / Q_mittel")
    axs[0].set_title("Luftverteilung %s (max/min %.2f)" % (f["name"], erg["verteilung"]["maldistribution_max_min"]))
    axs[1].plot(yk, (p_ein_y - p_aus_y.mean()) / 3.0 * p_skala * 3, label="Einlasszone")
    axs[1].plot(yk, (p_aus_y - p_aus_y.mean()) / 3.0 * p_skala * 3, label="Auslasszone")
    axs[1].set_xlabel("y [mm]"); axs[1].set_ylabel("p − p_aus [Pa]"); axs[1].legend(); axs[1].set_title("Druck in den Verteilerzonen")
    axs[2].plot(x_lauf + 140, t_lauf, label="Gemisch (Mischtemp.)"); axs[2].plot(x_lauf + 140, t_wand, "--", label="BPP-Wand")
    axs[2].set_xlabel("Lauflaenge [mm]"); axs[2].set_ylabel("T [°C]"); axs[2].legend(); axs[2].set_title("Temperatur Luftgemisch")
    for a in axs: a.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(os.path.join(aus, "verteilung.png"), dpi=140); plt.close(fig)

    um = np.where(fl > 0, np.hypot(qx, qy) / (nz - 2), np.nan) * u_phys / u_lbm
    tt = np.where(fl > 0, tl(T), np.nan)
    fig, axs = plt.subplots(2, 1, figsize=(12, 7.5))
    ext = [g["x0"], g["x1"], g["y0"], g["y1"]]
    im = axs[0].imshow(um, origin="lower", extent=ext, cmap="viridis", aspect="equal", vmax=np.nanpercentile(um, 99.5))
    fig.colorbar(im, ax=axs[0], label="|u| tiefengemittelt [m/s]"); axs[0].set_title("Geschwindigkeit (%s)" % f["name"])
    im = axs[1].imshow(tt, origin="lower", extent=ext, cmap="inferno", aspect="equal")
    fig.colorbar(im, ax=axs[1], label="T [°C]"); axs[1].set_title("Temperatur Luftgemisch (tiefengemittelt)")
    for a in axs: a.set_xlabel("x [mm]"); a.set_ylabel("y [mm]")
    fig.tight_layout(); fig.savefig(os.path.join(aus, "felder.png"), dpi=130); plt.close(fig)
    # Detail Einlass
    fig, ax = plt.subplots(figsize=(7, 6))
    c0, c1 = ix(g["ein_loch"][0] - 1), ix(-120.0)
    im = ax.imshow(um[:, c0:c1], origin="lower", extent=[xs[c0], xs[c1], g["y0"], g["y1"]], cmap="viridis", aspect="auto",
                   vmax=np.nanpercentile(um, 99.5))
    fig.colorbar(im, ax=ax, label="|u| [m/s]"); ax.set_title("Einlass-Detail (%s)" % f["name"]); ax.set_xlabel("x [mm]"); ax.set_ylabel("y [mm]")
    fig.tight_layout(); fig.savefig(os.path.join(aus, "einlass_detail.png"), dpi=130); plt.close(fig)
    zr = np.genfromtxt(os.path.join(aus, "zeitreihe.csv"), delimiter=",", names=True)
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.3))
    ax[0].plot(zr["schritt"], zr["u_kanal"] / f["u_ziel"]); ax[0].set_ylabel("u_kanal / u_ziel"); ax[0].set_xlabel("Schritt")
    ax[1].plot(zr["schritt"], zr["t_misch_aus_C"]); ax[1].set_ylabel("T_misch Austritt [°C]"); ax[1].set_xlabel("Schritt")
    for a in ax: a.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(os.path.join(aus, "zeitreihe.png"), dpi=120); plt.close(fig)
    return erg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fall"); ap.add_argument("--nur-auswertung", action="store_true")
    ap.add_argument("--setze", action="append", default=[]); ap.add_argument("--name")
    a = ap.parse_args()
    f = dict(VORGABE); f.update(json.load(open(a.fall)))
    for s in a.setze:
        kk, v = s.split("=", 1); f[kk] = json.loads(v) if v[:1] in "0123456789-tf[{\"" else v
    if a.name: f["name"] = a.name
    bp = json.load(open(os.path.join(PROJ, "sim", "betriebspunkt", "ergebnis.json")))[f["betriebspunkt"]]
    aus = os.path.join(HIER, "laeufe", f["name"]); os.makedirs(aus, exist_ok=True)
    logf = open(os.path.join(aus, "lauf.log"), "a")
    def log(m):
        z = "%s %s" % (time.strftime("%H:%M:%S"), m); print(z, flush=True); logf.write(z + "\n"); logf.flush()
    code, meta = setup_erzeugen(f, bp, aus)
    json.dump(dict(fall=f, meta=meta), open(os.path.join(aus, "fall_meta.json"), "w"), indent=1)
    log("Fall %s: %dx%dx%d = %.1f M Zellen, tau=%.5f, Re_lbm=%.0f (real %.0f), Ma=%.3f, drho0=%.4f" % (
        f["name"], meta["nx"], meta["ny"], meta["nz"], meta["zellen"] / 1e6, meta["tau"], meta["Re_lbm"],
        meta["Re_real"], meta["Ma"], meta["drho_start"]))
    if not a.nur_auswertung:
        open(os.path.join(HIER, "status.json"), "w").write(json.dumps(dict(fall=f["name"], zustand="laeuft",
                                                                           start=time.strftime("%F %T"), pid=os.getpid())))
        aktiv = uebersetzen(code, f, log)
        dt = rechnen(aus, log)
        meta["rechenzeit_min"] = dt / 60; meta["defines"] = aktiv
        json.dump(dict(fall=f, meta=meta), open(os.path.join(aus, "fall_meta.json"), "w"), indent=1)
    erg = auswerten(aus, f, meta, bp)
    open(os.path.join(HIER, "status.json"), "w").write(json.dumps(dict(fall=f["name"], zustand="fertig",
                                                                       ende=time.strftime("%F %T"))))
    v = erg["verteilung"]; t = erg["temperatur"]; d = erg["druck"]
    print(json.dumps(dict(fall=f["name"], max_min=round(v["maldistribution_max_min"], 3), std=round(v["std"], 4),
                          lambda_min=round(erg["stoech_lokal"]["lambda_min"], 3), fRe_lbm=round(d["fRe_lbm"], 1),
                          dp_Pa=round(d["dp_manifold_Pa"]), T_aus=round(t["t_misch_aus_C"], 2),
                          T_10mm=round(t["t_misch_x10mm_C"], 2), divergiert=erg["divergiert"])))


if __name__ == "__main__":
    main()
