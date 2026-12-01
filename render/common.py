"""Small helpers shared by the two original Blender scenes."""
import math
import bpy
import bmesh
from mathutils import Vector


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def lin(hexcol):
    """sRGB hex -> linear RGBA tuple."""
    h = hexcol.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, 1.0)


def material(name, color, rough=0.5, metal=0.0, coat=0.0, bump=0.0, bump_scale=60.0,
             var=0.0, var_scale=4.0, stretch=(1, 1, 1), emit=None, emit_strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    base = lin(color)
    bsdf.inputs["Base Color"].default_value = base
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = 0.08
    if emit:
        bsdf.inputs["Emission Color"].default_value = lin(emit)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    if bump or var:
        tc = nt.nodes.new("ShaderNodeNewGeometry")
        mp = nt.nodes.new("ShaderNodeVectorMath")
        mp.operation = "MULTIPLY"
        mp.inputs[1].default_value = stretch
        nt.links.new(tc.outputs["Position"], mp.inputs[0])
    if var:
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = var_scale
        noise.inputs["Detail"].default_value = 6
        noise.inputs["Roughness"].default_value = 0.65
        nt.links.new(mp.outputs[0], noise.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.3
        ramp.color_ramp.elements[1].position = 0.72
        ramp.color_ramp.elements[0].color = tuple(max(0, c * (1 - var)) for c in base[:3]) + (1,)
        ramp.color_ramp.elements[1].color = tuple(min(1, c * (1 + var)) for c in base[:3]) + (1,)
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    if bump:
        n2 = nt.nodes.new("ShaderNodeTexNoise")
        n2.inputs["Scale"].default_value = bump_scale
        n2.inputs["Detail"].default_value = 8
        nt.links.new(mp.outputs[0], n2.inputs["Vector"])
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.01
        nt.links.new(n2.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def link(obj):
    bpy.context.collection.objects.link(obj)
    return obj


def mesh_obj(name, verts, faces, mat, bevel=0.0, seg=2, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    if mat:
        me.materials.append(mat)
    ob = link(bpy.data.objects.new(name, me))
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    if bevel:
        add_bevel(ob, bevel, seg)
    return ob


def add_bevel(ob, width, seg=2):
    md = ob.modifiers.new("bevel", "BEVEL")
    md.width = width
    md.segments = seg
    md.limit_method = "ANGLE"
    md.angle_limit = math.radians(35)
    for p in ob.data.polygons:
        p.use_smooth = True
    ob.data.set_sharp_from_angle(angle=math.radians(40)) if hasattr(ob.data, "set_sharp_from_angle") else None
    return md


def box(name, x0, x1, y0, y1, z0, z1, mat, bevel=0.0, seg=2):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh_obj(name, v, f, mat, bevel, seg)


def prism(name, pts_xz, y0, y1, mat, bevel=0.0, seg=2):
    """Extrude a polygon drawn in the X/Z plane along Y."""
    n = len(pts_xz)
    v = [(x, y0, z) for x, z in pts_xz] + [(x, y1, z) for x, z in pts_xz]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    for i in range(n):
        j = (i + 1) % n
        f.append((i, i + n, j + n, j))
    return mesh_obj(name, v, f, mat, bevel, seg)


def annulus(name, cx, cz, r0, r1, a0, a1, y0, y1, mat, steps=48, bevel=0.0):
    outer = [(cx + r1 * math.cos(a0 + (a1 - a0) * i / steps),
              cz + r1 * math.sin(a0 + (a1 - a0) * i / steps)) for i in range(steps + 1)]
    inner = [(cx + r0 * math.cos(a1 - (a1 - a0) * i / steps),
              cz + r0 * math.sin(a1 - (a1 - a0) * i / steps)) for i in range(steps + 1)]
    return prism(name, outer + inner, y0, y1, mat, bevel)


def lathe(name, profile, mat, loc=(0, 0, 0), steps=48, axis="Z", smooth=True):
    """Revolve a list of (radius, height) points."""
    verts, faces = [], []
    n = len(profile)
    for s in range(steps):
        a = 2 * math.pi * s / steps
        for r, h in profile:
            if axis == "Z":
                verts.append((r * math.cos(a), r * math.sin(a), h))
            else:  # revolve around -Y (faces the camera)
                verts.append((r * math.cos(a), -h, r * math.sin(a)))
    for s in range(steps):
        t = (s + 1) % steps
        for i in range(n - 1):
            faces.append((s * n + i, t * n + i, t * n + i + 1, s * n + i + 1))
    ob = mesh_obj(name, verts, faces, mat, smooth=smooth)
    ob.location = loc
    if smooth and hasattr(ob.data, "set_sharp_from_angle"):
        ob.data.set_sharp_from_angle(angle=math.radians(40))
    return ob


def tube(name, pts, radius, mat, res=8, cyclic=False):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = res
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, co in zip(sp.points, pts):
        p.co = (*co, 1)
    sp.use_cyclic_u = cyclic
    cu.materials.append(mat)
    return link(bpy.data.objects.new(name, cu))


def look_at(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def area_light(name, loc, target, size, power, color="#FFFFFF", size_y=None):
    l = bpy.data.lights.new(name, "AREA")
    l.energy = power
    l.color = lin(color)[:3]
    l.size = size
    if size_y:
        l.shape = "RECTANGLE"
        l.size_y = size_y
    ob = link(bpy.data.objects.new(name, l))
    ob.location = loc
    look_at(ob, target)
    return ob


def point_light(name, loc, power, color="#FFC47A", radius=0.05):
    l = bpy.data.lights.new(name, "POINT")
    l.energy = power
    l.color = lin(color)[:3]
    l.shadow_soft_size = radius
    ob = link(bpy.data.objects.new(name, l))
    ob.location = loc
    return ob


def render_settings(w, h, samples, path, exposure=0.0):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.012
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 8
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = path
    sc.view_settings.view_transform = "AgX"
    for look in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try:
            sc.view_settings.look = look
            break
        except TypeError:
            pass
    sc.view_settings.exposure = exposure
