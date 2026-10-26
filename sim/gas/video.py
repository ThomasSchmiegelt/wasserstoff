#!/usr/bin/env python3
"""Video: Anstroemen der Kathodenplatte, Variante A (CAD) ueber B (diagonal), aus den FluidX3D-Zwischenbildern.

    .venv/bin/python sim/gas/video.py [--a video_A --b video_B] -> sim/gas/video_verteilung.mp4 (+ _vorschau.png)
"""
import argparse, glob, json, os, re, subprocess, tempfile
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HIER = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("--a", default="video_A"); ap.add_argument("--b", default="video_B")
ap.add_argument("--fps", type=int, default=12); a = ap.parse_args()


def lade(name):
    d = os.path.join(HIER, "laeufe", name)
    m = json.load(open(os.path.join(d, "fall_meta.json")))["meta"]
    nx, ny = m["nx"] // 4, m["ny"] // 4
    bilder = sorted(glob.glob(os.path.join(d, "bild_*.bin")), key=lambda f: int(re.findall(r"(\d+)", os.path.basename(f))[0]))
    schritte = [int(re.findall(r"(\d+)", os.path.basename(f))[0]) for f in bilder]
    fr = [np.fromfile(f, dtype=np.float32)[: nx * ny].reshape(ny, nx) for f in bilder]
    e = json.load(open(os.path.join(d, "ergebnis.json")))
    return m, schritte, fr, e


mA, sA, fA, eA = lade(a.a); mB, sB, fB, eB = lade(a.b)
n = min(len(fA), len(fB))
vmax = np.percentile(np.concatenate([fA[-1].ravel(), fB[-1].ravel()]), 99.0)
gA, gB = mA["geometrie"], mB["geometrie"]
tmp = tempfile.mkdtemp(prefix="video_", dir=os.path.join(HIER, "laeufe"))
for k in range(n):
    fig, ax = plt.subplots(2, 1, figsize=(12.8, 7.2), dpi=100)
    for axx, fr, g, e, titel in ((ax[0], fA[k], gA, eA, "A: wie CAD — Luft ein und aus oben (U-Anordnung)"),
                                 (ax[1], fB[k], gB, eB, "B: Auslass diagonal unten (Z-Anordnung)")):
        axx.imshow(fr, origin="lower", extent=[g["x0"], g["x1"], g["y0"], g["y1"]], cmap="magma", vmin=0, vmax=vmax, aspect="equal")
        axx.set_title("%s   →  am Ende max/min = %.2f" % (titel, e["verteilung"]["maldistribution_max_min"]), fontsize=10)
        axx.set_xticks([]); axx.set_yticks([])
    fig.suptitle("Luftverteilung in der Kathodenplatte einer PEM-Zelle (FluidX3D, 27 Mio. Zellen) — Schritt %d" % sA[k], fontsize=11)
    fig.text(0.01, 0.01, "Helligkeit = Strömungsgeschwindigkeit (tiefengemittelt). 50 Kanäle 1 × 0,4 mm, 280 mm lang.", fontsize=8)
    fig.tight_layout(rect=(0, 0.02, 1, 0.96)); fig.savefig(os.path.join(tmp, "f%04d.png" % k)); plt.close(fig)
    if k == n - 1:
        import shutil; shutil.copy(os.path.join(tmp, "f%04d.png" % k), os.path.join(HIER, "video_verteilung_vorschau.png"))
aus = os.path.join(HIER, "video_verteilung.mp4")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(a.fps), "-i", os.path.join(tmp, "f%04d.png"),
                "-vf", "tpad=stop_mode=clone:stop_duration=2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", aus], check=True)
import shutil; shutil.rmtree(tmp)
print(json.dumps(dict(video=aus, bilder=n, sekunden=round(n / a.fps + 2, 1))))
