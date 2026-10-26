#!/usr/bin/env python3
"""Split paper_bz_flugbetrieb.pdf pro Kapitel (pdfseparate) + Merge (pdfunite).
TOC-geleitet: liest die section-Eintraege aus .toc -> exakte Seitenraenger.
Ausgabe: pdfs/ (16 Datei
en + PLAN.txt) + paper_zusammen_gefuegt.pdf.
"""
import re, subprocess, os, sys, glob, shutil

ENTWURF = os.path.dirname(os.path.abspath(__file__))
PDF = os.path.join(ENTWURF, "paper_bz_flugbetrieb.pdf")
TOC = os.path.join(ENTWURF, "paper_bz_flugbetrieb.toc")
OUT = os.path.join(ENTWURF, "pdfs")
MERGED = os.path.join(ENTWURF, "paper_zusammen_gefuegt.pdf")

def sh(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.returncode != 0:
        print("FATAL:", cmd, "\n", r.stderr); sys.exit(1)
    return r.stdout

def npages(p):
    return int(sh(f"pdfinfo {p} | grep '^Pages'").strip().split()[-1])

# 1) Seitenzahl
pages = npages(PDF)

# 2) Sections aus der TOC (level-1 = \section)
secs = []
for line in open(TOC, encoding="utf8"):
    m = re.match(r'\\contentsline\s*{section}\{\\numberline\s*{(\d+)}(.+?)\}{(\d+)}', line)
    if m:
        secs.append((int(m.group(1)), m.group(2).strip(), int(m.group(3))))
secs.sort(key=lambda s: s[2])
print(f"Pages={pages}, Sections={len(secs)}")

# 3) Segmente
segs = []
if secs and secs[0][2] > 1:
    segs.append(("00_titel_abstract", 1, secs[0][2]-1))
for i, (num, title, page) in enumerate(secs):
    end = secs[i+1][2]-1 if i+1 < len(secs) else pages
    clean = re.sub(r'\\[a-zA-Z]+(\[[^\]]*\])?', '', title)
    # Nicht-Alphanumerik (außer Bindestrich) -> Unterstrich, Leerzeichen -> Unterstrich
    clean = re.sub(r'[^a-zA-Z0-9äöüßÄÖÜ -]', '_', clean)
    clean = clean.replace(' ', '_')
    clean = re.sub(r'_+', '_', clean).strip('_')[:38]
    segs.append((f"kapitel{num:02d}_{clean}", page, end))
    print(f"  kap{num}: S.{page}-{end}  ({title[:52]})")

# 4) Ausfuehren
os.makedirs(OUT, exist_ok=True)
for f in os.listdir(OUT):
    if f.endswith(".pdf"):
        os.unlink(os.path.join(OUT, f))

files = []
for name, p1, p2 in segs:
    out = os.path.join(OUT, name + ".pdf")
    base = os.path.join(OUT, f"__tmp_{name}")
    if p1 == p2:
        sh(f"pdfseparate -f {p1} -l {p2} {PDF} {base}.pdf")
        parts = [base + ".pdf"]
    else:
        sh(f"pdfseparate -f {p1} -l {p2} {PDF} {base}-%d.pdf")
        parts = sorted(glob.glob(f"{base}-[0-9]*.pdf"),
                       key=lambda p: int(re.search(r'-(\d+)\.pdf$', p).group(1)))
    if len(parts) == 1:
        shutil.move(parts[0], out)
    else:
        sh(f"pdfunite {' '.join(parts)} {out}")
        for p in parts: os.unlink(p)
    got = npages(out)
    exp = p2 - p1 + 1
    assert got == exp, f"{name}: erwartet {exp}, bekommt {got}"
    files.append((name + ".pdf", f"{p1}-{p2}"))
    print(f"  OK {name}.pdf ({got} S.)")

# 5) PLAN.txt
with open(os.path.join(OUT, "PLAN.txt"), "w") as f:
    for fn, rng in files:
        f.write(f"{fn}\t{rng}\n")

# 6) Merge
order = " ".join(os.path.join(OUT, fn) for fn, _ in files)
sh(f"pdfunite {order} {MERGED}")
mp = npages(MERGED)
assert mp == pages, f"Merge-Seiten {mp} != {pages}"
print(f"MERGE VERIFIZIERT: {MERGED} = {mp} Seiten")
print("DONE — 16 Splits + Merge OK.")
