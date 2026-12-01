"""The hallway seen when the front door swings open."""
import math
import random

from common import *


def checker_floor():
    m = bpy.data.materials.new("tiles")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    rot = nt.nodes.new("ShaderNodeVectorRotate")
    rot.inputs["Angle"].default_value = math.radians(45)
    nt.links.new(geo.outputs["Position"], rot.inputs["Vector"])
    off = nt.nodes.new("ShaderNodeVectorMath")
    off.operation = "ADD"
    off.inputs[1].default_value = (0.013, 0.021, 0.07)
    nt.links.new(rot.outputs["Vector"], off.inputs[0])
    ch = nt.nodes.new("ShaderNodeTexChecker")
    ch.inputs["Scale"].default_value = 4.4
    ch.inputs["Color1"].default_value = lin("#E6DFD0")
    ch.inputs["Color2"].default_value = lin("#14161A")
    nt.links.new(off.outputs[0], ch.inputs["Vector"])
    nt.links.new(ch.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.16
    return m


def build(brass):
    random.seed(29)
    wall = material("int_wall", "#C9B993", rough=0.85, bump=0.05)
    panel = material("int_panel", "#17304F", rough=0.38, coat=0.3)
    trim = material("int_trim", "#EFE9DC", rough=0.4)
    mahog = material("mahogany", "#45200F", rough=0.28, coat=0.4, var=0.35, var_scale=9, stretch=(1, 1, 0.15))
    green = material("lamp_green", "#0E4A32", rough=0.15, coat=1.0, emit="#1E7A4E", emit_strength=0.7)
    gold = material("gilt", "#C79F55", rough=0.35, metal=1.0)
    canvas = material("canvas", "#22343A", rough=0.7, var=0.6, var_scale=7)
    paper = material("paper", "#EDE3CB", rough=0.8)
    hot = material("int_bulb", "#FFE4B8", emit="#FFB661", emit_strength=22)
    ceil = material("ceiling", "#EDE6D6", rough=0.9)

    box("floor", -2.6, 0.16, 0.262, 4.6, 0.05, 0.16, checker_floor())
    box("ceil", -2.6, 0.16, 0.262, 4.6, 2.92, 3.0, ceil)
    box("wall_l", -2.7, -2.6, 0.262, 4.6, 0, 3.0, wall)
    box("wall_r", 0.12, 0.25, 0.345, 4.6, 0, 3.0, wall)
    box("wall_b", -2.7, 0.25, 4.5, 4.6, 0, 3.0, wall)
    # right-hand wall joinery
    box("dado", 0.095, 0.125, 0.35, 4.5, 0.16, 1.08, panel)
    box("rail", 0.07, 0.125, 0.35, 4.5, 1.08, 1.125, trim, 0.008)
    box("skirt", 0.075, 0.125, 0.35, 4.5, 0.16, 0.30, trim, 0.006)
    y = 0.55
    while y < 4.2:
        for a, b_, c, d in ((y, y + 0.46, 0.42, 0.44), (y, y + 0.46, 0.96, 0.98), (y, y + 0.02, 0.44, 0.96),
                            (y + 0.44, y + 0.46, 0.44, 0.96)):
            box("pm", 0.082, 0.1, a, b_, c, d, panel, 0.006)
        y += 0.62
    for y0, y1, z0, z1 in ((1.15, 1.75, 1.38, 2.02), (2.25, 2.75, 1.45, 1.95)):
        box("frame", 0.07, 0.12, y0, y1, z0, z1, gold, 0.012, 3)
        box("art", 0.062, 0.075, y0 + 0.055, y1 - 0.055, z0 + 0.055, z1 - 0.055, canvas)

    # bookcase wall of bound law reports
    bx0, bx1 = -2.3, 0.02
    box("case_back", bx0, bx1, 4.42, 4.5, 0.16, 2.62, mahog)
    shelf_z = [0.16, 0.56, 0.93, 1.30, 1.67, 2.04, 2.41]
    for z in shelf_z + [2.78]:
        box("shelf", bx0, bx1, 4.12, 4.44, z, z + 0.035, mahog, 0.004)
    for x in (bx0, -1.52, -0.74, bx1 - 0.045):
        box("upright", x, x + 0.045, 4.1, 4.44, 0.16, 2.8, mahog, 0.005)
    box("cornice", bx0 - 0.03, bx1 + 0.02, 4.06, 4.44, 2.79, 2.86, mahog, 0.012)
    cols = ["#5A1418", "#15294A", "#1F3B2A", "#7A4A22", "#3A1B1F", "#A27B45", "#0F1C33"]
    mats = [material("bk%d" % i, c, rough=0.45, coat=0.15) for i, c in enumerate(cols)]
    for z in shelf_z[:-0 or None]:
        x = bx0 + 0.05
        run_mat, run_h, run_n = random.choice(mats), random.uniform(.25, .31), random.randint(3, 8)
        while x < bx1 - 0.09:
            if run_n <= 0:
                run_mat, run_h, run_n = random.choice(mats), random.uniform(.23, .31), random.randint(2, 8)
                if random.random() < 0.18:
                    x += random.uniform(0.04, 0.1)
            w = random.uniform(0.030, 0.050)
            if any(abs(x + w / 2 - u) < 0.055 for u in (-1.50, -0.72)):
                x += 0.07
                continue
            front = 4.16 + random.uniform(0, 0.012)
            box("book", x, x + w - 0.004, front, 4.4, z + 0.035, z + 0.035 + run_h, run_mat, 0.005)
            for f in (0.74, 0.20):
                zz = z + 0.035 + run_h * f
                box("band", x + 0.003, x + w - 0.007, front - 0.003, front, zz, zz + 0.012, gold)
            box("label", x + 0.005, x + w - 0.009, front - 0.002, front, z + 0.035 + run_h * .54,
                z + 0.035 + run_h * .66, mats[0 if run_mat != mats[0] else 1])
            x += w
            run_n -= 1

    # partner's desk with banker's lamp, books and scales
    box("desk_top", -1.62, -0.38, 2.72, 3.42, 0.89, 0.945, mahog, 0.012, 3)
    box("desk_front", -1.54, -0.46, 2.80, 2.86, 0.30, 0.89, mahog, 0.006)
    for x in (-1.58, -0.50):
        box("desk_side", x, x + 0.08, 2.78, 3.36, 0.16, 0.89, mahog, 0.008)
    for x0, x1 in ((-1.47, -1.05), (-0.97, -0.55)):
        box("desk_panel", x0, x1, 2.785, 2.81, 0.40, 0.80, mahog, 0.012, 3)
    lx, ly = -0.60, 2.95
    lathe("blbase", [(0, 0), (0.085, 0), (0.08, 0.018), (0.02, 0.032), (0.012, 0.05), (0.012, 0.25), (0, 0.25)],
          brass, (lx, ly, 0.945))
    sh = tube("shade", [(lx - 0.14, ly, 1.23), (lx + 0.14, ly, 1.23)], 0.058, green, 10)
    point_light("desk_light", (lx, ly - 0.02, 1.14), 9, "#FFC884", 0.06)
    z = 0.945
    for i, h in enumerate((0.05, 0.042, 0.036)):
        box("dbook", -1.50 + i * .015, -1.20 - i * .012, 2.86 + i * .008, 3.08, z, z + h, mats[(i * 2) % 7], 0.006)
        box("pages", -1.49 + i * .015, -1.21 - i * .012, 2.855 + i * .008, 2.862 + i * .008, z + .008, z + h - .008, paper)
        z += h
    sx, sy = -0.99, 2.93
    lathe("scbase", [(0, 0), (0.09, 0), (0.07, 0.025), (0.015, 0.045), (0.01, 0.36), (0.018, 0.375), (0.008, 0.40), (0, 0.41)],
          brass, (sx, sy, 0.945))
    tube("beam", [(sx - 0.19, sy, 1.30), (sx + 0.19, sy, 1.30)], 0.006, brass, 4)
    for dx in (-0.19, 0.19):
        for k in (-0.065, 0.065):
            tube("chain", [(sx + dx, sy, 1.30), (sx + dx + k, sy, 1.12)], 0.0022, brass, 2)
        lathe("pan", [(0, 0), (0.05, 0.004), (0.075, 0.022), (0.071, 0.024), (0.045, 0.01), (0, 0.007)],
              brass, (sx + dx, sy, 1.10))

    # hanging lantern
    px, py = -0.66, 1.65
    tube("chain", [(px, py, 2.92), (px, py, 2.40)], 0.006, brass, 3)
    top, bot = 2.38, 2.10
    for a in range(4):
        c, s = math.cos(a * math.pi / 2 + math.pi / 4), math.sin(a * math.pi / 2 + math.pi / 4)
        tube("lf", [(px + .11 * c, py + .11 * s, top), (px + .075 * c, py + .075 * s, bot)], 0.007, brass, 3)
    for zz, r in ((top, .11), (bot, .075)):
        pts = [(px + r * math.cos(a * math.pi / 2 + math.pi / 4), py + r * math.sin(a * math.pi / 2 + math.pi / 4), zz) for a in range(4)]
        tube("lh", pts, 0.009, brass, 3, cyclic=True)
    lathe("lc", [(0.12, 0), (0.05, 0.05), (0.012, 0.07), (0, 0.08)], brass, (px, py, top), 4).rotation_euler = (0, 0, math.pi / 4)
    lathe("lb", [(0, 0), (0.016, 0.01), (0.027, 0.05), (0.018, 0.095), (0, 0.115)], hot, (px, py, bot + 0.07))
    point_light("pendant", (px, py - 0.02, 2.2), 34, "#FFC27A", 0.1)
    area_light("hall_fill", (-1.7, 1.0, 2.75), (-0.8, 3.0, 0.8), 0.9, 22, "#FFD6A6")
    area_light("back_fill", (-0.9, 3.2, 2.85), (-1.0, 4.4, 1.2), 0.8, 14, "#FFD9AE")
