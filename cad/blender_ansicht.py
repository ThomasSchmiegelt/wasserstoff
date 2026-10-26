# blender_ansicht.py — öffnet das Modell gerendert durch die Kamera
#   blender brennstoffzelle_stack.blend -P blender_ansicht.py
# Ansicht wechseln: Taste 0 auf dem Nummernblock = Kamera, Z = Shading-Menü
import bpy

def ansicht():
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            sp = area.spaces.active
            sp.shading.type = 'RENDERED'
            sp.region_3d.view_perspective = 'CAMERA'
            sp.overlay.show_overlays = False
    return None   # Timer nur einmal

bpy.app.timers.register(ansicht, first_interval=1.0)
