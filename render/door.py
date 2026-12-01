"""Hero image: an original Georgian solicitors' doorway with a blank brass plate.
Usage: python3 door.py WIDTH SAMPLES OUT.png
The plate is left blank; the website draws the firm name on it live.
"""
import json
import math
import random
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector, Euler

from common import *

W = int(sys.argv[1])
SAMPLES = int(sys.argv[2])
OUT = sys.argv[3]
MODE = sys.argv[4] if len(sys.argv) > 4 else "closed"
H = int(W * 1.25)
random.seed(11)
reset()

stucco = material("stucco", "#E9E6DF", rough=0.82, bump=0.22, bump_scale=130, var=0.05, var_scale=2.2)
stucco_s = material("stucco_smooth", "#F1EFEA", rough=0.65, bump=0.1, bump_scale=160, var=0.03, var_scale=3)
joint = material("joint", "#BDB8AE", rough=0.9)
navy = material("navy_gloss", "#10294F", rough=0.24, coat=0.7, bump=0.05, bump_scale=35,
                stretch=(3, 3, 0.35))
brass = material("brass", "#D3AE63", rough=0.26, metal=1.0, var=0.07, var_scale=7, stretch=(0.4, 1, 9))
plate = material("brass_plate", "#D9BA76", rough=0.37, metal=1.0, var=0.05, var_scale=5, stretch=(0.3, 1, 14))
brass_dk = material("brass_dark", "#8F7038", rough=0.35, metal=1.0)
black = material("iron", "#101114", rough=0.38, metal=0.5, coat=0.2)
slot = material("slot", "#050505", rough=0.9)
stone = material("portland", "#B9B2A4", rough=0.75, bump=0.35, bump_scale=90, var=0.14, var_scale=6)
paving = material("paving", "#77736C", rough=0.85, bump=0.5, bump_scale=70, var=0.2, var_scale=3)
lead = material("planter", "#262B31", rough=0.5, metal=0.4, var=0.15, var_scale=9, bump=0.12)
soil = material("soil", "#1B120B", rough=1.0, bump=0.8, bump_scale=60)
trunk = material("trunk", "#3E2C1D", rough=0.95, bump=0.8, bump_scale=90)

CX = -0.35          # door centre
HW = 0.525          # half door width
ZS = 0.16           # step top
ZD = 2.31           # door head
ZF = 2.45           # fanlight spring line
R = HW              # fanlight radius

# ---------------------------------------------------------------- rusticated wall
pts = [(CX - HW - 0.005, -0.2), (CX + HW + 0.005, -0.2), (CX + HW + 0.005, ZF)]
pts += [(CX + R * math.cos(math.pi * i / 40), ZF + R * math.sin(math.pi * i / 40)) for i in range(1, 40)]
pts += [(CX - HW - 0.005, ZF)]
cutter = prism("cutter", pts, -0.4, 0.6, None)
cutter.hide_render = True
cutter.hide_viewport = True


def cut(ob):
    md = ob.modifiers.new("hole", "BOOLEAN")
    md.operation = "DIFFERENCE"
    md.solver = "EXACT"
    md.object = cutter


row_h, gap = 0.305, 0.016
z = -0.15
row = 0
while z < 3.9:
    bw = 0.74
    x = -2.6 - (bw / 2 if row % 2 else 0)
    while x < 2.6:
        ob = box("blk", x + gap / 2, x + bw - gap / 2, -0.002 * random.random(), 0.34,
                 z + gap / 2, z + row_h - gap / 2, stucco)
        cut(ob)
        add_bevel(ob, 0.008, 2)
        x += bw
    z += row_h
    row += 1
back = box("backing", -2.6, 2.6, 0.022, 0.30, -0.2, 3.9, joint)
cut(back)

# ---------------------------------------------------------------- door surround
for side in (-1, 1):
    inner = CX + side * HW
    outer = CX + side * (HW + 0.165)
    a, b = sorted((inner, outer))
    box("pil", a, b, -0.05, 0.03, ZS, ZD, stucco_s, 0.006)
    box("pil_panel", a + 0.035, b - 0.035, -0.064, -0.04, ZS + 0.34, ZD - 0.17, stucco_s, 0.012, 3)
    box("plinth", a - 0.015, b + 0.015, -0.085, 0.03, ZS, ZS + 0.24, stucco_s, 0.008)
    box("cap1", a - 0.012, b + 0.012, -0.072, 0.03, ZD - 0.11, ZD - 0.075, stucco_s, 0.008)
    box("cap2", a - 0.022, b + 0.022, -0.09, 0.03, ZD - 0.045, ZD, stucco_s, 0.01)

# entablature + dentils
E0, E1 = CX - HW - 0.19, CX + HW + 0.19
box("frieze", E0 + 0.02, E1 - 0.02, -0.062, 0.2, ZD, ZD + 0.075, stucco_s, 0.006)
for i in range(31):
    x = E0 + 0.03 + i * (E1 - E0 - 0.085) / 30
    box("dentil", x, x + 0.025, -0.108, -0.05, ZD + 0.055, ZD + 0.09, stucco_s, 0.004)
box("corn1", E0 - 0.01, E1 + 0.01, -0.13, 0.2, ZD + 0.088, ZD + 0.115, stucco_s, 0.008)
box("corn2", E0 - 0.035, E1 + 0.035, -0.16, 0.2, ZD + 0.113, ZF, stucco_s, 0.012, 3)

# archivolt with keystone
annulus("arch_outer", CX, ZF, R + 0.095, R + 0.165, 0, math.pi, -0.062, 0.05, stucco_s, bevel=0.012)
annulus("arch_mid", CX, ZF, R + 0.035, R + 0.096, 0, math.pi, -0.035, 0.05, stucco_s, bevel=0.007)
annulus("arch_inner", CX, ZF, R - 0.006, R + 0.036, 0, math.pi, -0.052, 0.19, stucco_s, bevel=0.008)
prism("keystone", [(CX - 0.05, ZF + R - 0.01), (CX + 0.05, ZF + R - 0.01),
                   (CX + 0.083, ZF + R + 0.215), (CX - 0.083, ZF + R + 0.215)], -0.11, 0.02, stucco_s, 0.012)

# ---------------------------------------------------------------- fanlight
glass = material("fan_glass", "#1A1410", rough=0.06, coat=1.0, emit="#FFB864", emit_strength=1.0)
nt = glass.node_tree
geo = nt.nodes.new("ShaderNodeNewGeometry")
dist = nt.nodes.new("ShaderNodeVectorMath")
dist.operation = "DISTANCE"
dist.inputs[1].default_value = (CX + 0.05, 0.235, ZF + 0.04)
nt.links.new(geo.outputs["Position"], dist.inputs[0])
rng = nt.nodes.new("ShaderNodeMapRange")
rng.inputs["From Min"].default_value = 0.0
rng.inputs["From Max"].default_value = 0.58
rng.inputs["To Min"].default_value = 2.1
rng.inputs["To Max"].default_value = 0.10
nt.links.new(dist.outputs["Value"], rng.inputs["Value"])
nt.links.new(rng.outputs["Result"], nt.nodes["Principled BSDF"].inputs["Emission Strength"])
fan = [(CX - R, ZF)] + [(CX + R * math.cos(math.pi - math.pi * i / 48),
                         ZF + R * math.sin(math.pi - math.pi * i / 48)) for i in range(1, 49)]
prism("fanglass", fan, 0.235, 0.27, glass)
wood = material("white_paint", "#F4F2EC", rough=0.35, coat=0.3)
annulus("f_rim", CX, ZF, R - 0.035, R + 0.002, 0, math.pi, 0.19, 0.24, wood, bevel=0.006)
annulus("f_hub", CX, ZF, 0.15, 0.172, 0, math.pi, 0.205, 0.24, wood, bevel=0.004)
box("f_sill", CX - R, CX + R, 0.185, 0.24, ZF, ZF + 0.028, wood, 0.005)
for k in range(1, 8):
    a = math.pi * k / 8
    c, s = math.cos(a), math.sin(a)
    tube("spoke", [(CX + 0.16 * c, 0.218, ZF + 0.16 * s), (CX + (R - 0.02) * c, 0.218, ZF + (R - 0.02) * s)],
         0.0085, wood, 4)
for k in range(8):
    a = math.pi * (k + 0.5) / 8
    px, pz = CX + 0.40 * math.cos(a), ZF + 0.40 * math.sin(a)
    arc = []
    for i in range(17):
        t = a - math.pi / 2 + math.pi * i / 16
        arc.append((px + 0.076 * math.cos(t), 0.218, pz + 0.076 * math.sin(t)))
    tube("swag", arc, 0.0055, wood, 4)

# ---------------------------------------------------------------- six-panel door
DF = 0.185  # front face of the door
_before = set(bpy.context.collection.objects)
box("jamb_l", CX - HW - 0.012, CX - HW + 0.028, -0.02, 0.26, ZS, ZD, wood, 0.006)
box("jamb_r", CX + HW - 0.028, CX + HW, 0.14, 0.26, ZS, ZD, wood, 0.006)
box("head", CX - HW, CX + HW, 0.14, 0.26, ZD - 0.028, ZD + 0.02, wood, 0.006)
box("door_back", CX - HW + 0.025, CX + HW - 0.025, DF + 0.032, DF + 0.07, ZS, ZD - 0.02, navy)
L, Rr = CX - HW + 0.028, CX + HW - 0.028
stile, mid = 0.125, 0.115
rails = [(ZS, ZS + 0.21), (0.93, 1.15), (1.79, 1.89), (ZD - 0.15, ZD - 0.028)]
for a, b in ((L, L + stile), (Rr - stile, Rr)):
    box("stile", a, b, DF, DF + 0.05, ZS, ZD - 0.028, navy, 0.004)
for a, b in rails:
    box("rail", L + stile, Rr - stile, DF + 0.0008, DF + 0.05, a, b, navy, 0.004)
for a, b in zip(rails, rails[1:]):
    box("mullion", CX - mid / 2, CX + mid / 2, DF, DF + 0.05, a[1], b[0], navy, 0.004)
    for x0, x1 in ((L + stile, CX - mid / 2), (CX + mid / 2, Rr - stile)):
        z0, z1 = a[1], b[0]
        m = 0.026
        for bx in ((x0, x0 + m, z0, z1), (x1 - m, x1, z0, z1), (x0 + m, x1 - m, z0, z0 + m), (x0 + m, x1 - m, z1 - m, z1)):
            box("mould", bx[0], bx[1], DF - 0.008, DF + 0.035, bx[2], bx[3], navy, 0.012, 4)
        box("field", x0 + 0.054, x1 - 0.054, DF + 0.006, DF + 0.04, z0 + 0.054, z1 - 0.054, navy, 0.022, 1)

# door furniture
knob_prof = [(0.0, 0.0), (0.062, 0.0), (0.064, 0.008), (0.05, 0.015), (0.022, 0.02), (0.018, 0.04),
             (0.034, 0.05), (0.048, 0.064), (0.05, 0.078), (0.04, 0.094), (0.02, 0.102), (0.0, 0.104)]
lathe("knob", knob_prof, brass, (CX, DF, 1.31), axis="Y")
lathe("knock_plate", [(0, 0), (0.05, 0), (0.052, 0.006), (0.036, 0.016), (0.016, 0.022), (0.014, 0.04), (0, 0.042)],
      brass, (CX, DF, 1.665), axis="Y")
ring = [(CX + 0.078 * math.cos(2 * math.pi * i / 48), DF - 0.036, 1.588 + 0.09 * math.sin(2 * math.pi * i / 48))
        for i in range(48)]
tube("knock_ring", ring, 0.0105, brass, 6, cyclic=True)
lathe("knock_boss", [(0, 0), (0.019, 0.004), (0.024, 0.016), (0.015, 0.028), (0, 0.031)], brass,
      (CX, DF - 0.045, 1.5), axis="Y")
lathe("strike", [(0, 0), (0.02, 0), (0.017, 0.012), (0, 0.016)], brass, (CX, DF, 1.5), axis="Y")
box("letter", CX - 0.17, CX + 0.17, DF - 0.016, DF + 0.01, 0.995, 1.083, brass, 0.008, 3)
box("letter_slot", CX - 0.13, CX + 0.13, DF - 0.018, DF - 0.012, 1.026, 1.052, slot, 0.003)
box("letter_flap", CX - 0.126, CX + 0.126, DF - 0.021, DF - 0.017, 1.029, 1.050, brass, 0.003)
box("kick", L + 0.03, Rr - 0.03, DF - 0.006, DF + 0.01, ZS + 0.012, ZS + 0.105, brass, 0.003)
lathe("keyhole", [(0, 0), (0.021, 0), (0.019, 0.007), (0, 0.009)], brass, (Rr - stile / 2, DF, 1.34), axis="Y")

door_objs = [o for o in bpy.context.collection.objects
             if o not in _before and not o.name.startswith(("jamb", "head"))]
if MODE == "open":
    import interior
    for o in door_objs:
        o.hide_render = True
    interior.build(brass)

# ---------------------------------------------------------------- brass name plate
PX0, PX1, PZ0, PZ1 = 0.485, 1.165, 1.33, 1.82
PY = -0.036
box("plate", PX0, PX1, PY, 0.01, PZ0, PZ1, plate, 0.011, 3)
i0 = 0.036
for bx in ((PX0 + i0, PX1 - i0, PZ0 + i0, PZ0 + i0 + 0.004), (PX0 + i0, PX1 - i0, PZ1 - i0 - 0.004, PZ1 - i0),
           (PX0 + i0, PX0 + i0 + 0.004, PZ0 + i0, PZ1 - i0), (PX1 - i0 - 0.004, PX1 - i0, PZ0 + i0, PZ1 - i0)):
    box("groove", bx[0], bx[1], PY - 0.0012, PY + 0.004, bx[2], bx[3], brass_dk)
for sx in (PX0 + 0.019, PX1 - 0.019):
    for sz in (PZ0 + 0.019, PZ1 - 0.019):
        lathe("screw", [(0, 0), (0.0115, 0), (0.0095, 0.005), (0, 0.007)], brass, (sx, PY, sz), 24, "Y")
        box("screwslot", sx - 0.007, sx + 0.007, PY - 0.008, PY - 0.005, sz - 0.0012, sz + 0.0012, brass_dk)

# ---------------------------------------------------------------- wall lantern
lx, lz = (PX0 + PX1) / 2, 2.36
glow = material("lamp_glow", "#FFE2B5", rough=0.5, emit="#FFB45C", emit_strength=14)
lathe("lamp_back", [(0, 0), (0.05, 0), (0.045, 0.015), (0, 0.02)], black, (lx, -0.002, lz + 0.22), axis="Y")
tube("arm", [(lx, -0.01, lz + 0.22), (lx, -0.07, lz + 0.285), (lx, -0.13, lz + 0.275), (lx, -0.15, lz + 0.22)],
     0.009, black, 4)
ly = -0.15
top, bot, tw, bw_ = lz + 0.16, lz - 0.09, 0.083, 0.055
for sx in (-1, 1):
    for sy in (-1, 1):
        tube("frame", [(lx + sx * bw_, ly + sy * bw_, bot), (lx + sx * tw, ly + sy * tw, top)], 0.0065, black, 3)
for zz, hw in ((top, tw), (bot, bw_)):
    tube("hoop", [(lx - hw, ly - hw, zz), (lx + hw, ly - hw, zz), (lx + hw, ly + hw, zz), (lx - hw, ly + hw, zz)],
         0.0075, black, 3, cyclic=True)
lathe("lamp_cap", [(0.125, 0), (0.12, 0.012), (0.055, 0.055), (0.022, 0.065), (0.016, 0.09), (0.026, 0.1), (0.0, 0.115)],
      black, (lx, ly, top), 4).rotation_euler = (0, 0, math.pi / 4)
lathe("lamp_base", [(0, -0.055), (0.012, -0.05), (0.022, -0.03), (0.01, -0.018), (0.06, -0.006), (0.06, 0)],
      black, (lx, ly, bot), 20)
lathe("bulb", [(0, 0), (0.014, 0.008), (0.024, 0.04), (0.018, 0.075), (0, 0.095)], glow, (lx, ly, bot + 0.04))
point_light("lamp_light", (lx, ly - 0.04, lz + 0.04), 5.5, radius=0.09)

# ---------------------------------------------------------------- steps and pavement
box("step_top", CX - 0.74, CX + 0.74, -0.30, 0.24, 0.075, ZS, stone, 0.014, 3)
box("step_low", CX - 0.86, CX + 0.86, -0.55, 0.05, -0.01, 0.078, stone, 0.014, 3)
box("ground", -5, 5, -9, 0.3, -0.3, -0.045, slot)
y = -0.02
r_i = 0
while y > -5:
    x = -3.4 - (0.45 if r_i % 2 else 0)
    while x < 3.4:
        box("flag", x + 0.006, x + 0.894, y - 0.574, y - 0.006, -0.08, -0.012 + random.uniform(-.004, .002),
            paving, 0.007)
        x += 0.9
    y -= 0.58
    r_i += 1

# ---------------------------------------------------------------- bay trees
leaf_mats = [material(f"leaf{i}", c, rough=0.42, coat=0.15) for i, c in
             enumerate(("#2F4A22", "#3D5C2A", "#253C1D", "#4B6A30"))]
leaf_meshes = []
for lm in leaf_mats:
    me = bpy.data.meshes.new("leaf")
    v = [(0, 0, 0), (0.014, 0.012, 0.003), (0.033, 0.009, 0.004), (0.047, 0, 0.001), (0.033, -0.009, 0.004),
         (0.014, -0.012, 0.003), (0.022, 0, -0.001)]
    me.from_pydata(v, [], [(0, 1, 6), (1, 2, 6), (2, 3, 6), (3, 4, 6), (4, 5, 6), (5, 0, 6)])
    me.materials.append(lm)
    leaf_meshes.append(me)


def bay_tree(x, y, rad, ball_z):
    ph, pw = 0.40, 0.165
    prism("pot", [(x - pw + .028, 0), (x + pw - .028, 0), (x + pw, ph), (x - pw, ph)], y - pw, y + pw, lead, 0.01)
    box("pot_rim", x - pw - .016, x + pw + .016, y - pw - .016, y + pw + .016, ph - .02, ph + .025, lead, .01)
    box("soil", x - pw + .02, x + pw - .02, y - pw + .02, y + pw - .02, ph, ph + .032, soil)
    tube("trunk", [(x, y, ph), (x + .008, y, (ph + ball_z) / 2), (x - .004, y, ball_z)], 0.019, trunk, 6)
    for i in range(3600):
        d = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()
        rr = rad * (0.62 + 0.40 * random.random() ** 0.45)
        ob = bpy.data.objects.new("lf", random.choice(leaf_meshes))
        ob.location = Vector((x, y, ball_z)) + d * rr
        q = d.to_track_quat("X", "Z").to_euler()
        ob.rotation_euler = Euler((q.x + random.uniform(-.9, .9), q.y + random.uniform(-.9, .9),
                                   q.z + random.uniform(-.9, .9)))
        s = random.uniform(.75, 1.3)
        ob.scale = (s, s, s)
        link(ob)


bay_tree(-1.14, -0.34, 0.215, 1.02)
bay_tree(0.50, -0.34, 0.185, 0.93)

# ---------------------------------------------------------------- sky + lights
world = bpy.data.worlds.new("sky")
bpy.context.scene.world = world
world.use_nodes = True
nt = world.node_tree
bg = nt.nodes["Background"]
tc = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(tc.outputs["Generated"], sep.inputs[0])
mr = nt.nodes.new("ShaderNodeMapRange")
mr.inputs["From Min"].default_value = -0.35
mr.inputs["From Max"].default_value = 0.85
nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
ramp = nt.nodes.new("ShaderNodeValToRGB")
cr = ramp.color_ramp
cr.elements[0].position = 0.0
cr.elements[0].color = lin("#4A433B")
cr.elements[1].position = 1.0
cr.elements[1].color = lin("#6C93C9")
for pos, col in ((0.25, "#7B746A"), (0.33, "#F2ECE0"), (0.52, "#CBD9EC")):
    e = cr.elements.new(pos)
    e.color = lin(col)
nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 0.72

sun = bpy.data.lights.new("sun", "SUN")
sun.energy = 3.1
sun.angle = math.radians(2.2)
sun.color = lin("#FFE7C4")[:3]
so = link(bpy.data.objects.new("sun", sun))
direction = Vector((0.48, 0.56, -0.68)).normalized()
so.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
area_light("soft", (2.6, -4.2, 2.4), (0.5, 0, 1.5), 1.6, 34, "#FFF4E2", 2.6)

# ---------------------------------------------------------------- camera (shift lens keeps verticals true)
FH, FCX, FCZ, D, CAMX, CAMZ = 3.50, -0.07, 1.54, 7.0, 0.85, 1.58
cam = bpy.data.cameras.new("cam")
cam.sensor_fit = "VERTICAL"
cam.sensor_height = 36
cam.lens = 36 * D / FH
cam.shift_x = (FCX - CAMX) / FH
cam.shift_y = (FCZ - CAMZ) / FH
cam.dof.use_dof = False
co = link(bpy.data.objects.new("cam", cam))
co.location = (CAMX, -D, CAMZ)
co.rotation_euler = (math.radians(90), 0, 0)
sc = bpy.context.scene
sc.camera = co
render_settings(W, H, SAMPLES, OUT, exposure=0.05)

bpy.context.view_layer.update()
a = world_to_camera_view(sc, co, Vector((PX0, PY, PZ1)))
b = world_to_camera_view(sc, co, Vector((PX1, PY, PZ0)))
rect = {"x": a.x, "y": 1 - a.y, "w": b.x - a.x, "h": a.y - b.y}
c = world_to_camera_view(sc, co, Vector((L, DF, ZD - 0.028)))
d = world_to_camera_view(sc, co, Vector((Rr, DF, ZS)))
door_rect = {"x": c.x, "y": 1 - c.y, "w": d.x - c.x, "h": c.y - d.y}
axis = world_to_camera_view(sc, co, Vector((CAMX, 0, CAMZ)))
meta = {"plate": rect, "door": door_rect, "axis": {"x": axis.x, "y": 1 - axis.y},
        "frame_w_m": FH * W / H, "door_dist_m": D + DF, "door_w_m": Rr - L}
json.dump(meta, open(OUT + ".json", "w"))
if MODE == "open":
    pad = 0.004
    sc.render.use_border = True
    sc.render.use_crop_to_border = True
    sc.render.border_min_x = c.x - pad
    sc.render.border_max_x = d.x + pad
    sc.render.border_min_y = d.y - pad
    sc.render.border_max_y = c.y + pad
print("PLATE", rect)
if MODE.startswith("patch:"):
    x0, y0, x1, y1 = map(float, MODE[6:].split(","))
    sc.render.use_border = True
    sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_max_x = x0, x1
    sc.render.border_min_y, sc.render.border_max_y = 1 - y1, 1 - y0
bpy.ops.render.render(write_still=True)
