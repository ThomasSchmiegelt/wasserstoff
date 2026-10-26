#!/usr/bin/env python3
"""Gegenrechnung der Membran-FEM mit ElmerFEM (isotroper Vergleichsfall LF2, gleiche Werte wie
membran_fem.py --isotrop). gmsh (fusion-venv) -> ElmerGrid 14 2 -> ElmerSolver (HeatSolve als
Traeger der Quelldehnung, StressSolve ebener Dehnungszustand).
    /home/cae/hermes/fusion/.venv/bin/python sim/membran/elmer_vergleich.py
"""
import json, os, subprocess, sys
import numpy as np
HIER = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(HIER, "elmer")
sys.path.insert(0, HIER)
import membran_fem as mf
import gmsh

lf = mf.lastfall("nr211", 80.0, 1.0, 0.06, 0.0, isotrop=True)
tg, tm = mf.GDL["dicke_mm"], mf.MEMBRANEN["nr211"]["dicke_mm"]
E_g, nu_g = mf.GDL["Ey"] * 5, 0.1

gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0); gmsh.model.add("m")
o = gmsh.model.occ
r = [o.addRectangle(0, y0, 0, 1.0, h) for y0, h in ((0, tg), (tg, tm), (tg + tm, tg))]
cut = [o.addRectangle(0.5, -0.1, 0, 0.0, 1.0)] if False else []
o.fragment([(2, t) for t in r], [])
# Steg/Kanal-Teilung der Raender: Linie x = 0,5 durch alles
l = o.addLine(o.addPoint(0.5, 0, 0), o.addPoint(0.5, 2 * tg + tm, 0))
o.fragment(o.getEntities(2), [(1, l)]); o.synchronize()
surf = {}
for d, t in gmsh.model.getEntities(2):
    y = gmsh.model.occ.getCenterOfMass(2, t)[1]
    surf.setdefault("mem" if tg < y < tg + tm else "gdl", []).append(t)
gmsh.model.addPhysicalGroup(2, surf["gdl"], 1); gmsh.model.addPhysicalGroup(2, surf["mem"], 2)
H = 2 * tg + tm; rb = {"unten_steg": [], "oben_steg": [], "sym": [], "kanal": []}
for d, t in gmsh.model.getEntities(1):
    b = gmsh.model.getBoundingBox(1, t); xc = 0.5 * (b[0] + b[3]); yc = 0.5 * (b[1] + b[4])
    if abs(b[1]) < 1e-5 and abs(b[4]) < 1e-5: rb["unten_steg" if xc < 0.5 else "kanal"].append(t)
    elif abs(b[1] - H) < 1e-5 and abs(b[4] - H) < 1e-5: rb["oben_steg" if xc < 0.5 else "kanal"].append(t)
    elif abs(b[0] - b[3]) < 1e-5 and (abs(b[0]) < 1e-5 or abs(b[0] - 1) < 1e-5): rb["sym"].append(t)
for k, (n, ts) in enumerate(rb.items(), 1): gmsh.model.addPhysicalGroup(1, ts, k)
gmsh.option.setNumber("Mesh.MeshSizeMax", 0.01)
f = gmsh.model.mesh.field; fb = f.add("Box")
for k, v in dict(VIn=0.0025, VOut=0.01, XMin=0, XMax=1, YMin=tg - 0.01, YMax=tg + tm + 0.01).items(): f.setNumber(fb, k, v)
f.setAsBackgroundMesh(fb); gmsh.option.setNumber("Mesh.ElementOrder", 2)
gmsh.model.mesh.generate(2); os.makedirs(W, exist_ok=True)
gmsh.option.setNumber("Mesh.MshFileVersion", 2.2); gmsh.write(os.path.join(W, "netz.msh")); gmsh.finalize()
subprocess.run(["ElmerGrid", "14", "2", "netz.msh", "-autoclean", "-out", "netz"], cwd=W, check=True, capture_output=True)
e0 = lf["eps_eigen"]
sif = f"""Header
  Mesh DB "." "netz"
End
Simulation
  Coordinate System = Cartesian 2D
  Simulation Type = Steady
  Steady State Max Iterations = 1
  Post File = "lf2.vtu"
End
Body 1
  Equation = 1
  Material = 1
End
Body 2
  Equation = 1
  Material = 2
End
Material 1  ! GDL isotrop (Vergleichsfall)
  Youngs Modulus = {E_g}
  Poisson Ratio = {nu_g}
  Heat Conductivity = 1.0
  Heat Expansion Coefficient = 0.0
  Reference Temperature = 0.0
End
Material 2  ! Membran NR-211, 80 C, a = 1
  Youngs Modulus = {lf['E_MPa']}
  Poisson Ratio = 0.4
  Heat Conductivity = 1.0
  Heat Expansion Coefficient = {e0 * 1.4}   ! alpha' = alpha (1+nu): Elmer-2D ohne z-Waermedehnung (B-BZ-007)
  Reference Temperature = 0.0
End
Equation 1
  Active Solvers(2) = 1 2
End
Solver 1  ! Traeger der Quelldehnung: T = 1 ueberall
  Equation = Heat Equation
  Procedure = "HeatSolve" "HeatSolver"
  Variable = Temperature
  Linear System Solver = Direct
  Linear System Direct Method = UMFPack
End
Solver 2
  Equation = Linear elasticity
  Procedure = "StressSolve" "StressSolver"
  Variable = -dofs 2 Displacement
  Calculate Stresses = True
  Displace Mesh = False
  Linear System Solver = Direct
  Linear System Direct Method = UMFPack
End
Boundary Condition 1  ! Steg unten (Anoden-BPP)
  Target Boundaries = 1
  Temperature = 1.0
  Displacement 1 = 0.0
  Displacement 2 = 0.0
End
Boundary Condition 2  ! Steg oben (Kathoden-BPP), Verpressung
  Target Boundaries = 2
  Temperature = 1.0
  Displacement 1 = 0.0
  Displacement 2 = -0.06
End
Boundary Condition 3  ! Symmetrie
  Target Boundaries = 3
  Temperature = 1.0
  Displacement 1 = 0.0
End
Boundary Condition 4  ! Kanal frei
  Target Boundaries = 4
  Temperature = 1.0
End
"""
open(os.path.join(W, "lf2.sif"), "w").write(sif)
open(os.path.join(W, "ELMERSOLVER_STARTINFO"), "w").write("lf2.sif\n1\n")
r = subprocess.run(["ElmerSolver", "lf2.sif"], cwd=W, capture_output=True, text=True)
open(os.path.join(W, "elmer.log"), "w").write(r.stdout + r.stderr)
import glob
vtu = sorted(glob.glob(os.path.join(W, "netz", "lf2*.vtu")) + glob.glob(os.path.join(W, "lf2*.vtu")))
import meshio
m = meshio.read(vtu[-1]); P = m.points
keys = list(m.point_data)
def feld(name):
    for k in keys:
        if k.lower() == name: return m.point_data[k]
    raise KeyError(name + " in " + str(keys))
sxx = feld("stress_xx"); syy = feld("stress_yy"); sxy = feld("stress_xy")
# Membranknoten ueber die Koerper-ID (nicht ueber Koordinaten) und ohne Grenzflaechenknoten
c = m.cells[0].data; gid = m.cell_data["GeometryIds"][0]
n_m = set(np.unique(c[gid == 2])); n_g = set(np.unique(c[gid == 1]))
mm = np.zeros(len(P), bool); mm[list(n_m - n_g)] = True
# sigma_z korrekt nachrechnen (eps_z = 0): sigma_z = nu (sx + sy) - E e0
szz = 0.4 * (sxx + syy) - lf["E_MPa"] * e0
vm = mf.von_mises(sxx, syy, szz, sxy)
erg = dict(hinweis="Elmer StressSolve 2D: alpha*(1+nu) und sigma_z nachgerechnet", elmer=dict(sx_min=float(sxx[mm].min()), sz_min=float(szz[mm].min()), vm_max=float(vm[mm].max())),
           python=dict(sx_min=lf["sx_min"], sz_min=lf["sz_min"], vm_max=lf["vm_max"]))
erg["abweichung_vm_rel"] = erg["elmer"]["vm_max"] / erg["python"]["vm_max"] - 1
json.dump(erg, open(os.path.join(HIER, "elmer_vergleich.json"), "w"), indent=1)
print(json.dumps(erg))
