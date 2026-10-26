# ============================================================
# bz_stack.py — Parametrisches Blender-Modell eines PEM-Brennstoffzellen-Stacks
#
# Aufruf (ohne GUI):
#   blender -b -P bz_stack.py                 -> .blend, .glb, .stl
#   blender -b -P bz_stack.py -- --render     -> zusätzlich PNG-Renderings (CPU, ~15 min)
#   blender -b -P bz_stack.py -- --vorschau   -> schnelle kleine Test-Renderings
#   blender -b -P bz_stack.py -- --variante=v2 [--render]  -> optimierte Zelle nach der Berechnung (cad/v2/)
#
# Variante v2 (Erkenntnisse aus sim/, Bericht Kap. 10, Befunde B-BZ-004..010):
#   - Luft aus diagonal unten (Z-Anordnung) statt oben (U): max/min Kanalluft 2,15 -> 1,07 (FluidX3D Variante C)
#   - Verteilerzone 25 mm statt 10 mm (Manifold nach außen, Platte +30 mm), H2 ein dafür oben rechts
#   - CCM mit ePTFE-verstärkter Membran 15 µm + Subgasket (PEN) über der Kante der aktiven Fläche
#   - Plattenbefeuchter (Rechnung setzt 50 % r.F. am Eintritt voraus, v1 hat keinen)
#   - Kühler auf Heißtag-Start ausgelegt (2,1 kg/s Kühlluft): Netz 560 x 440 statt 280 x 220 mm, 2 Lüfter
# In Blender öffnen:  blender brennstoffzelle_stack.blend
#
# Auslegung (Bericht Kap. 8, Annahme 50 kW / 180 V):
#   250 Zellen x 0,72 V = 180 V;  50 kW / 180 V = 278 A
#   278 A / 1,0 A/cm^2  = ~280 cm^2 aktive Fläche (280 x 100 mm)
# Alle Maße in mm (werden intern in m umgerechnet).
# ============================================================
import bpy, bmesh, math, os, sys
from mathutils import Vector

HIER = os.path.dirname(os.path.abspath(__file__))
RENDER = "--render" in sys.argv or "--vorschau" in sys.argv
VORSCHAU = "--vorschau" in sys.argv   # kleine, schnelle Testbilder
VARIANTE = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--variante=")), "v1")
V2 = VARIANTE == "v2"
AUS = os.path.join(HIER, "v2") if V2 else HIER        # Ausgabeordner (.blend, .glb, .stl, Renderings)
os.makedirs(AUS, exist_ok=True)

# --- Parameter -------------------------------------------------
N_ZELLEN      = 250      # Zellen im Stack
BPP_DICKE     = 1.0      # Bipolarplatte (metallisch, SS316L beschichtet)
MEA_DICKE     = 0.3      # MEA + Dichtung je Zelle
VERTEILER_B   = 25.0 if V2 else 10.0   # Verteilerzone zwischen Manifold und aktiver Fläche
MX            = 140.0 + VERTEILER_B + 15.0   # x-Mitte der Manifolds (30 mm breit)
PLATTE_X      = 2 * (MX + 25.0)        # Zellplatte Länge (inkl. Manifold-Zonen): v1 380, v2 410
PLATTE_Z      = 140.0    # Zellplatte Höhe
AKTIV_X       = 280.0    # aktive Fläche Länge
AKTIV_Z       = 100.0    # aktive Fläche Höhe
KANAL_B       = 1.0      # Flowfield-Kanalbreite
KANAL_T       = 0.4      # Flowfield-Kanaltiefe
STEG_B        = 1.0      # Steg zwischen Kanälen
ENDPLATTE     = (PLATTE_X + 40.0, 25.0, 190.0)   # Aluminium-Endplatte (x, Dicke, z)
ISOLATOR_D    = 3.0      # PEEK-Isolierplatte
KOLLEKTOR_D   = 2.0      # Kupfer-Stromabnehmer
ZUGSTANGE_R   = 5.0      # M10
EXPLOSION_ABSTAND = 45.0 # Abstand der Lagen in der Explosionsansicht

# Manifolds: (Name, Medium, x-Mitte, z-Mitte, Breite, Höhe, Rohr-Ø)
# links Eintritt Luft/Kühlung + Austritt H2, rechts umgekehrt (Gegenstrom)
# v1: Luft ein/aus beide oben (U-Anordnung); v2: Luft aus unten rechts (Z), H2 ein dafür oben rechts
Z_LUFT_AUS, Z_H2_EIN = (-40, 40) if V2 else (40, -40)
MANIFOLDS = [
    ("Luft_ein",     "luft",  -MX,  40, 30, 40, 36),
    ("Kuehlung_ein", "kuehl", -MX,   0, 30, 24, 22),
    ("H2_aus",       "h2",    -MX, -40, 30, 24, 18),
    ("Luft_aus",     "luft",   MX, Z_LUFT_AUS, 30, 40, 36),
    ("Kuehlung_aus", "kuehl",  MX,   0, 30, 24, 22),
    ("H2_ein",       "h2",     MX, Z_H2_EIN, 30, 24, 18),
]

MM = 0.001
def v(x, y, z): return Vector((x * MM, y * MM, z * MM))

# --- Szene leeren ---------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
szene = bpy.context.scene
szene.unit_settings.system = 'METRIC'
szene.unit_settings.length_unit = 'MILLIMETERS'

def sammlung(name, eltern=None):
    c = bpy.data.collections.new(name)
    (eltern or szene.collection).children.link(c)
    return c

# --- Materialien ----------------------------------------------
def material(name, farbe, metall=0.0, rau=0.5, transmission=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*farbe, 1)
    p.inputs["Metallic"].default_value = metall
    p.inputs["Roughness"].default_value = rau
    for key in ("Transmission Weight", "Transmission"):
        if key in p.inputs:
            p.inputs[key].default_value = transmission
            break
    p.inputs["Alpha"].default_value = alpha
    m.diffuse_color = (*farbe, alpha)
    return m

MAT = {
    "alu":       material("Aluminium",          (0.78, 0.79, 0.81), 1.0, 0.32),
    "peek":      material("PEEK_Isolator",      (0.72, 0.62, 0.45), 0.0, 0.40),
    "kupfer":    material("Kupfer",             (0.80, 0.47, 0.33), 1.0, 0.35),
    "bpp":       material("Bipolarplatte",      (0.56, 0.56, 0.58), 1.0, 0.30),   # SS316L beschichtet
    "dichtung":  material("Dichtung_MEA",       (0.42, 0.10, 0.06), 0.0, 0.60),   # Silikon
    "anschluss": material("Stutzen_PA66GF",     (0.018, 0.018, 0.02), 0.0, 0.45), # schwarzer Kunststoff
    "gdl":       material("GDL_Kohlepapier",    (0.04, 0.04, 0.04), 0.0, 0.90),
    "membran":   material("Membran_Nafion",     (0.95, 0.85, 0.45), 0.0, 0.15, 0.7),
    "membran_v": material("Membran_ePTFE_verstaerkt", (0.93, 0.93, 0.90), 0.0, 0.25, 0.4),
    "subgasket": material("Subgasket_PEN",      (0.75, 0.45, 0.08), 0.0, 0.20, 0.5),
    "kat":       material("Katalysator_PtC",    (0.015, 0.015, 0.015), 0.2, 0.60),
    "stahl":     material("Stahl",              (0.62, 0.63, 0.65), 1.0, 0.30),
    "edelstahl": material("Edelstahl_316",      (0.63, 0.63, 0.64), 1.0, 0.20),   # H2-Verschraubung
    "rohr316":   material("Edelstahlrohr_316",  (0.60, 0.60, 0.61), 1.0, 0.30),
    "schlauch":  material("Schlauch_EPDM",      (0.025, 0.025, 0.027), 0.0, 0.65),
    "hv":        material("HV_Kabel_orange",    (0.90, 0.20, 0.02), 0.0, 0.50),
    "pp_tank":   material("PP_Behaelter",       (0.88, 0.88, 0.84), 0.0, 0.35, 0.35),
    "pcb":       material("Leiterplatte",       (0.04, 0.28, 0.10), 0.0, 0.40),
    "alu_rohr":  material("Aluminium_Rohr",     (0.72, 0.73, 0.74), 1.0, 0.35),
    "netz":      material("Kuehlernetz",        (0.20, 0.21, 0.22), 0.8, 0.50),
    "glas":      material("Manometerglas",      (0.92, 0.94, 0.95), 0.0, 0.05, 0.9),
    "h2":        material("Medium_H2",          (0.95, 0.75, 0.05), 0.3, 0.35),
    "luft":      material("Medium_Luft",        (0.10, 0.35, 0.85), 0.3, 0.35),
    "kuehl":     material("Medium_Kuehlung",    (0.10, 0.65, 0.25), 0.3, 0.35),
}

def gussoberflaeche(m, korn=1500.0, staerke=0.25):
    """Feine Rauheit wie bei Druckguss (Noise -> Bump, nur für Renderings)."""
    nt = m.node_tree
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = korn
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = staerke
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])

MAT["guss"] = material("Aluminium_Druckguss", (0.58, 0.59, 0.60), 1.0, 0.50)
gussoberflaeche(MAT["guss"], korn=700.0, staerke=0.08)

# --- Geometrie-Helfer -----------------------------------------
def objekt(name, bm, mat, coll, ort=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = v(*ort)
    ob.data.materials.append(mat)
    coll.objects.link(ob)
    return ob

def quader(name, gx, gy, gz, mat, coll, ort=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for vert in bm.verts:
        vert.co.x *= gx * MM; vert.co.y *= gy * MM; vert.co.z *= gz * MM
    return objekt(name, bm, mat, coll, ort)

def zylinder(name, r, laenge, mat, coll, ort=(0, 0, 0), segmente=48):
    """Zylinder entlang der Stack-Achse y."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segmente,
                          radius1=r * MM, radius2=r * MM, depth=laenge * MM)
    for vert in bm.verts:   # Achse z -> y
        vert.co = Vector((vert.co.x, vert.co.z, -vert.co.y))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return objekt(name, bm, mat, coll, ort)


def fase(ob, breite=0.5, segmente=2):
    """Kleine Kantenfase/-rundung: echte Kanten fangen Licht (Realismus)."""
    b = ob.modifiers.new("Fase", 'BEVEL')
    b.width = breite * MM; b.segments = segmente; b.limit_method = 'ANGLE'
    return ob

def bool_anwenden(ob, schneider, op='DIFFERENCE'):
    """Boolean mit einem Objekt oder einer Sammlung ausführen und fest anwenden."""
    mod = ob.modifiers.new("Bool", 'BOOLEAN')
    mod.operation = op
    mod.solver = 'EXACT'
    if isinstance(schneider, bpy.types.Collection):
        mod.operand_type = 'COLLECTION'; mod.collection = schneider
    else:
        mod.object = schneider
    dg = bpy.context.evaluated_depsgraph_get()
    neu = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    alt = ob.data; ob.data = neu; bpy.data.meshes.remove(alt)
    neu.name = ob.name

def manifold_schneider(name, y0, dicke, eltern, dx=0.0):
    """Sammlung mit Quadern an den Manifold-Positionen (für Bohrungen), dx = Versatz in x."""
    c = bpy.data.collections.new(name)
    eltern.children.link(c)
    for (n, _, x, z, b, h, _) in MANIFOLDS:
        quader(f"{name}_{n}", b, dicke + 2, h, MAT["stahl"], c, (x + dx, y0, z))
    c.hide_render = True; c.hide_viewport = True
    return c

def rahmen(name, gx, gy, gz, fx, fz, mat, coll, ort):
    """Platte mit rechteckigem Fenster (Dichtungsrahmen)."""
    ob = quader(name, gx, gy, gz, mat, coll, ort)
    fenster = quader(name + "_fenster", fx, gy + 2, fz, mat, coll, ort)
    bool_anwenden(ob, fenster)
    bpy.data.objects.remove(fenster)
    bool_anwenden(ob, manifold_schneider("Schnitt_" + name, ort[1], gy, C_HILF, ort[0]))
    return ob

# --- Sammlungen -----------------------------------------------
C_STACK   = sammlung("Stack")
C_ZELLEN  = sammlung("Zellen", C_STACK)
C_ENDE    = sammlung("Endplatten_Spannsystem", C_STACK)
C_ANSCHL  = sammlung("Medienanschluesse", C_STACK)
C_EXPL    = sammlung("Explosion_Einzelzelle")
C_PERI    = sammlung("Peripherie_BOP")
C_HILF    = sammlung("Hilfsgeometrie")
C_HILF.hide_render = True; C_HILF.hide_viewport = True

# --- Aufbau entlang y (Stack-Achse) ---------------------------
PITCH = BPP_DICKE + MEA_DICKE
ex, ed, ez = ENDPLATTE
y = 0.0
y_endplatte_a = y + ed / 2;            y += ed
y_iso_a       = y + ISOLATOR_D / 2;    y += ISOLATOR_D
y_koll_a      = y + KOLLEKTOR_D / 2;   y += KOLLEKTOR_D
y_zellen_0    = y;                     y += N_ZELLEN * PITCH
y_koll_b      = y + KOLLEKTOR_D / 2;   y += KOLLEKTOR_D
y_iso_b       = y + ISOLATOR_D / 2;    y += ISOLATOR_D
y_endplatte_b = y + ed / 2;            y += ed
STACK_LAENGE  = y

# Zellen: eine Wiederholeinheit (BPP + MEA/Dichtung), per Array-Modifier vervielfacht
bpp = quader("Bipolarplatte", PLATTE_X, BPP_DICKE, PLATTE_Z, MAT["bpp"], C_ZELLEN,
             (0, y_zellen_0 + BPP_DICKE / 2, 0))
mea = quader("MEA_Dichtung", PLATTE_X - 2, MEA_DICKE, PLATTE_Z - 2, MAT["dichtung"], C_ZELLEN,
             (0, y_zellen_0 + BPP_DICKE + MEA_DICKE / 2, 0))
for ob in (bpp, mea):
    bool_anwenden(ob, manifold_schneider("Schnitt_" + ob.name, ob.location.y / MM, 1, C_HILF))
    arr = ob.modifiers.new("Zellenzahl", 'ARRAY')
    arr.count = N_ZELLEN
    arr.use_relative_offset = False
    arr.use_constant_offset = True
    arr.constant_offset_displace = (0, PITCH * MM, 0)

# Stromabnehmer (Kupfer) mit Anschlussfahne, Isolierplatten (PEEK)
for seite, yk, yi, xf in (("Plus", y_koll_a, y_iso_a, -120), ("Minus", y_koll_b, y_iso_b, 120)):
    k = quader(f"Stromabnehmer_{seite}", PLATTE_X, KOLLEKTOR_D, PLATTE_Z, MAT["kupfer"], C_ENDE, (0, yk, 0))
    fahne = quader(f"Fahne_{seite}", 40, KOLLEKTOR_D, 60, MAT["kupfer"], C_HILF,
                   (xf, yk, PLATTE_Z / 2 + 30 - 5))
    bool_anwenden(k, fahne, 'UNION')
    loch = zylinder(f"Fahnenloch_{seite}", 5.5, 10, MAT["stahl"], C_HILF, (xf, yk, PLATTE_Z / 2 + 40))
    bool_anwenden(k, loch)
    iso = quader(f"Isolator_{seite}", PLATTE_X + 12, ISOLATOR_D, PLATTE_Z + 12, MAT["peek"], C_ENDE, (0, yi, 0))
    fase(k, 0.4); fase(iso, 0.5)
    if seite == "Plus":   # Medien laufen nur durch die Nassseite (Endplatte A)
        bool_anwenden(k, manifold_schneider("Schnitt_koll", yk / MM, KOLLEKTOR_D, C_HILF))
        bool_anwenden(iso, manifold_schneider("Schnitt_iso", yi / MM, ISOLATOR_D, C_HILF))

# Endplatten: Aluminium-Druckguss (dünne Grundplatte, Außenverrippung, Augen, Gussradien)
EP_BODEN   = 8.0    # Grundplatte (Innenseite, liegt am Isolator an)
EP_WAND    = 6.0    # umlaufender Rand
EP_RIPPE   = 4.0    # Rippendicke
RIPPEN_X   = (-110, -55, 0, 55, 110)   # senkrechte Rippen
RIPPEN_Z   = (-40, 0, 40)              # waagerechte Rippen
ZS_X = (-MX, -55, 55, MX)                         # Zugstangen-Positionen
ZS_Z = (PLATTE_Z / 2 + 14, -(PLATTE_Z / 2 + 14))

def druckguss_endplatte(name, ye, aussen, nass):
    """aussen = -1: Außenseite zeigt nach -y (Nassseite), +1: nach +y."""
    h = ed - EP_BODEN                              # Rippenhöhe
    y_boden = ye - aussen * (ed / 2 - EP_BODEN / 2)
    y_rippe = ye + aussen * (ed / 2 - h / 2) - aussen * 0.5   # 0,5 mm Überlappung
    e = quader(name, ex, EP_BODEN, ez, MAT["guss"], C_ENDE, (0, y_boden, 0))
    teile = sammlung(name + "_Rippen", C_HILF)
    def rippe(n, gx, gz, x, z):
        quader(f"{name}_{n}", gx, h + 1, gz, MAT["guss"], teile, (x, y_rippe, z))
    # umlaufender Rand
    rippe("rand_o", ex, EP_WAND, 0, ez / 2 - EP_WAND / 2)
    rippe("rand_u", ex, EP_WAND, 0, -ez / 2 + EP_WAND / 2)
    rippe("rand_l", EP_WAND, ez, -ex / 2 + EP_WAND / 2, 0)
    rippe("rand_r", EP_WAND, ez, ex / 2 - EP_WAND / 2, 0)
    # Rippengitter
    for x in RIPPEN_X:
        rippe(f"rippe_x{x}", EP_RIPPE, ez, x, 0)
    for z in RIPPEN_Z:
        rippe(f"rippe_z{z}", ex, EP_RIPPE, 0, z)
    # Augen um die Zugstangen
    for x in ZS_X:
        for z in ZS_Z:
            zylinder(f"{name}_auge_{x}_{z}", 13, h + 1, MAT["guss"], teile, (x, y_rippe, z), 40)
    # runde Anschlussdome an den Manifolds (nur Nassseite)
    if nass:
        for (n, _, x, z, b, hh, d) in MANIFOLDS:
            zylinder(f"{name}_dom_{n}", d / 2 + 9, h + 1, MAT["guss"], teile, (x, y_rippe, z), 64)
    bool_anwenden(e, teile, 'UNION')
    if nass:
        # Übergang: innen eckige Tasche (Manifold der Zellen), nach außen runde Bohrung (Stutzen)
        schnitt = sammlung(name + "_Anschlussschnitt", C_HILF)
        tasche_t = EP_BODEN - 2
        y_innen = ye - aussen * (ed / 2 - tasche_t / 2) + aussen * 0.5
        for (n, _, x, z, b, hh, d) in MANIFOLDS:
            quader(f"{name}_tasche_{n}", b, tasche_t + 1, hh, MAT["guss"], schnitt, (x, y_innen, z))
            zylinder(f"{name}_bohrung_{n}", d / 2 - 2, ed + 2, MAT["guss"], schnitt, (x, ye, z), 64)
        bool_anwenden(e, schnitt)
    # Gussradien
    bev = e.modifiers.new("Gussradien", 'BEVEL')
    bev.width = 1.5 * MM; bev.segments = 2; bev.limit_method = 'ANGLE'
    bev.harden_normals = False
    return e

druckguss_endplatte("Endplatte_Nassseite", y_endplatte_a, -1, True)
druckguss_endplatte("Endplatte_Trockenseite", y_endplatte_b, +1, False)

# Zugstangen M10 mit Muttern und Scheiben
for ix, x in enumerate(ZS_X):
    for iz, z in enumerate(ZS_Z):
        n = f"{ix}{iz}"
        st = zylinder(f"Zugstange_{n}", ZUGSTANGE_R, STACK_LAENGE + 30, MAT["stahl"], C_ENDE,
                      (x, STACK_LAENGE / 2, z), 24)
        for ym, sgn in ((0, -1), (STACK_LAENGE, 1)):
            sch = zylinder(f"Scheibe_{n}_{sgn}", 10, 2, MAT["stahl"], C_ENDE, (x, ym + sgn * 1, z), 32)
            mu = zylinder(f"Mutter_{n}_{sgn}", 9.5, 8, MAT["stahl"], C_ENDE, (x, ym + sgn * 6, z), 6)
            fase(sch, 0.3); fase(mu, 0.8)
        # Bohrung in den Endplatten
        for e in ("Endplatte_Nassseite", "Endplatte_Trockenseite"):
            b = zylinder(f"Bohrung_{n}_{e}", ZUGSTANGE_R + 0.5, 60, MAT["stahl"], C_HILF,
                         (x, bpy.data.objects[e].location.y / MM, z), 24)
            bool_anwenden(bpy.data.objects[e], b)

# --- H2-Anschluss: Klemmringverschraubung in Swagelok-Bauart (Edelstahl 316) ------
# Gerades Einschraubstück für Rohr-AD 12 mm. Maße angenähert, KEIN Original-CAD.
# Liegt in cad/swagelok/ ein Originalteil (.stl/.obj von cad.swagelok.com), wird
# stattdessen dieses verwendet. Erwartet: Teilachse = +z, Dichtfläche bei z = 0, Maße in mm;
# sonst ORIGINAL_DREHUNG / ORIGINAL_VERSATZ anpassen.
SW_ROHR_AD      = 12.0   # Rohr-Außendurchmesser
SW_ROHR_WAND    = 1.0
SW_KOERPER_SW   = 24.0   # Schlüsselweite Gehäuse-Sechskant
SW_MUTTER_SW    = 22.0   # Schlüsselweite Überwurfmutter
ORIGINAL_DIR      = os.path.join(HIER, "swagelok")
ORIGINAL_DREHUNG  = (90.0, 0.0, 0.0)   # Grad; +z des Teils -> -y (aus der Endplatte heraus)
ORIGINAL_VERSATZ  = (0.0, 0.0, 0.0)    # mm
ORIGINAL_SKALA    = 1.0                # 1.0 = Datei in mm

def sechskant(name, schluesselweite, laenge, mat, coll, ort):
    ob = zylinder(name, schluesselweite / math.sqrt(3), laenge, mat, coll, ort, 6)
    return fase(ob, 0.8)

def swagelok_bauart(n, x, z):
    """Einschraubstück: Dichtring · Gehäuse-SW · Gewinde · Überwurfmutter · Rohr."""
    teile = []
    teile.append(zylinder(f"H2_Dichtring_{n}", 11.5, 1.0, MAT["anschluss"], C_ANSCHL, (x, -0.5, z), 64))
    teile.append(sechskant(f"H2_Gehaeuse_{n}", SW_KOERPER_SW, 10, MAT["edelstahl"], C_ANSCHL, (x, -6, z)))
    gew = zylinder(f"H2_Gewinde_{n}", 9.5, 3, MAT["edelstahl"], C_ANSCHL, (x, -12, z), 64)
    for i in range(2):   # angedeutete Gewindegänge im sichtbaren Spalt
        rille = zylinder(f"H2_Rille_{n}_{i}", 10.0, 0.5, MAT["edelstahl"], C_HILF, (x, -11.3 - i * 1.2, z), 64)
        innen = zylinder(f"H2_Rille_i_{n}_{i}", 9.1, 0.6, MAT["edelstahl"], C_HILF, (x, -11.3 - i * 1.2, z), 64)
        bool_anwenden(rille, innen)
        bool_anwenden(gew, rille)
    teile.append(gew)
    teile.append(sechskant(f"H2_Mutter_{n}", SW_MUTTER_SW, 14, MAT["edelstahl"], C_ANSCHL, (x, -20.5, z)))
    # Mutter-Rückseite: Kegel zum Rohr hin
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=64, radius1=9.5 * MM, radius2=7.2 * MM, depth=3 * MM)
    for p in bm.verts:
        p.co = Vector((p.co.x, -p.co.z, p.co.y))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    teile.append(objekt(f"H2_Mutterkegel_{n}", bm, MAT["edelstahl"], C_ANSCHL, (x, -29, z)))
    rohr = zylinder(f"H2_Rohr_{n}", SW_ROHR_AD / 2, 55, MAT["rohr316"], C_ANSCHL, (x, -45, z), 64)
    bohr = zylinder(f"H2_Rohrbohrung_{n}", SW_ROHR_AD / 2 - SW_ROHR_WAND, 60, MAT["rohr316"], C_HILF, (x, -45, z), 64)
    bool_anwenden(rohr, bohr)
    teile.append(fase(rohr, 0.3))
    return teile

def original_teil():
    """Originalteil aus cad/swagelok/ importieren (erste .stl/.obj), sonst None."""
    if not os.path.isdir(ORIGINAL_DIR):
        return None
    dateien = sorted(f for f in os.listdir(ORIGINAL_DIR) if f.lower().endswith((".stl", ".obj")))
    if not dateien:
        return None
    pfad = os.path.join(ORIGINAL_DIR, dateien[0])
    vorher = set(bpy.data.objects)
    if pfad.lower().endswith(".stl"):
        try:
            bpy.ops.wm.stl_import(filepath=pfad)
        except AttributeError:
            bpy.ops.import_mesh.stl(filepath=pfad)
    else:
        bpy.ops.wm.obj_import(filepath=pfad)
    neu = [o for o in bpy.data.objects if o not in vorher and o.type == 'MESH']
    if not neu:
        return None
    for o in neu:   # Materialien des Imports durch Edelstahl ersetzen
        o.data.materials.clear(); o.data.materials.append(MAT["edelstahl"])
    with bpy.context.temp_override(active_object=neu[0], selected_editable_objects=neu):
        bpy.ops.object.join()
    teil = neu[0]
    for c in list(teil.users_collection):
        c.objects.unlink(teil)
    C_HILF.objects.link(teil)
    teil.scale = (ORIGINAL_SKALA * MM,) * 3
    teil.rotation_euler = tuple(math.radians(w) for w in ORIGINAL_DREHUNG)
    print("ORIGINALTEIL", dateien[0])
    return teil

H2_ORIGINAL = original_teil()

# Medienanschlüsse an der Nassseite: Luft/Kühlung als schwarze Kunststoff-Stutzen (PA66-GF)
# mit Haltewulst für Schnellkupplung und farbigem Markierungsring; H2 metallisch (s. oben)
for (n, medium, x, z, b, h, d) in MANIFOLDS:
    if medium == "h2":
        if H2_ORIGINAL:
            kopie = H2_ORIGINAL.copy(); kopie.data = H2_ORIGINAL.data.copy()
            kopie.name = f"H2_Swagelok_{n}"
            C_ANSCHL.objects.link(kopie)
            kopie.location = v(x + ORIGINAL_VERSATZ[0], ORIGINAL_VERSATZ[1], z + ORIGINAL_VERSATZ[2])
        else:
            swagelok_bauart(n, x, z)
        continue
    flansch = zylinder(f"Flansch_{n}", d / 2 + 7, 6, MAT["anschluss"], C_ANSCHL, (x, -3, z), 64)
    rohr = zylinder(f"Stutzen_{n}", d / 2, 45, MAT["anschluss"], C_ANSCHL, (x, -22.5, z), 64)
    wulst = zylinder(f"Wulst_{n}", d / 2 + 1.5, 3, MAT["anschluss"], C_HILF, (x, -38, z), 64)
    bool_anwenden(rohr, wulst, 'UNION')
    bohr = zylinder(f"Bohr_{n}", d / 2 - 2, 60, MAT["anschluss"], C_HILF, (x, -22.5, z), 64)
    bool_anwenden(rohr, bohr)
    bool_anwenden(flansch, bohr)
    ring = zylinder(f"Markierung_{n}", d / 2 + 0.8, 4, MAT[medium], C_ANSCHL, (x, -11, z), 64)
    innen = zylinder(f"Markierung_innen_{n}", d / 2 - 0.3, 6, MAT[medium], C_HILF, (x, -11, z), 64)
    bool_anwenden(ring, innen)
    for ob, w in ((flansch, 0.8), (rohr, 0.5), (ring, 0.3)):
        fase(ob, w)

# --- Peripherie (Balance of Plant) vor der Nassseite ------------------------------
# Luft: Filter -> E-Turboverdichter -> Ladeluftkühler -> "Luft ein"
# "Luft aus" -> Zyklon-Wasserabscheider -> Abluft/Wasserdampf-Austritt; Kondensat-Ablass
# H2: Tankleitung -> Absperrventil -> Druckregler -> Ejektor -> "H2 ein"
# "H2 aus" -> Anoden-Wasserabscheider -> Rezirkulation zum Ejektor; Purge -> Abluft
# Anordnung und Maße sind schematisch-plausibel, keine Auslegung.
BODEN_Z = -ez / 2 - 0.1

def zyl(name, r, laenge, mat, coll, ort, achse="z", segmente=48, r2=None):
    """Zylinder/Kegel entlang x, y oder z (r2 = Radius am +Ende für Kegel)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segmente, radius1=r * MM,
                          radius2=(r if r2 is None else r2) * MM, depth=laenge * MM)
    for p in bm.verts:
        if achse == "x":   p.co = Vector((p.co.z, p.co.y, -p.co.x))
        elif achse == "y": p.co = Vector((p.co.x, p.co.z, -p.co.y))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = objekt(name, bm, mat, coll, ort)
    for poly in ob.data.polygons:
        poly.use_smooth = segmente > 8
    return ob

def leitung(name, punkte, r, mat, coll=C_PERI, biegeradius=None):
    """Rohr/Schlauch entlang eines Polygonzugs (mm) mit gerundeten Biegungen."""
    pts = [Vector(q) for q in punkte]
    rb = biegeradius or 3 * r
    pfad = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        d = min(rb, (b - a).length / 2, (c - b).length / 2)
        s0 = b - (b - a).normalized() * d
        s1 = b + (c - b).normalized() * d
        for k in range(9):
            t = k / 8
            pfad.append((1 - t) ** 2 * s0 + 2 * (1 - t) * t * b + t ** 2 * s1)
    pfad.append(pts[-1])
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('POLY'); sp.points.add(len(pfad) - 1)
    for i, q in enumerate(pfad):
        sp.points[i].co = (q.x * MM, q.y * MM, q.z * MM, 1)
    cu.bevel_depth = r * MM; cu.bevel_resolution = 6; cu.use_fill_caps = True
    tmp = bpy.data.objects.new(name + "_kurve", cu); coll.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp); bpy.data.curves.remove(cu)
    me.name = name; me.materials.clear(); me.materials.append(mat)
    for poly in me.polygons:
        poly.use_smooth = True
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
    return ob

def schelle(name, r, ort, achse):
    """Schlauchschelle (Edelstahlband)."""
    return fase(zyl(name, r + 1.2, 8, MAT["edelstahl"], C_PERI, ort, achse, 48), 0.3)

def magnetventil(name, ort, groesse=36):
    """Ventilkörper (Edelstahl) mit schwarzer Spule und Stecker."""
    x, y, z = ort
    fase(quader(name + "_Koerper", groesse, groesse, groesse, MAT["edelstahl"], C_PERI, ort), 1.0)
    fase(zyl(name + "_Spule", groesse * 0.45, groesse * 1.1, MAT["anschluss"], C_PERI,
             (x, y, z + groesse * 1.05), "z", 48), 1.0)
    fase(quader(name + "_Stecker", 14, 18, 12, MAT["anschluss"], C_PERI,
                (x + groesse * 0.45 + 6, y, z + groesse * 1.2)), 0.8)

# ---------- Luftversorgung (links) ----------
LUFT_Y = -290    # Achse Filter/Verdichter
LUFT_Z = -35
# Ansaugfilter (Kunststoffgehäuse, Ansaugstutzen nach -y)
fase(zyl("Luftfilter_Gehaeuse", 60, 170, MAT["anschluss"], C_PERI, (-430, LUFT_Y, LUFT_Z), "x", 64), 4)
for i, xx in enumerate((-480, -380)):
    zyl(f"Luftfilter_Spannband_{i}", 61.5, 10, MAT["edelstahl"], C_PERI, (xx, LUFT_Y, LUFT_Z), "x", 64)
fase(zyl("Luftfilter_Ansaugung", 30, 60, MAT["anschluss"], C_PERI, (-480, LUFT_Y - 75, LUFT_Z), "y", 48), 2)
zyl("Luftfilter_Ansaugoeffnung", 26, 4, MAT["gdl"], C_PERI, (-480, LUFT_Y - 104, LUFT_Z), "y", 48)
fase(zyl("Luftfilter_Austritt", 24, 15, MAT["anschluss"], C_PERI, (-337, LUFT_Y, LUFT_Z), "x", 48), 1)
# elektrischer Turboverdichter: Spiralgehäuse + Motor mit Kühlrippen
fase(zyl("Verdichter_Spirale", 58, 35, MAT["guss"], C_PERI, (-280, LUFT_Y, LUFT_Z), "x", 64), 3)
fase(zyl("Verdichter_Spirale_Wulst", 62, 20, MAT["guss"], C_PERI, (-283, LUFT_Y, LUFT_Z), "x", 64), 6)
fase(zyl("Verdichter_Eintritt", 24, 33, MAT["guss"], C_PERI, (-313, LUFT_Y, LUFT_Z), "x", 48), 1)
fase(zyl("Verdichter_Austritt", 18, 45, MAT["guss"], C_PERI, (-280, LUFT_Y + 22, 5), "y", 48), 1)
motor = fase(zyl("Verdichter_Motor", 45, 135, MAT["guss"], C_PERI, (-192, LUFT_Y, LUFT_Z), "x", 64), 2)
rippe = zyl("Verdichter_Kuehlrippen", 48, 2.5, MAT["guss"], C_PERI, (-245, LUFT_Y, LUFT_Z), "x", 64)
a = rippe.modifiers.new("Rippen", 'ARRAY'); a.count = 12
a.use_relative_offset = False; a.use_constant_offset = True; a.constant_offset_displace = (9 * MM, 0, 0)
fase(zyl("Verdichter_Deckel", 40, 8, MAT["guss"], C_PERI, (-121, LUFT_Y, LUFT_Z), "x", 64), 2)
for i, xx in enumerate((-235, -150)):
    fase(quader(f"Verdichter_Fuss_{i}", 22, 80, 16, MAT["guss"], C_PERI, (xx, LUFT_Y, BODEN_Z + 8)), 1)
fase(quader("Verdichter_HV_Stecker", 36, 28, 18, MAT["hv"], C_PERI, (-190, LUFT_Y, LUFT_Z + 52)), 2)
leitung("Verdichter_HV_Kabel", [(-190, LUFT_Y, LUFT_Z + 60), (-190, LUFT_Y, 45),
        (-190, LUFT_Y - 60, 45), (-190, LUFT_Y - 160, BODEN_Z + 5)], 5, MAT["hv"], biegeradius=30)
# Filter -> Verdichter: kurzer Schlauch mit Schellen
leitung("Schlauch_Filter_Verdichter", [(-350, LUFT_Y, LUFT_Z), (-322, LUFT_Y, LUFT_Z)], 26, MAT["schlauch"])
for i, xx in enumerate((-345, -327)):
    schelle(f"Schelle_FV_{i}", 26, (xx, LUFT_Y, LUFT_Z), "x")
# wassergekühlter Ladeluftkühler (Netz + Endkästen), steht auf dem Boden
LLK = (-300, -120)
fase(quader("LLK_Netz", 66, 110, 140, MAT["netz"], C_PERI, (LLK[0], LLK[1], BODEN_Z + 75)), 1)
for i, yy in enumerate((LLK[1] - 65, LLK[1] + 65)):
    fase(quader(f"LLK_Endkasten_{i}", 72, 22, 150, MAT["alu_rohr"], C_PERI, (LLK[0], yy, BODEN_Z + 75)), 3)
fase(zyl("LLK_Eintritt", 18, 30, MAT["alu_rohr"], C_PERI, (-280, LLK[1] - 90, 5), "y", 48), 1)
fase(zyl("LLK_Austritt", 20, 30, MAT["alu_rohr"], C_PERI, (LLK[0] + 45, LLK[1] + 60, 40), "x", 48), 1)
for i, yy in enumerate((LLK[1] - 30, LLK[1] + 30)):   # Kühlmittelanschlüsse
    fase(zyl(f"LLK_Kuehlmittel_{i}", 8, 25, MAT["anschluss"], C_PERI, (LLK[0], yy, BODEN_Z + 160), "z", 32), 0.5)
# Verdichter -> LLK (Silikonschlauch), LLK -> "Luft ein"
leitung("Schlauch_Verdichter_LLK", [(-280, LUFT_Y + 40, 5), (-280, LLK[1] - 100, 5)], 20, MAT["schlauch"])
for i, yy in enumerate((LUFT_Y + 42, LLK[1] - 102)):
    schelle(f"Schelle_VL_{i}", 20, (-280, yy, 5), "y")
if not V2:
    leitung("Schlauch_LLK_Luft_ein", [(LLK[0] + 52, LLK[1] + 60, 40), (-MX, LLK[1] + 60, 40),
            (-MX, -25, 40)], 20.5, MAT["schlauch"], biegeradius=30)
schelle("Schelle_Luft_ein", 20.5, (-MX, -33, 40), "y")
schelle("Schelle_LLK_aus", 20.5, (LLK[0] + 55, LLK[1] + 60, 40), "x")

# ---------- Luft aus -> Wasserabscheider -> Abluft (rechts) ----------
WA = (330, -150)   # Achse Zyklon-Wasserabscheider
fase(zyl("Wasserabscheider_Behaelter", 45, 130, MAT["edelstahl"], C_PERI, (WA[0], WA[1], 45), "z", 64), 1)
fase(zyl("Wasserabscheider_Deckel", 50, 10, MAT["edelstahl"], C_PERI, (WA[0], WA[1], 115), "z", 64), 1)
zyl("Wasserabscheider_Konus", 12, 40, MAT["edelstahl"], C_PERI, (WA[0], WA[1], -40), "z", 64, r2=45)
fase(zyl("Wasserabscheider_Eintritt", 20, 40, MAT["edelstahl"], C_PERI, (WA[0] - 60, WA[1] + 30, 80), "x", 48), 1)
for i in range(3):   # Standbeine
    w = math.radians(90 + i * 120)
    zyl(f"Wasserabscheider_Bein_{i}", 4, 75, MAT["edelstahl"], C_PERI,
        (WA[0] + 40 * math.cos(w), WA[1] + 40 * math.sin(w), BODEN_Z + 37.5), "z", 16)
magnetventil("Kondensat_Ablassventil", (WA[0], WA[1], -75), 26)
leitung("Kondensat_Ablauf", [(WA[0] + 13, WA[1], -80), (WA[0] + 40, WA[1], -80),
        (WA[0] + 60, WA[1], BODEN_Z + 6), (WA[0] + 170, WA[1], BODEN_Z + 6)], 6, MAT["schlauch"])
if V2:   # Luft aus unten rechts: nach vorn, hoch zum Abscheider-Eintritt
    leitung("Schlauch_Luft_aus_Abscheider", [(MX, -25, Z_LUFT_AUS), (MX, -130, Z_LUFT_AUS), (MX, -130, 80),
            (WA[0] - 75, WA[1] + 30, 80)], 21.5, MAT["schlauch"], biegeradius=35)
else:
    leitung("Schlauch_Luft_aus_Abscheider", [(MX, -25, 40), (MX, -95, 40), (215, WA[1] + 30, 80),
            (WA[0] - 75, WA[1] + 30, 80)], 21.5, MAT["schlauch"], biegeradius=35)
schelle("Schelle_Luft_aus", 21.5, (MX, -33, Z_LUFT_AUS), "y")
schelle("Schelle_Abscheider_ein", 21.5, (WA[0] - 72, WA[1] + 30, 80), "x")
# Abluftleitung (Luft + Wasserdampf) mit Austrittsdüse
ABLUFT_ENDE_Y = -430
if V2:   # Abluft gibt im Befeuchter (über dem Stack) Wasser an die trockene Zuluft ab, dann ins Freie
    BEF = (0, 45, 190)                 # Plattenbefeuchter: Mitte, 200 x 100 x 100 mm
    leitung("Abluftleitung", [(WA[0], WA[1], 118), (WA[0], WA[1], 215), (WA[0], 20, 215), (BEF[0] + 120, 20, 215)],
            22, MAT["alu_rohr"], biegeradius=45)
    leitung("Abluftleitung_Befeuchter_aus", [(BEF[0] + 120, 70, 165), (250, 70, 165), (250, ABLUFT_ENDE_Y, 165)],
            22, MAT["alu_rohr"], biegeradius=45)
    zyl("Abluft_Austrittsduese", 22, 35, MAT["alu_rohr"], C_PERI, (250, ABLUFT_ENDE_Y - 17, 165), "y", 64, r2=34)
else:
    leitung("Abluftleitung", [(WA[0], WA[1], 118), (WA[0], WA[1], 170), (WA[0], ABLUFT_ENDE_Y, 170)],
            22, MAT["alu_rohr"], biegeradius=45)
    zyl("Abluft_Austrittsduese", 22, 35, MAT["alu_rohr"], C_PERI, (WA[0], ABLUFT_ENDE_Y - 17, 170), "y", 64, r2=34)

# ---------- v2: Plattenbefeuchter über dem Stack (schematisch) ----------
# trocken: LLK -> Befeuchter (Vorderseite oben) -> Befeuchter (Vorderseite unten) -> "Luft ein"
# feucht:  Abscheider -> Befeuchter (rechts oben) -> Befeuchter (rechts unten) -> Abluft
if V2:
    fase(quader("Befeuchter_Gehaeuse", 176, 100, 100, MAT["alu_rohr"], C_PERI, BEF), 3)
    for sx in (-1, 1):
        fase(quader(f"Befeuchter_Deckel_{sx}", 12, 104, 104, MAT["anschluss"], C_PERI, (BEF[0] + sx * 94, BEF[1], BEF[2])), 2)
    for i in range(5):   # Sicken / Spannbänder
        quader(f"Befeuchter_Sicke_{i}", 3, 102, 102, MAT["edelstahl"], C_PERI, (BEF[0] - 60 + 30 * i, BEF[1], BEF[2]))
    for n, zz in (("ein", 215), ("aus", 165)):
        fase(zyl(f"Befeuchter_Trocken_{n}", 22, 22, MAT["anschluss"], C_PERI, (-70, BEF[1] - 59, zz), "y", 48), 1)
        zyl(f"Befeuchter_Markierung_{n}", 22.8, 4, MAT["luft"], C_PERI, (-70, BEF[1] - 64, zz), "y", 48)
    for n, yy, zz in (("ein", 20, 215), ("aus", 70, 165)):
        fase(zyl(f"Befeuchter_Feucht_{n}", 24, 22, MAT["anschluss"], C_PERI, (BEF[0] + 109, yy, zz), "x", 48), 1)
    leitung("Schlauch_LLK_Befeuchter", [(LLK[0] + 52, LLK[1] + 60, 40), (-232, LLK[1] + 60, 40), (-232, LLK[1] + 60, 215),
            (-232, -110, 215), (-70, -110, 215), (-70, -25, 215)], 20.5, MAT["schlauch"], biegeradius=30)
    leitung("Schlauch_Befeuchter_Luft_ein", [(-70, -25, 165), (-70, -80, 165), (-MX, -80, 165), (-MX, -80, 40),
            (-MX, -25, 40)], 20.5, MAT["schlauch"], biegeradius=30)

# ---------- Wasserstoffversorgung (rechts unten) ----------
H2_Y, H2_Z = -300, -64
fase(quader("H2_Modul_Grundplatte", 240, 110, 6, MAT["guss"], C_PERI, (390, H2_Y, BODEN_Z + 3)), 1)
for xx in (285, 495):
    quader(f"H2_Modul_Saeule_{xx}", 12, 12, BODEN_Z * -1 + H2_Z - 16, MAT["edelstahl"], C_PERI,
           (xx, H2_Y, (BODEN_Z + 6 + H2_Z - 10) / 2))
magnetventil("H2_Absperrventil", (470, H2_Y, H2_Z), 36)
# Druckregler mit Federhaube, Stellknopf und Manometer
fase(quader("H2_Druckregler_Koerper", 50, 45, 45, MAT["edelstahl"], C_PERI, (400, H2_Y, H2_Z)), 1.5)
fase(zyl("H2_Druckregler_Haube", 24, 45, MAT["edelstahl"], C_PERI, (400, H2_Y, H2_Z + 45), "z", 64), 1.5)
fase(zyl("H2_Druckregler_Knopf", 9, 16, MAT["anschluss"], C_PERI, (400, H2_Y, H2_Z + 75), "z", 32), 1)
zyl("H2_Manometer_Anschluss", 5, 18, MAT["edelstahl"], C_PERI, (400, H2_Y - 31, H2_Z + 5), "y", 24)
fase(zyl("H2_Manometer_Gehaeuse", 24, 14, MAT["edelstahl"], C_PERI, (400, H2_Y - 47, H2_Z + 5), "y", 64), 1.5)
zyl("H2_Manometer_Zifferblatt", 21, 1, MAT["membran"], C_PERI, (400, H2_Y - 54.6, H2_Z + 5), "y", 64)
zyl("H2_Manometer_Glas", 21.5, 1, MAT["glas"], C_PERI, (400, H2_Y - 55.5, H2_Z + 5), "y", 64)
# Ejektor (Treibstrahlpumpe) mit Saugstutzen für die Rezirkulation
fase(zyl("H2_Ejektor", 14, 70, MAT["edelstahl"], C_PERI, (320, H2_Y, H2_Z), "x", 48), 1)
fase(zyl("H2_Ejektor_Saugstutzen", 9, 30, MAT["edelstahl"], C_PERI, (320, H2_Y + 22, H2_Z), "y", 32), 0.5)
# Leitungen (Edelstahl 12 x 1)
R_H2 = SW_ROHR_AD / 2
leitung("H2_Tankleitung", [(640, H2_Y, H2_Z), (488, H2_Y, H2_Z)], R_H2, MAT["rohr316"])
fase(sechskant("H2_Tankleitung_Mutter", SW_MUTTER_SW, 14, MAT["edelstahl"], C_PERI, (630, H2_Y, H2_Z)), 0.8)
bpy.data.objects["H2_Tankleitung_Mutter"].rotation_euler = (0, 0, math.radians(90))
leitung("H2_Ventil_Regler", [(452, H2_Y, H2_Z), (425, H2_Y, H2_Z)], R_H2, MAT["rohr316"])
leitung("H2_Regler_Ejektor", [(375, H2_Y, H2_Z), (355, H2_Y, H2_Z)], R_H2, MAT["rohr316"])
if V2:   # H2 ein oben rechts
    leitung("H2_Ejektor_Stack", [(285, H2_Y, H2_Z), (225, H2_Y, H2_Z), (225, -95, H2_Z),
            (225, -95, Z_H2_EIN), (MX, -95, Z_H2_EIN), (MX, -70, Z_H2_EIN)], R_H2, MAT["rohr316"], biegeradius=20)
else:
    leitung("H2_Ejektor_Stack", [(285, H2_Y, H2_Z), (225, H2_Y, H2_Z), (225, -140, H2_Z),
            (MX, -140, H2_Z), (MX, -140, -40), (MX, -70, -40)], R_H2, MAT["rohr316"], biegeradius=20)

# ---------- H2 aus: Anoden-Wasserabscheider, Rezirkulation, Purge (links unten) ----------
AWA = (-MX, -135)
fase(zyl("Anoden_Wasserabscheider", 22, 80, MAT["edelstahl"], C_PERI, (AWA[0], AWA[1], -20), "z", 48), 1)
fase(zyl("Anoden_Wasserabscheider_Deckel", 25, 8, MAT["edelstahl"], C_PERI, (AWA[0], AWA[1], 24), "z", 48), 1)
leitung("H2_Stack_Abscheider", [(-MX, -70, -40), (-MX, AWA[1] + 20, -40)], R_H2, MAT["rohr316"])
magnetventil("H2_Purgeventil", (AWA[0], AWA[1], -74), 24)
# Rezirkulation: Abscheider oben -> Ejektor-Saugstutzen
leitung("H2_Rezirkulation", [(AWA[0], AWA[1], 28), (AWA[0], AWA[1], 40), (AWA[0], -230, 40),
        (320, -230, 40), (320, -230, H2_Z), (320, H2_Y + 37, H2_Z)], R_H2 - 1, MAT["rohr316"], biegeradius=20)
# Purge-Leitung in die Abluft (H2-Verdünnung)
leitung("H2_Purgeleitung", [(AWA[0] - 12, AWA[1], -74), (AWA[0] - 30, AWA[1], -74),
        (AWA[0] - 30, -210, BODEN_Z + 8), (WA[0], -210, BODEN_Z + 8), (WA[0], -210, 152)]
        + ([(WA[0], -172, 152)] if V2 else []), 4, MAT["rohr316"], biegeradius=15)

# ---------- Kühlkreis: Kühlung aus -> Kühler (Lüfter) -> Pumpe -> Kühlung ein ----------
# Ausgleichsbehälter über dem Kühler, Ionentauscher im Bypass (Kühlmittel muss
# elektrisch schwach leitend bleiben, weil die Bipolarplatten auf HV-Potential liegen).
# v1: Netz 280 x 220 mm, 1 Lüfter (schematisch). v2: auf Heißtag-Start ausgelegt (sim/surrogat: 50 kW, 2,1 kg/s
# Kühlluft bei 40 °C; Netz-Anströmung ~7 m/s am Boden) -> 560 x 440 mm = 0,25 m², 2 Lüfter.
KUE_B, KUE_H = (560, 440) if V2 else (280, 220)   # Netzbreite (y), -höhe (z)
KUE = (-420, 90 + KUE_B / 2)  # Kühler: Mitte (x, y); Netz steht senkrecht, Luft strömt in x; Vorderkante y = 90
KUE_Z0 = -70                  # Unterkante des Netzes
kz = KUE_Z0 + KUE_H / 2
KW = KUE_B / 2 + 12           # Abstand Wasserkasten-Mitte
fase(quader("Kuehler_Netz", 40, KUE_B, KUE_H, MAT["netz"], C_PERI, (KUE[0], KUE[1], kz)), 0.5)
streifen = quader("Kuehler_Rohre", 2, KUE_B - 4, 2.5, MAT["alu_rohr"], C_PERI, (KUE[0] + 20.5, KUE[1], KUE_Z0 + 6))
a = streifen.modifiers.new("Rohre", 'ARRAY'); a.count = int((KUE_H - 12) / 10.4) + 1
a.use_relative_offset = False; a.use_constant_offset = True; a.constant_offset_displace = (0, 0, 10.4 * MM)
for i, yy in enumerate((KUE[1] - KW, KUE[1] + KW)):   # seitliche Wasserkästen
    fase(quader(f"Kuehler_Wasserkasten_{i}", 50, 24, KUE_H + 16, MAT["anschluss"], C_PERI, (KUE[0], yy, kz)), 2)
for i, yy in enumerate((KUE[1] - KUE_B / 2 + 20, KUE[1] + KUE_B / 2 - 20)):   # Füße
    fase(quader(f"Kuehler_Fuss_{i}", 60, 20, KUE_Z0 - BODEN_Z, MAT["guss"], C_PERI,
                (KUE[0], yy, (KUE_Z0 + BODEN_Z) / 2)), 1)
KUE_EIN_Z = kz + KUE_H / 2 - 30
fase(zyl("Kuehler_Eintritt", 13, 24, MAT["anschluss"], C_PERI, (KUE[0], KUE[1] + KW + 24, KUE_EIN_Z), "y", 48), 1)
fase(zyl("Kuehler_Austritt", 13, 24, MAT["anschluss"], C_PERI, (KUE[0] + 37, KUE[1] - KW, KUE_Z0 + 20), "x", 48), 1)
# Lüfter mit Zarge auf der Außenseite (-x)
zarge = fase(quader("Luefter_Zarge", 10, KUE_B - 10, KUE_H, MAT["anschluss"], C_PERI, (KUE[0] - 27, KUE[1], kz)), 2)
N_LUEFTER = 2 if V2 else 1
R_LUEFTER = min(KUE_H, KUE_B / N_LUEFTER) / 2 - 12      # v1: 98 mm
sk = R_LUEFTER / 98.0
from mathutils import Matrix
for j in range(N_LUEFTER):
    ly = KUE[1] + (j - (N_LUEFTER - 1) / 2) * KUE_B / N_LUEFTER
    oeffnung = zyl(f"Luefter_Oeffnung_{j}", R_LUEFTER, 20, MAT["anschluss"], C_HILF, (KUE[0] - 27, ly, kz), "x", 96)
    bool_anwenden(zarge, oeffnung)
    fase(zyl(f"Luefter_Nabe_{j}", 26 * sk, 22, MAT["anschluss"], C_PERI, (KUE[0] - 30, ly, kz), "x", 48), 3)
    fase(zyl(f"Luefter_Motor_{j}", 32 * sk, 34, MAT["anschluss"], C_PERI, (KUE[0] - 50, ly, kz), "x", 48), 2)
    for i in range(7):
        fl = quader(f"Luefter_Fluegel_{j}_{i}", 3, 34 * sk, 66 * sk, MAT["anschluss"], C_PERI, (KUE[0] - 30, ly, kz))
        anstellung = Matrix.Rotation(math.radians(30), 3, 'Z')   # um die Flügel-Längsachse (radial = z)
        for p in fl.data.vertices:
            p.co = anstellung @ p.co
            p.co.z += 60 * sk * MM                               # von der Nabe nach außen
        fl.rotation_euler = (math.radians(i * 360 / 7), 0, 0)   # um die Lüfterachse x verteilen
    for i, w in enumerate((90, 210, 330)):  # Streben
        st = quader(f"Luefter_Strebe_{j}_{i}", 6, 6, 100 * sk, MAT["anschluss"], C_PERI, (KUE[0] - 60, ly, kz))
        for p in st.data.vertices:
            p.co.z += 50 * sk * MM
        st.rotation_euler = (math.radians(w), 0, 0)
# Ausgleichsbehälter (PP, milchig) mit Verschlussdeckel über dem Kühler
fase(quader("Ausgleichsbehaelter", 70, 130, 80, MAT["pp_tank"], C_PERI, (KUE[0], KUE[1], kz + KUE_H / 2 + 75)), 6)
fase(zyl("Ausgleichsbehaelter_Deckel", 18, 14, MAT["anschluss"], C_PERI,
         (KUE[0], KUE[1] + 30, kz + KUE_H / 2 + 122), "z", 48), 2)
for i, yy in enumerate((KUE[1] - 110, KUE[1] + 110)):
    quader(f"Ausgleichsbehaelter_Halter_{i}", 40, 6, 50, MAT["guss"], C_PERI, (KUE[0], yy, kz + KUE_H / 2 + 30))
leitung("Ausgleich_Statikleitung", [(KUE[0], KUE[1] - 45, kz + KUE_H / 2 + 35),
        (KUE[0], KUE[1] - 45, kz + KUE_H / 2 + 20), (KUE[0] + 40, KUE[1] - 45, kz + KUE_H / 2 + 20),
        (KUE[0] + 40, KUE[1] - KUE_B / 2 + 20, -10), (-330, 100, -10), (-330, 100, -38)], 5, MAT["schlauch"], biegeradius=20)
# elektrische Kühlmittelpumpe: Pumpenkopf (Saugstutzen +y) + Motor
PU = (-330, 45, -50)
fase(zyl("Kuehlmittelpumpe_Kopf", 40, 30, MAT["guss"], C_PERI, PU, "y", 64), 3)
fase(zyl("Kuehlmittelpumpe_Saugstutzen", 12, 22, MAT["guss"], C_PERI, (PU[0], PU[1] + 25, PU[2]), "y", 48), 1)
fase(zyl("Kuehlmittelpumpe_Druckstutzen", 11, 22, MAT["guss"], C_PERI, (PU[0], PU[1], PU[2] + 45), "z", 48), 1)
fase(zyl("Kuehlmittelpumpe_Motor", 30, 70, MAT["anschluss"], C_PERI, (PU[0], PU[1] - 50, PU[2]), "y", 64), 2)
fase(quader("Kuehlmittelpumpe_Stecker", 16, 20, 14, MAT["anschluss"], C_PERI, (PU[0], PU[1] - 60, PU[2] + 36)), 1)
fase(quader("Kuehlmittelpumpe_Konsole", 70, 50, PU[2] - 30 - BODEN_Z, MAT["guss"], C_PERI,
            (PU[0], PU[1] - 30, (PU[2] - 30 + BODEN_Z) / 2)), 1)
# Ionentauscher (Kartusche) im Bypass
IT = (-330, 200)
fase(zyl("Ionentauscher", 34, 150, MAT["pp_tank"], C_PERI, (IT[0], IT[1], BODEN_Z + 80), "z", 64), 4)
fase(zyl("Ionentauscher_Kopf", 37, 18, MAT["anschluss"], C_PERI, (IT[0], IT[1], BODEN_Z + 160), "z", 64), 2)
leitung("Ionentauscher_Zulauf", [(IT[0], IT[1], BODEN_Z + 169), (IT[0], IT[1], BODEN_Z + 190),
        (PU[0] + 45, IT[1], BODEN_Z + 190), (PU[0] + 45, PU[1] + 30, BODEN_Z + 190), (PU[0] + 45, PU[1] + 30, 15),
        (PU[0], PU[1] + 30, 15), (PU[0], PU[1] + 10, 15)], 5, MAT["schlauch"], biegeradius=20)
leitung("Ionentauscher_Ruecklauf", [(IT[0] + 34, IT[1], BODEN_Z + 20), (KUE[0] + 60, KUE[1] - KW, BODEN_Z + 20),
        (KUE[0] + 60, KUE[1] - KW, KUE_Z0 + 20)], 5, MAT["schlauch"], biegeradius=20)
# Hauptschläuche (EPDM, Ø 25)
R_KS = 12.5
Y_KS = KUE[1] + KW + 58     # v1: 440
leitung("Kuehlschlauch_Stack_Kuehler", [(MX, -25, 0), (MX, -75, 0), (250, -75, 0), (250, Y_KS, 0),
        (KUE[0], Y_KS, 0), (KUE[0], Y_KS, KUE_EIN_Z), (KUE[0], KUE[1] + KW + 30, KUE_EIN_Z)], R_KS, MAT["schlauch"], biegeradius=40)
leitung("Kuehlschlauch_Kuehler_Pumpe", [(KUE[0] + 45, KUE[1] - KW, KUE_Z0 + 20), (PU[0], KUE[1] - KW, KUE_Z0 + 20),
        (PU[0], PU[1] + 70, PU[2]), (PU[0], PU[1] + 32, PU[2])], R_KS, MAT["schlauch"], biegeradius=30)
leitung("Kuehlschlauch_Pumpe_Stack", [(PU[0], PU[1], PU[2] + 52), (PU[0], PU[1], 25), (-240, PU[1], 25),
        (-240, -80, 0), (-MX, -80, 0), (-MX, -25, 0)], R_KS, MAT["schlauch"], biegeradius=30)
for name, ort, achse in (("Kuehl_aus", (MX, -33, 0), "y"), ("Kuehl_ein", (-MX, -33, 0), "y"),
                         ("Kuehler_ein", (KUE[0], KUE[1] + KW + 26, KUE_EIN_Z), "y"),
                         ("Kuehler_aus", (KUE[0] + 42, KUE[1] - KW, KUE_Z0 + 20), "x"),
                         ("Pumpe_ein", (PU[0], PU[1] + 30, PU[2]), "y"),
                         ("Pumpe_aus", (PU[0], PU[1], PU[2] + 50), "z")):
    schelle(f"Schelle_{name}", R_KS, ort, achse)

# ---------- Stromseite: Kabelschuhe, HV-Kabel, DC/DC-Wandler, Zellspannungsüberwachung ----------
TAB_Z = PLATTE_Z / 2 + 40            # Höhe der Bohrung in der Cu-Fahne
DC = (0, 190, 200)                   # DC/DC-Wandler (Hochsetzsteller) über dem Stack
DC_G = (260, 180, 70)
for xx in (-110, 110):               # Tragschienen auf den Endplatten
    fase(quader(f"DCDC_Tragschiene_{xx}", 14, STACK_LAENGE, 10, MAT["alu_rohr"], C_PERI,
                (xx, STACK_LAENGE / 2, ez / 2 + 5)), 1)
    for yy in (DC[1] - 70, DC[1] + 70):
        zyl(f"DCDC_Abstandsbolzen_{xx}_{yy}", 6, DC[2] - DC_G[2] / 2 - ez / 2 - 10, MAT["edelstahl"], C_PERI,
            (xx, yy, (DC[2] - DC_G[2] / 2 + ez / 2 + 10) / 2), "z", 24)
fase(quader("DCDC_Gehaeuse", *DC_G, MAT["alu_rohr"], C_PERI, DC), 3)
rip = quader("DCDC_Kuehlrippen", 3, DC_G[1] - 20, 22, MAT["guss"], C_PERI,
             (DC[0] - DC_G[0] / 2 + 15, DC[1], DC[2] + DC_G[2] / 2 + 11))
a = rip.modifiers.new("Rippen", 'ARRAY'); a.count = 24
a.use_relative_offset = False; a.use_constant_offset = True; a.constant_offset_displace = (10 * MM, 0, 0)
fase(quader("DCDC_Typschild", 70, 0.5, 30, MAT["edelstahl"], C_PERI, (DC[0] + 60, DC[1] - DC_G[1] / 2 - 0.3, DC[2])), 0.1)
def hv_stecker(name, ort, achse):
    fase(zyl(name, 15, 26, MAT["hv"], C_PERI, ort, achse, 48), 1.5)
# Eingang + (vorne) und − (hinten), Ausgang zum Antriebsumrichter/Batterie (hinten)
hv_stecker("DCDC_Eingang_Plus", (-120, DC[1] - DC_G[1] / 2 - 12, DC[2]), "y")
hv_stecker("DCDC_Eingang_Minus", (120, DC[1] + DC_G[1] / 2 + 12, DC[2]), "y")
for xx in (-30, 30):
    hv_stecker(f"DCDC_Ausgang_{xx}", (xx, DC[1] + DC_G[1] / 2 + 12, DC[2]), "y")
# Kabelschuhe an den Cu-Fahnen, verschraubt (M10)
for seite, xf, yk, sg in (("Plus", -120, y_koll_a, -1), ("Minus", 120, y_koll_b, 1)):
    ys = yk + sg * (KOLLEKTOR_D / 2 + 2)
    fase(quader(f"Kabelschuh_{seite}", 26, 4, 34, MAT["kupfer"], C_PERI, (xf, ys, TAB_Z + 5)), 1)
    fase(zyl(f"Kabelschuh_Presshuelse_{seite}", 11, 26, MAT["kupfer"], C_PERI, (xf, ys, TAB_Z + 33), "z", 32), 1)
    fase(zyl(f"Fahnenschraube_{seite}", 9.5, 7, MAT["stahl"], C_PERI, (xf, ys + sg * 5.5, TAB_Z), 6), 0.8)
    fase(zyl(f"Fahnenmutter_{seite}", 9.5, 8, MAT["stahl"], C_PERI, (xf, yk - sg * 5.0, TAB_Z), 6), 0.8)
    stecker_y = DC[1] + sg * (DC_G[1] / 2 + 25)
    leitung(f"HV_Kabel_{seite}", [(xf, ys, TAB_Z + 45), (xf, ys, DC[2]), (xf, stecker_y, DC[2])], 10,
            MAT["hv"], biegeradius=35)
for xx in (-30, 30):   # Ausgangskabel nach hinten zum Antriebsumrichter
    yo = DC[1] + DC_G[1] / 2 + 25
    leitung(f"HV_Kabel_Ausgang_{xx}", [(xx, yo, DC[2]), (xx, STACK_LAENGE + 120, DC[2]),
            (xx, STACK_LAENGE + 200, BODEN_Z + 10), (xx, STACK_LAENGE + 330, BODEN_Z + 10)], 10,
            MAT["hv"], biegeradius=60)
    hv_stecker(f"HV_Stecker_Umrichter_{xx}", (xx, STACK_LAENGE + 340, BODEN_Z + 10), "y")
# Zellspannungsüberwachung (CVM): Platine auf der Zellenoberseite + Kabelbaum zum DC/DC
fase(quader("CVM_Platine", 24, N_ZELLEN * PITCH - 20, 2, MAT["pcb"], C_PERI,
            (0, y_zellen_0 + N_ZELLEN * PITCH / 2, PLATTE_Z / 2 + 1.5)), 0.3)
fase(quader("CVM_Stecker", 20, 26, 10, MAT["anschluss"], C_PERI,
            (0, y_zellen_0 + N_ZELLEN * PITCH - 25, PLATTE_Z / 2 + 7.5)), 0.8)
leitung("CVM_Kabel", [(0, y_zellen_0 + N_ZELLEN * PITCH - 25, PLATTE_Z / 2 + 12),
        (0, y_zellen_0 + N_ZELLEN * PITCH - 25, PLATTE_Z / 2 + 40), (0, DC[1] + 60, PLATTE_Z / 2 + 40),
        (0, DC[1] + 60, DC[2] - DC_G[2] / 2)], 3.5, MAT["anschluss"], biegeradius=15)

# --- Explosionsansicht einer Einzelzelle (neben dem Stack) -----
EX0 = Vector((560, 0, 0))   # Versatz in x (mm)

def bpp_mit_flowfield(name, yy):
    """Bipolarplatte: Gaskanäle auf beiden Seiten (Anode der einen, Kathode der Nachbarzelle)."""
    p = quader(name, PLATTE_X, BPP_DICKE, PLATTE_Z, MAT["bpp"], C_EXPL, (EX0.x, yy, 0))
    bool_anwenden(p, manifold_schneider("Schnitt_" + name, yy, BPP_DICKE, C_HILF, EX0.x))
    n_kanal = int(AKTIV_Z // (KANAL_B + STEG_B))
    for seite in (-1, 1):
        yk = yy + seite * (BPP_DICKE / 2 - KANAL_T / 2 + 0.05)
        # parallele Gaskanäle über die aktive Fläche
        k = quader(f"{name}_kanal{seite}", AKTIV_X, KANAL_T + 0.1, KANAL_B, MAT["bpp"], C_HILF,
                   (EX0.x, yk, -AKTIV_Z / 2 + KANAL_B / 2))
        arr = k.modifiers.new("Kanaele", 'ARRAY')
        arr.count = n_kanal
        arr.use_relative_offset = False; arr.use_constant_offset = True
        arr.constant_offset_displace = (0, 0, (KANAL_B + STEG_B) * MM)
        bool_anwenden(p, k)
        # Verteilerzone: Querkanal zwischen Manifold und Flowfield
        for sx in (-1, 1):
            q = quader(f"{name}_verteiler{seite}{sx}", VERTEILER_B - 2, KANAL_T + 0.1, AKTIV_Z, MAT["bpp"], C_HILF,
                       (EX0.x + sx * (AKTIV_X / 2 + VERTEILER_B / 2 - 1), yk, 0))
            bool_anwenden(p, q)
    return p

lagen = [
    ("BPP_Anode",          lambda yy: bpp_mit_flowfield("Expl_BPP_Anode", yy)),
    ("Dichtung_Anode",     lambda yy: rahmen("Expl_Dichtung_Anode", PLATTE_X, 0.4, PLATTE_Z,
                                             AKTIV_X + 4, AKTIV_Z + 4, MAT["dichtung"], C_EXPL, (EX0.x, yy, 0))),
    ("GDL_Anode",          lambda yy: quader("Expl_GDL_Anode", AKTIV_X, 0.25, AKTIV_Z, MAT["gdl"], C_EXPL, (EX0.x, yy, 0))),
    ("CCM",                None),
    ("GDL_Kathode",        lambda yy: quader("Expl_GDL_Kathode", AKTIV_X, 0.25, AKTIV_Z, MAT["gdl"], C_EXPL, (EX0.x, yy, 0))),
    ("Dichtung_Kathode",   lambda yy: rahmen("Expl_Dichtung_Kathode", PLATTE_X, 0.4, PLATTE_Z,
                                             AKTIV_X + 4, AKTIV_Z + 4, MAT["dichtung"], C_EXPL, (EX0.x, yy, 0))),
    ("BPP_Kathode",        lambda yy: bpp_mit_flowfield("Expl_BPP_Kathode", yy)),
]
for i, (n, bau) in enumerate(lagen):
    yy = 40 + i * EXPLOSION_ABSTAND
    if n == "CCM":   # Membran mit beidseitiger Katalysatorschicht
        quader("Expl_Membran", AKTIV_X + 20, 0.1, AKTIV_Z + 20, MAT["membran_v" if V2 else "membran"], C_EXPL, (EX0.x, yy, 0))
        if V2:   # Subgasket (PEN-Folie) überdeckt die Kante der aktiven Fläche um 2 mm (B-BZ-010)
            rahmen("Expl_Subgasket", PLATTE_X, 0.05, PLATTE_Z, AKTIV_X - 4, AKTIV_Z - 4, MAT["subgasket"], C_EXPL,
                   (EX0.x, yy - 0.12, 0))
        for s in (-1, 1):
            quader(f"Expl_Katalysator_{'Kathode' if s > 0 else 'Anode'}", AKTIV_X, 0.03, AKTIV_Z,
                   MAT["kat"], C_EXPL, (EX0.x, yy + s * 0.07, 0))
    else:
        bau(yy)

# Hilfsgeometrie entfernen (wird nach dem Anwenden der Booleans nicht mehr gebraucht)
for ob in list(C_HILF.all_objects):
    bpy.data.objects.remove(ob)
for c in list(C_HILF.children_recursive):
    bpy.data.collections.remove(c)
bpy.data.collections.remove(C_HILF)

# --- Licht, Welt, Kamera --------------------------------------
welt = bpy.data.worlds.new("Welt"); szene.world = welt
welt.use_nodes = True
HDRI = "/usr/share/blender/datafiles/studiolights/world/studio.exr"
wn = welt.node_tree.nodes; wl = welt.node_tree.links
hg_plain = wn["Background"]
hg_plain.inputs["Color"].default_value = (0.10, 0.105, 0.115, 1)   # was die Kamera sieht
hg_plain.inputs["Strength"].default_value = 1.0
if os.path.exists(HDRI):
    env = wn.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(HDRI)
    hg_hdri = wn.new("ShaderNodeBackground"); hg_hdri.inputs["Strength"].default_value = 0.9
    wl.new(env.outputs["Color"], hg_hdri.inputs["Color"])
    pfad = wn.new("ShaderNodeLightPath"); mix = wn.new("ShaderNodeMixShader")
    wl.new(pfad.outputs["Is Camera Ray"], mix.inputs["Fac"])
    wl.new(hg_hdri.outputs["Background"], mix.inputs[1])     # Spiegelungen + Licht
    wl.new(hg_plain.outputs["Background"], mix.inputs[2])    # direkter Blick
    wl.new(mix.outputs["Shader"], wn["World Output"].inputs["Surface"])

def licht(name, typ, ort, energie, groesse=1.0):
    ld = bpy.data.lights.new(name, typ); ld.energy = energie
    if typ == 'AREA': ld.size = groesse
    ob = bpy.data.objects.new(name, ld); ob.location = ort
    szene.collection.objects.link(ob)
    ziel = bpy.data.objects.get("Ziel_Licht") or bpy.data.objects.new("Ziel_Licht", None)
    if ziel.name not in szene.collection.objects: szene.collection.objects.link(ziel)
    ziel.location = (0.25, STACK_LAENGE * MM / 2, 0)
    t = ob.constraints.new('TRACK_TO'); t.target = ziel
    return ob

licht("Hauptlicht", 'AREA', (-1.0, -1.2, 1.4), 110, 1.2)
licht("Fuelllicht", 'AREA', (1.8, -0.6, 0.6), 20, 1.5)
licht("Kante",      'AREA', (0.4, 1.6, 1.0), 60, 1.0)

boden = quader("Boden", 6000, 6000, 1, material("Boden", (0.035, 0.037, 0.042), 0, 0.35),
               szene.collection, (300, 0, -ez / 2 - 0.6))
boden.location.y = 0.2

cam_d = bpy.data.cameras.new("Kamera"); cam_d.lens = 50
cam = bpy.data.objects.new("Kamera", cam_d); szene.collection.objects.link(cam)
szene.camera = cam
ziel_cam = bpy.data.objects.new("Ziel_Kamera", None); szene.collection.objects.link(ziel_cam)
t = cam.constraints.new('TRACK_TO'); t.target = ziel_cam

# Startansicht + Render-Einstellungen in der .blend (Cycles auf CPU, Grafikkarte bleibt frei)
ziel_cam.location = (0.28, 0.20, 0.0); cam.location = (-0.55, -0.75, 0.48); cam_d.lens = 32
szene.render.engine = 'CYCLES'
szene.cycles.device = 'CPU'
szene.cycles.preview_samples = 32
szene.cycles.use_preview_denoising = False
szene.cycles.use_denoising = False   # Debian-Blender ohne OpenImageDenoise

# --- Speichern & Export ---------------------------------------
blend = os.path.join(AUS, "brennstoffzelle_stack.blend")
bpy.context.preferences.filepaths.save_version = 0   # keine .blend1-Sicherung
bpy.ops.wm.save_as_mainfile(filepath=blend)
print("GESPEICHERT", blend)

boden.hide_set(True); boden.hide_render = True
for ob in szene.objects: ob.select_set(ob.type == 'MESH' and ob.name != "Boden")
bpy.ops.export_scene.gltf(filepath=os.path.join(AUS, "brennstoffzelle_stack.glb"),
                          export_format='GLB', export_apply=True, use_selection=True)
try:
    bpy.ops.wm.stl_export(filepath=os.path.join(AUS, "brennstoffzelle_stack.stl"),
                          export_selected_objects=True, apply_modifiers=True, global_scale=1000)
except AttributeError:
    bpy.ops.export_mesh.stl(filepath=os.path.join(AUS, "brennstoffzelle_stack.stl"),
                            use_selection=True, use_mesh_modifiers=True, global_scale=1000)
boden.hide_set(False); boden.hide_render = False

# --- Renderings (CPU, damit die Grafikkarte frei bleibt) -------
if RENDER:
    szene.render.engine = 'CYCLES'
    szene.cycles.device = 'CPU'
    szene.cycles.samples = 24 if VORSCHAU else 384
    szene.cycles.sample_clamp_indirect = 3.0   # Glanzspitzen (Fireflies) begrenzen
    szene.cycles.blur_glossy = 1.0
    szene.cycles.use_denoising = False   # Debian-Blender ohne OpenImageDenoise
    szene.render.resolution_x, szene.render.resolution_y = (800, 500) if VORSCHAU else (1600, 1000)
    szene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in
        szene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
    for look in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try:
            szene.view_settings.look = look; break
        except TypeError:
            pass
    # (Name, Kameraziel m, Kameraort m, Brennweite, Peripherie sichtbar)
    ansichten = [
        ("render_gesamt",    (0.28, 0.20, 0.0),  (-0.55, -0.75, 0.48), 32, False),
        ("render_stack",     (0.0, 0.17, 0.0),   (-0.42, -0.42, 0.30), 40, False),
        ("render_explosion", (0.56, 0.175, 0.0), (1.05, -0.42, 0.30), 40, False),
        ("render_h2_detail", (0.15, -0.03, -0.035), (0.33, -0.27, 0.07), 55, False),
        ("render_system",    (0.03, -0.12, -0.02), (-0.80, -1.05, 0.70), 42, True),
        ("render_system_rechts", (0.18, -0.15, -0.01), (0.85, -0.90, 0.48), 40, True),
        ("render_kuehlkreis", (-0.33, 0.12, 0.02), (-1.20, -0.45, 0.55), 38, True),
        ("render_stromseite", (0.0, 0.20, 0.13), (-0.62, -0.42, 0.72), 40, True),
    ]
    nur = [a for a in sys.argv if a.startswith("--nur=")]
    if nur:   # z.B. --nur=render_system,render_system_rechts
        ansichten = [a for a in ansichten if a[0] in nur[0][6:].split(",")]
    for name, ziel, ort, lens, peripherie in ansichten:
        C_PERI.hide_render = not peripherie
        C_EXPL.hide_render = peripherie and name != "render_gesamt"
        ziel_cam.location = ziel; cam.location = ort; cam_d.lens = lens
        szene.render.filepath = os.path.join(AUS, name + ".png")
        bpy.ops.render.render(write_still=True)
        print("RENDER", szene.render.filepath)
