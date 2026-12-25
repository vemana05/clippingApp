"""Runs inside Blender: builds the night street, the SUV, the two of them and the thing, then renders every shot.

    blender -b --factory-startup -P blender_scene.py -- plan.json out_dir [still_frames | range a b]

plan.json: {fps, total, shots: [{name, start, end}], jump, black}. Frames are 1-based.

Look: a wet asphalt street under sodium streetlights in thin fog, dark wooden houses (no porch light on,
nobody out, no trees), power lines, an unbranded gas station. Textures are CC0 from Poly Haven
(art/blender). The thing is a huge ragged black membrane that ripples as it moves.
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy

args = sys.argv[sys.argv.index("--") + 1:]
PLAN = json.loads(Path(args[0]).read_text())
OUT = Path(args[1])
STILL = [int(x) for x in args[2].split(",")] if len(args) > 2 and args[2] != "range" else None
RANGE = (int(args[3]), int(args[4])) if len(args) > 4 and args[2] == "range" else None
FPS, TOTAL = PLAN["fps"], PLAN["total"]
SHOTS = PLAN["shots"]
ART = Path(__file__).with_name("art") / "blender"
random.seed(7)
R = math.radians

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        sc.render.engine = eng
        break
    except TypeError:
        pass
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100
sc.render.fps, sc.frame_start, sc.frame_end = FPS, 1, TOTAL
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.6
ee = sc.eevee


def opt(obj, **kw):
    for k, v in kw.items():
        try:
            setattr(obj, k, v)
        except Exception:
            pass


opt(ee, shadow_pool_size="1024", taa_render_samples=PLAN.get("samples", 24), use_raytracing=True, ray_tracing_method="SCREEN",
    use_shadows=True, shadow_ray_count=1, shadow_step_count=6, volumetric_tile_size="8", volumetric_samples=48,
    volumetric_end=70.0, use_volumetric_shadows=True, fast_gi_method="GLOBAL_ILLUMINATION", use_fast_gi=True)
try:
    ee.ray_tracing_options.resolution_scale = "2"
    ee.ray_tracing_options.screen_trace_quality = 0.5
except Exception:
    pass
sc.view_settings.view_transform = "AgX"
opt(sc.view_settings, look="AgX - Punchy")
sc.view_settings.exposure = PLAN.get("exposure", 0.9)
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 94


# ---------- helpers ------------------------------------------------------------------------------
def curves_of(idblock):
    ad = idblock.animation_data
    act = ad and ad.action
    if not act:
        return []
    curves = getattr(act, "fcurves", None)
    if curves is None or not len(curves):
        from bpy_extras import anim_utils
        curves = anim_utils.action_get_channelbag_for_slot(act, ad.action_slot).fcurves
    return list(curves)


def set_interp(idblock, kind):
    for fc in curves_of(idblock):
        for k in fc.keyframe_points:
            k.interpolation = kind


def bsdf(m):
    try:
        m.use_nodes = True
    except Exception:
        pass
    return m.node_tree.nodes.get("Principled BSDF")


def mat(name, color, rough=0.6, emit=None, strength=0.0, metal=0.0, alpha=1.0, coat=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    b = bsdf(m)
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.05
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        opt(m, surface_render_method="BLENDED", blend_method="BLEND")
    return m


def tex_mat(name, tex, scale, tint=(1, 1, 1), rough_mul=1.0, bump=0.25, wet=0.0):
    """CC0 texture set, box-projected in world space (so it never stretches with an object's scale)."""
    m = bpy.data.materials.new(name)
    b = bsdf(m)
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    geo = N.new("ShaderNodeNewGeometry")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / scale,) * 3
    L.new(geo.outputs["Position"], mp.inputs["Vector"])

    def img(kind, color=True):
        p = ART / f"{tex}_{kind}.jpg"
        if not p.exists():
            return None
        n = N.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(p), check_existing=True)
        if not color:
            n.image.colorspace_settings.name = "Non-Color"
        n.projection, n.projection_blend = "BOX", 0.25
        L.new(mp.outputs["Vector"], n.inputs["Vector"])
        return n

    d, r = img("diff"), img("rough", False)
    col = N.new("ShaderNodeMix")
    col.data_type, col.blend_type = "RGBA", "MULTIPLY"
    col.inputs["Factor"].default_value = 1.0
    col.inputs[7].default_value = (*tint, 1)
    if d:
        L.new(d.outputs["Color"], col.inputs[6])
    rough = N.new("ShaderNodeMath")
    rough.operation = "MULTIPLY"
    rough.inputs[1].default_value = rough_mul
    if r:
        L.new(r.outputs["Color"], rough.inputs[0])
    else:
        rough.inputs[0].default_value = 0.7
    color_out, rough_out = col.outputs[2], rough.outputs[0]
    if wet:
        # puddles: big soft noise patches where the ground is darker and mirror-smooth
        nz = N.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 0.09
        nz.inputs["Detail"].default_value = 6
        L.new(geo.outputs["Position"], nz.inputs["Vector"])
        cr = N.new("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].position, cr.color_ramp.elements[1].position = 0.5 - 0.1 * wet, 0.56
        L.new(nz.outputs["Fac"], cr.inputs[0])
        rmix = N.new("ShaderNodeMix")
        rmix.data_type = "FLOAT"
        L.new(cr.outputs["Color"], rmix.inputs["Factor"])
        L.new(rough_out, rmix.inputs[2])
        rmix.inputs[3].default_value = 0.04
        cmix = N.new("ShaderNodeMix")
        cmix.data_type, cmix.blend_type = "RGBA", "MULTIPLY"
        L.new(cr.outputs["Color"], cmix.inputs["Factor"])
        L.new(color_out, cmix.inputs[6])
        cmix.inputs[7].default_value = (0.35, 0.35, 0.37, 1)
        color_out, rough_out = cmix.outputs[2], rmix.outputs[0]
    L.new(color_out, b.inputs["Base Color"])
    L.new(rough_out, b.inputs["Roughness"])
    if d and bump:
        bp = N.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        L.new(d.outputs["Color"], bp.inputs["Height"])
        L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def link(o, coll=None):
    (coll or sc.collection).objects.link(o)
    return o


def box(name, loc, size, m, parent=None, rot=(0, 0, 0), bevel=0.0, coll=None):
    me = bpy.data.meshes.new(name)
    sx, sy, sz = (s / 2 for s in size)
    v = [(x * sx, y * sy, z * sz) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(v, [], f)
    me.materials.append(m)
    o = link(bpy.data.objects.new(name, me), coll)
    o.location, o.rotation_euler = loc, rot
    if bevel:
        bv = o.modifiers.new("Bevel", "BEVEL")
        bv.width, bv.segments, bv.limit_method = bevel, 3, "NONE"
        for p in me.polygons:
            p.use_smooth = True
        opt(o.modifiers.new("WN", "WEIGHTED_NORMAL"), keep_sharp=True)
    if parent:
        o.parent = parent
    return o


def mesh(name, verts, faces, mats, loc=(0, 0, 0), parent=None, coll=None, idx=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for m in mats:
        me.materials.append(m)
    if idx:
        for p, i in zip(me.polygons, idx):
            p.material_index = i
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    o = link(bpy.data.objects.new(name, me), coll)
    o.location = loc
    if parent:
        o.parent = parent
    return o


def cyl(name, loc, r, depth, m, parent=None, rot=(0, 0, 0), n=20, r2=None, coll=None):
    r2 = r if r2 is None else r2
    v = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), -depth / 2) for i in range(n)]
    v += [(r2 * math.cos(2 * math.pi * i / n), r2 * math.sin(2 * math.pi * i / n), depth / 2) for i in range(n)]
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    o = mesh(name, v, f, [m], loc, parent, coll, smooth=True)
    o.rotation_euler = rot
    return o


def sphere(name, loc, r, m, parent=None, scale=(1, 1, 1), seg=24, coll=None):
    v, f = [], []
    rings = seg // 2
    for i in range(rings + 1):
        th = math.pi * i / rings
        for j in range(seg):
            ph = 2 * math.pi * j / seg
            v.append((r * math.sin(th) * math.cos(ph), r * math.sin(th) * math.sin(ph), r * math.cos(th)))
    for i in range(rings):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            f.append((a, b, b + seg, a + seg))
    o = mesh(name, v, f, [m], loc, parent, coll, smooth=True)
    o.scale = scale
    return o


def light(kind, name, energy, color, loc, parent=None, rot=None, coll=None, **kw):
    d = bpy.data.lights.new(name, kind)
    d.energy, d.color = energy, color
    opt(d, **kw)
    o = link(bpy.data.objects.new(name, d), coll)
    if parent:
        o.parent = parent
    o.location = loc
    if rot:
        o.rotation_euler = rot
    return o


# ---------- the car's path: steady, then faster after she presses the gas ----------
V1, V2 = 10.0, 15.5
gas = next((s["start"] for s in SHOTS if s["name"] == "gauge_rise"), TOTAL)
gas_at = gas + int(0.45 * (next(s for s in SHOTS if s["start"] == gas)["end"] - gas)) if gas < TOTAL else TOTAL


def car_y(f):
    if f <= gas_at:
        return V1 * (f - 1) / FPS
    return V1 * (gas_at - 1) / FPS + V2 * (f - gas_at) / FPS


STREET_END = car_y(TOTAL) + 260
shot_of = lambda name: [s for s in SHOTS if s["name"] == name]
station_shot = (shot_of("ext_station") or [dict(start=TOTAL, end=TOTAL)])[0]
STATION_Y = car_y((station_shot["start"] + station_shot["end"]) // 2) + 4

# ---------- sky and air ------------------------------------------------------------------------
# The camera sees drifting moonlit clouds; everything is lit by a real night HDRI (dim), and a thin
# fog in the air catches the streetlights and headlights.
w = bpy.data.worlds.new("Night")
sc.world = w
try:
    w.use_nodes = True
except Exception:
    pass
nt = w.node_tree
N, L = nt.nodes, nt.links
out = next(n for n in N if n.type == "OUTPUT_WORLD")
tc = N.new("ShaderNodeTexCoord")
sep = N.new("ShaderNodeSeparateXYZ")
L.new(tc.outputs["Generated"], sep.inputs[0])
ramp = N.new("ShaderNodeValToRGB")
L.new(sep.outputs["Z"], ramp.inputs[0])
ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.45, (0.035, 0.03, 0.035, 1)
ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.75, (0.012, 0.016, 0.03, 1)
noise = N.new("ShaderNodeTexNoise")
noise.noise_dimensions = "4D"
noise.inputs["Scale"].default_value = 2.4
noise.inputs["Detail"].default_value = 10
noise.inputs["Roughness"].default_value = 0.62
L.new(tc.outputs["Generated"], noise.inputs["Vector"])
noise.inputs["W"].default_value = 0.0
noise.inputs["W"].keyframe_insert("default_value", frame=1)
noise.inputs["W"].default_value = TOTAL / FPS * 0.025
noise.inputs["W"].keyframe_insert("default_value", frame=TOTAL)
set_interp(nt, "LINEAR")
cr = N.new("ShaderNodeValToRGB")
L.new(noise.outputs["Fac"], cr.inputs[0])
cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = 0.44, (0, 0, 0, 1)
cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = 0.78, (0.07, 0.075, 0.095, 1)
add = N.new("ShaderNodeMix")
add.data_type, add.blend_type = "RGBA", "ADD"
add.inputs["Factor"].default_value = 1.0
L.new(ramp.outputs["Color"], add.inputs[6])
L.new(cr.outputs["Color"], add.inputs[7])
sky_bg = N.new("ShaderNodeBackground")
L.new(add.outputs[2], sky_bg.inputs["Color"])
light_bg = N.new("ShaderNodeBackground")
hdr = ART / "night.hdr"
if hdr.exists():
    env = N.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(hdr))
    L.new(env.outputs["Color"], light_bg.inputs["Color"])
light_bg.inputs["Strength"].default_value = 0.8
lp = N.new("ShaderNodeLightPath")
mix_bg = N.new("ShaderNodeMixShader")
L.new(lp.outputs["Is Camera Ray"], mix_bg.inputs["Fac"])
L.new(light_bg.outputs["Background"], mix_bg.inputs[1])
L.new(sky_bg.outputs["Background"], mix_bg.inputs[2])
L.new(mix_bg.outputs["Shader"], out.inputs["Surface"])
fog = N.new("ShaderNodeVolumeScatter")
fog.inputs["Density"].default_value = PLAN.get("fog", 0.0)
fog.inputs["Color"].default_value = (0.75, 0.78, 0.85, 1)
if fog.inputs["Density"].default_value > 0:  # note: a world volume also blocks the HDRI light in EEVEE
    L.new(fog.outputs["Volume"], out.inputs["Volume"])
light("SUN", "Moon", 0.35, (0.55, 0.65, 1.0), (0, 0, 50), rot=(R(55), 0, R(30)), angle=0.03)

# ---------- the street: wet asphalt, curbs, sidewalks, lawns ---------------------------------------
asphalt = tex_mat("Asphalt", "asphalt_02", 4.0, (0.55, 0.55, 0.58), 0.75, 0.3, wet=1.0)
walk = tex_mat("Walk", "concrete_floor_02", 2.5, (0.55, 0.55, 0.55), 1.0, 0.2, wet=0.4)
grass = tex_mat("Grass", "sparse_grass", 3.0, (0.35, 0.4, 0.3), 1.0, 0.3)
curb_m = tex_mat("Curb", "concrete_floor_02", 1.5, (0.6, 0.6, 0.6), 1.0, 0.1)
paint = mat("Paint", (0.55, 0.45, 0.14), 0.5)
white_line = mat("WhiteLine", (0.6, 0.6, 0.6), 0.5)
seam_m = mat("SeamM", (0.02, 0.02, 0.02), 0.9)
mid = (STREET_END - 60) / 2
LEN = STREET_END + 120
box("Road", (0, mid, -0.05), (11, LEN, 0.1), asphalt)
for s in (-1, 1):
    box(f"Curb{s}", (s * 5.65, mid, 0.06), (0.3, LEN, 0.22), curb_m)
    box(f"Walk{s}", (s * 7.0, mid, 0.08), (2.4, LEN, 0.16), walk)
    box(f"Lawn{s}", (s * 26.2, mid, 0.02), (36, LEN, 0.08), grass)
    box(f"Edge{s}", (s * 5.2, mid, 0.002), (0.12, LEN, 0.004), white_line)
for y in range(-60, int(STREET_END), 9):
    box("Dash", (0, y, 0.002), (0.14, 3, 0.004), paint)
for y in range(-40, int(STREET_END), 3):
    for s in (-1, 1):  # sidewalk seams
        box("Seam", (s * 7.0, y, 0.162), (2.4, 0.03, 0.004), seam_m)

# ---------- houses: a few variants, instanced down both sides ------------------------------------
lib = bpy.data.collections.new("HouseLib")  # not linked to the scene: only its instances render
trim_m = mat("HouseTrim", (0.5, 0.5, 0.48), 0.6)
glass_m = mat("WinGlass", (0.004, 0.005, 0.006), 0.04, metal=0.2)
shutter_m = mat("Shutter", (0.02, 0.025, 0.03), 0.6)
brass_m = mat("Brass", (0.5, 0.35, 0.12), 0.25, metal=1.0)
garline_m = mat("GarLineM", (0.2, 0.2, 0.2), 0.7)
post_m = mat("WoodPost", (0.08, 0.06, 0.04), 0.8)
door_cols = [(0.08, 0.02, 0.02), (0.02, 0.04, 0.03), (0.03, 0.03, 0.04)]
SIDINGS = [(0.32, 0.33, 0.34), (0.42, 0.38, 0.3), (0.26, 0.3, 0.33), (0.4, 0.4, 0.38), (0.33, 0.28, 0.25)]
roof_m = tex_mat("Roof", "grey_roof_01", 2.0, (0.45, 0.45, 0.47), 1.0, 0.4)
brick_m = tex_mat("Brick", "brick_wall_001", 2.0, (0.5, 0.45, 0.42), 1.0, 0.3)
drive_m = tex_mat("Drive", "concrete_floor_02", 3.0, (0.45, 0.45, 0.45), 0.9, 0.15, wet=0.3)
mailbox_m = mat("Mailbox", (0.02, 0.02, 0.02), 0.4, metal=0.6)


def window(c, x, y, z, wdt=1.3, hgt=1.4):
    """A window in a wall facing -x."""
    t = 0.12
    box("Glass", (x - 0.02, y, z), (0.05, wdt, hgt), glass_m, coll=c)
    for dy in (-wdt / 2, wdt / 2):
        box("Jamb", (x - 0.06, y + dy, z), (0.1, t, hgt + t), trim_m, coll=c)
    for dz in (-hgt / 2, hgt / 2):
        box("Head", (x - 0.06, y, z + dz), (0.1 if dz > 0 else 0.22, wdt + t, t), trim_m, coll=c)
    box("Mull", (x - 0.06, y, z), (0.08, 0.05, hgt), trim_m, coll=c)
    box("Mull", (x - 0.06, y, z), (0.08, wdt, 0.05), trim_m, coll=c)
    for dy in (-wdt / 2 - 0.35, wdt / 2 + 0.35):
        box("Shutter", (x - 0.05, y + dy, z), (0.06, 0.45, hgt), shutter_m, coll=c)


def house(i):
    c = bpy.data.collections.new(f"House{i}")
    lib.children.link(c)
    rnd = random.Random(i * 13 + 1)
    wdt, dep, hgt = rnd.uniform(8, 10), rnd.uniform(11, 14), rnd.choice((3.3, 3.3, 5.8))
    two = hgt > 4
    siding = tex_mat(f"Siding{i}", "white_planks_clean", 2.2, SIDINGS[i % len(SIDINGS)], 1.0, 0.35)
    box("Found", (0, 0, 0.25), (wdt + 0.1, dep + 0.1, 0.5), brick_m, coll=c)
    box("Body", (0, 0, 0.5 + hgt / 2), (wdt, dep, hgt), siding, coll=c)
    rh, o, top = rnd.uniform(2.2, 3.2), 0.5, 0.5 + hgt
    x0, x1, y0, y1 = -wdt / 2 - o, wdt / 2 + o, -dep / 2 - o, dep / 2 + o
    v = [(x0, y0, top - 0.1), (x1, y0, top - 0.1), (x1, y1, top - 0.1), (x0, y1, top - 0.1), (0, y0, top + rh), (0, y1, top + rh)]
    roof = mesh("Roof", v, [(0, 3, 5, 4), (1, 4, 5, 2), (0, 4, 1), (3, 2, 5), (0, 1, 2, 3)], [roof_m, siding], coll=c, idx=[0, 0, 1, 1, 1])
    roof.modifiers.new("Solid", "SOLIDIFY").thickness = 0.18
    box("Fascia", (x0 + 0.02, 0, top - 0.15), (0.06, dep + 2 * o, 0.25), trim_m, coll=c)
    box("Gutter", (x0 - 0.05, 0, top - 0.08), (0.14, dep + 2 * o, 0.14), trim_m, coll=c)
    box("Chimney", (wdt * 0.15, dep * rnd.choice((-0.3, 0.3)), top + rh * 0.7), (0.8, 0.9, rh * 1.6), brick_m, coll=c)
    fx = -wdt / 2
    dy = rnd.choice((-2.0, 1.5))  # door, with the porch light off
    box("Door", (fx - 0.03, dy, 0.5 + 1.05), (0.08, 1.0, 2.1), mat(f"Door{i}", door_cols[i % 3], 0.5, coat=0.4), coll=c)
    box("DoorFrame", (fx - 0.06, dy, 0.5 + 1.1), (0.06, 1.25, 2.3), trim_m, coll=c)
    box("Knob", (fx - 0.1, dy + 0.35, 1.5), (0.05, 0.06, 0.06), brass_m, coll=c)
    box("PorchLamp", (fx - 0.1, dy + 0.8, 2.4), (0.12, 0.16, 0.26), mailbox_m, coll=c)
    for k in range(2):
        box("Step", (fx - 0.35 - k * 0.3, dy, 0.12 + 0.25 * (1 - k)), (0.3 + k * 0.3, 1.6, 0.25 * (2 - k)), curb_m, coll=c)
    if rnd.random() < 0.6:
        box("PorchRoof", (fx - 1.0, dy, 2.95), (2.0, 2.6, 0.15), roof_m, coll=c)
        for py in (dy - 1.15, dy + 1.15):
            box("Post", (fx - 1.9, py, 1.7), (0.15, 0.15, 2.4), trim_m, coll=c)
    for wy in [y for y in (-dep * 0.32, 0.0, dep * 0.32) if abs(y - dy) > 1.6]:
        window(c, fx, wy, 1.95)
        if two:
            window(c, fx, wy, 4.6)
    if two:
        window(c, fx, dy, 4.6)
    if rnd.random() < 0.5:
        gy = dep / 2 + 2.0
        box("Garage", (0.5, gy, 0.5 + 1.5), (wdt - 1, 4.0, 3.0), siding, coll=c)
        box("GarRoof", (0.5, gy, 3.6), (wdt - 0.4, 4.6, 0.25), roof_m, coll=c)
        box("GarDoor", (fx + 0.47, gy, 1.55), (0.06, 3.0, 2.1), trim_m, coll=c)
        for k in range(4):
            box("GarLine", (fx + 0.43, gy, 0.7 + k * 0.52), (0.04, 3.0, 0.04), garline_m, coll=c)
        drive_y = gy
    else:
        drive_y = -dep / 2 - 2.2
    box("Drive", (fx - 4.0, drive_y, 0.07), (8.0, 3.4, 0.06), drive_m, coll=c)
    box("Path", (fx - 3.5, dy, 0.07), (7.0, 1.1, 0.06), drive_m, coll=c)
    cyl("MailPost", (fx - 8.6, dy - 1.4, 0.55), 0.05, 1.1, post_m, coll=c)
    box("Mailbox", (fx - 8.6, dy - 1.4, 1.2), (0.5, 0.25, 0.25), mailbox_m, coll=c, bevel=0.06)
    return c


VARIANTS = [house(i) for i in range(6)]
HOUSE_X = 19.5
for s in (-1, 1):
    for y in range(-50, int(STREET_END), 20):
        if s == 1 and abs(y - STATION_Y) < 36:
            continue  # the gas station's lot
        inst = link(bpy.data.objects.new("House", None))
        inst.instance_type, inst.instance_collection = "COLLECTION", random.choice(VARIANTS)
        inst.location = (s * (HOUSE_X + random.uniform(-0.8, 1.2)), y + random.uniform(-1.5, 1.5), 0)
        inst.rotation_euler = (0, 0, 0 if s > 0 else math.pi)

# ---------- streetlights (sodium, a cone of light in the fog) and power lines ---------------------
pole_m = mat("Pole", (0.05, 0.05, 0.05), 0.45, metal=0.8)
lens_m = mat("Lens", (1, 0.6, 0.25), 0.3, emit=(1.0, 0.55, 0.2), strength=60)
wood_m = tex_mat("PoleWood", "white_planks_clean", 1.0, (0.18, 0.13, 0.09), 1.0, 0.4)
for i, y in enumerate(range(10, int(STREET_END), 36)):
    s = 1 if i % 2 else -1
    cyl("Pole", (s * 6.4, y, 3.6), 0.11, 7.2, pole_m, r2=0.07)
    box("Arm", (s * 5.6, y, 7.15), (1.7, 0.1, 0.1), pole_m, rot=(0, R(s * 6), 0))
    box("Head", (s * 4.7, y, 7.05), (0.9, 0.45, 0.2), pole_m, bevel=0.06)
    box("LensBox", (s * 4.7, y, 6.94), (0.7, 0.32, 0.03), lens_m)
    light("SPOT", "Sodium", 5500, (1.0, 0.58, 0.28), (s * 4.7, y, 6.85), rot=(0, 0, 0), spot_size=R(120),
          spot_blend=0.5, shadow_soft_size=0.25, use_shadow=True)
    light("POINT", "SodiumFill", 120, (1.0, 0.58, 0.28), (s * 4.7, y, 6.5), use_shadow=False, shadow_soft_size=1.0)
wire_m = mat("Wire", (0.005, 0.005, 0.005), 0.5)
PY = list(range(0, int(STREET_END), 42))
for y in PY:
    cyl("UtilPole", (-9.2, y, 5.0), 0.16, 10.0, wood_m, r2=0.12)
    box("Cross", (-9.2, y, 9.4), (2.4, 0.14, 0.14), wood_m)
    if y % 168 == 0:
        box("Transformer", (-9.0, y, 8.2), (0.5, 0.5, 0.8), pole_m, bevel=0.05)
for y0, y1 in zip(PY, PY[1:]):
    for dx in (-1.0, 0.0, 1.0):
        cd = bpy.data.curves.new("Wire", "CURVE")
        cd.dimensions, cd.bevel_depth = "3D", 0.012
        sp = cd.splines.new("POLY")
        n = 10
        sp.points.add(n)
        for k in range(n + 1):
            u = k / n
            sp.points[k].co = (-9.2 + dx, y0 + (y1 - y0) * u, 9.45 - 0.9 * 4 * u * (1 - u), 1)
        link(bpy.data.objects.new("Wire", cd))
        cd.materials.append(wire_m)

# ---------- a plain, unbranded gas station ---------------------------------------------------------
canopy_m = mat("Canopy", (0.75, 0.75, 0.75), 0.5)
canopy_glow = mat("CanopyGlow", (1, 1, 1), 0.3, emit=(0.85, 0.95, 1.0), strength=8)
store_glow = mat("StoreGlow", (1, 1, 1), 0.3, emit=(0.9, 0.95, 1.0), strength=5)
red_m = mat("PumpRed", (0.35, 0.03, 0.03), 0.35, coat=0.6)
screen_m = mat("PumpScreen", (0, 0, 0), 0.3, emit=(0.4, 0.9, 0.6), strength=3)
lot_m = tex_mat("Lot", "concrete_floor_02", 4.0, (0.5, 0.5, 0.5), 0.8, 0.15, wet=0.6)
SX = 17
box("Lot", (SX + 4, STATION_Y, 0.04), (22, 40, 0.06), lot_m)
box("Canopy", (SX, STATION_Y, 5.3), (10, 16, 0.7), canopy_m, bevel=0.05)
box("CanopyUnder", (SX, STATION_Y, 4.94), (9.4, 15.4, 0.02), canopy_glow)
for dy in (-4.5, 4.5):
    box("Post", (SX, STATION_Y + dy, 2.5), (0.4, 0.4, 5.0), canopy_m)
    box("Island", (SX, STATION_Y + dy, 0.12), (1.4, 3.2, 0.2), curb_m)
    box("Pump", (SX - 0.2, STATION_Y + dy - 0.9, 1.0), (0.7, 0.9, 1.8), red_m, bevel=0.05)
    box("Screen", (SX - 0.57, STATION_Y + dy - 0.9, 1.4), (0.02, 0.5, 0.3), screen_m)
box("Store", (SX + 10, STATION_Y, 2.3), (7, 18, 4.6), tex_mat("StoreWall", "brick_wall_001", 2.0, (0.4, 0.38, 0.36)))
box("StoreFront", (SX + 6.47, STATION_Y, 1.6), (0.05, 14, 2.4), store_glow)
box("Sign", (SX + 6.4, STATION_Y, 4.0), (0.2, 10, 0.8), store_glow)
light("AREA", "CanopyLight", 9000, (0.85, 0.95, 1.0), (SX, STATION_Y, 4.85), size=8)
light("AREA", "StoreLight", 3000, (0.9, 0.95, 1.0), (SX + 5.5, STATION_Y, 2.0), size=10, rot=(0, R(-90), 0))

# ---------- the SUV: boxy 90s shape, dark green paint, an open sunroof ------------------------------
rig = link(bpy.data.objects.new("Car", None))
CAR_X = 2.6
liner = mat("Headliner", (0.06, 0.055, 0.05), 0.95)
trim = mat("Trim", (0.012, 0.012, 0.013), 0.6)
body = mat("Body", (0.02, 0.07, 0.045), 0.3, metal=0.55, coat=1.0)
chrome = mat("Chrome", (0.8, 0.8, 0.8), 0.12, metal=1.0)
glass = mat("Glass", (0.01, 0.012, 0.015), 0.03, alpha=0.15)
tire = mat("Tire", (0.012, 0.012, 0.012), 0.85)
seatm = mat("Seat", (0.035, 0.032, 0.03), 0.95)
gauge_ring = mat("GaugeRing", (0, 0, 0), 0.5, emit=(0.2, 0.75, 1.0), strength=4)
gauge_face = mat("GaugeFace", (0.01, 0.01, 0.012), 0.4)
needle_m = mat("Needle", (0, 0, 0), 0.5, emit=(1.0, 0.25, 0.1), strength=8)
head_l = mat("HeadLamp", (1, 1, 1), 0.2, emit=(1.0, 0.95, 0.85), strength=60)
tail_l = mat("TailLamp", (0.3, 0, 0), 0.3, emit=(1.0, 0.05, 0.02), strength=15)
Z = 1.62
B = 0.04
box("RoofFront", (0, 0.75, Z), (1.78, 0.7, 0.08), body, rig, bevel=B)
box("RoofBack", (0, -1.42, Z), (1.78, 1.5, 0.08), body, rig, bevel=B)
for s in (-1, 1):
    box("RoofSide", (s * 0.67, -0.32, Z), (0.44, 2.9, 0.08), body, rig, bevel=B)
    box("RoofRail", (s * 0.7, -0.6, Z + 0.07), (0.05, 2.6, 0.04), chrome, rig, bevel=0.015)
box("Liner", (0, -1.42, Z - 0.06), (1.7, 1.5, 0.03), liner, rig)
box("LinerF", (0, 0.75, Z - 0.06), (1.7, 0.7, 0.03), liner, rig)
box("SunroofLip", (0, 0.38, Z - 0.05), (0.9, 0.05, 0.07), trim, rig)
box("SunroofLipB", (0, -0.62, Z - 0.05), (0.9, 0.05, 0.07), trim, rig)
box("Floor", (0, -0.1, 0.42), (1.8, 4.3, 0.1), trim, rig)
for s in (-1, 1):
    box("Side", (s * 0.9, -0.1, 0.78), (0.08, 4.3, 0.72), body, rig, bevel=B)
    box("Molding", (s * 0.95, -0.1, 0.72), (0.03, 4.2, 0.08), trim, rig)
    box("Flare", (s * 0.94, 2.75, 0.62), (0.06, 1.1, 0.12), trim, rig, bevel=0.02)
    box("Flare", (s * 0.94, -1.4, 0.62), (0.06, 1.1, 0.12), trim, rig, bevel=0.02)
    box("APillar", (s * 0.85, 1.42, 1.3), (0.08, 0.08, 0.95), body, rig, rot=(R(56), 0, 0), bevel=0.02)
    box("BPillar", (s * 0.88, -0.35, 1.36), (0.08, 0.12, 0.5), trim, rig)
    box("CPillar", (s * 0.86, -2.1, 1.36), (0.1, 0.24, 0.5), body, rig, bevel=0.02)
    box("SideGlass", (s * 0.89, -0.85, 1.36), (0.01, 3.0, 0.48), glass, rig)
    box("MirrorArm", (s * 1.0, 1.15, 1.18), (0.2, 0.06, 0.05), trim, rig)
    box("SideMirror", (s * 1.12, 1.12, 1.2), (0.08, 0.16, 0.14), body, rig, bevel=0.02)
    box("Handle", (s * 0.95, 0.35, 1.06), (0.03, 0.18, 0.04), chrome, rig)
    box("Handle", (s * 0.95, -0.95, 1.06), (0.03, 0.18, 0.04), chrome, rig)
box("Rear", (0, -2.22, 1.0), (1.8, 0.1, 1.25), body, rig, bevel=B)
box("RearGlass", (0, -2.28, 1.3), (1.5, 0.01, 0.48), glass, rig)
box("Spare", (0, -2.5, 0.95), (0.7, 0.25, 0.7), tire, rig, bevel=0.2)
box("Windshield", (0, 1.42, 1.3), (1.62, 0.01, 1.05), glass, rig, rot=(R(-34), 0, 0))
box("Hood", (0, 2.95, 0.74), (1.8, 2.1, 0.62), body, rig, bevel=0.05)
box("Grille", (0, 4.01, 0.78), (1.1, 0.03, 0.26), trim, rig)
for k in range(4):
    box("GrilleBar", (0, 4.03, 0.68 + k * 0.07), (1.05, 0.02, 0.015), chrome, rig)
box("Bumper", (0, 4.05, 0.46), (1.86, 0.22, 0.3), trim, rig, bevel=0.06)
box("RearBumper", (0, -2.33, 0.46), (1.86, 0.22, 0.3), trim, rig, bevel=0.06)
box("Plate", (0, -2.45, 0.8), (0.5, 0.01, 0.24), mat("PlateM", (0.6, 0.6, 0.55), 0.5), rig)
for s in (-1, 1):
    box("HeadLamp", (s * 0.66, 4.01, 0.86), (0.36, 0.05, 0.18), head_l, rig)
    box("TailLamp", (s * 0.76, -2.28, 1.1), (0.18, 0.04, 0.38), tail_l, rig)
wheels = []
rim_m = mat("Rim", (0.5, 0.5, 0.52), 0.25, metal=1.0)
for s in (-1, 1):
    for y in (2.8, -1.4):
        wh = link(bpy.data.objects.new("Wheel", None))
        wh.parent, wh.location = rig, (s * 0.92, y, 0.4)
        t = cyl("Tire", (0, 0, 0), 0.4, 0.3, tire, wh, rot=(0, R(90), 0), n=28)
        bv = t.modifiers.new("Bevel", "BEVEL")
        bv.width, bv.segments = 0.08, 4
        cyl("Rim", (s * 0.155, 0, 0), 0.24, 0.02, rim_m, wh, rot=(0, R(90), 0), n=24)
        for k in range(5):
            a = 2 * math.pi * k / 5
            box("Spoke", (s * 0.165, 0.12 * math.cos(a), 0.12 * math.sin(a)), (0.02, 0.05, 0.2), rim_m, wh, rot=(a, 0, 0))
        wheels.append(wh)
box("Dash", (0, 1.62, 0.8), (1.75, 0.8, 0.32), trim, rig, bevel=0.05)
box("DashTop", (0, 1.42, 0.98), (1.7, 0.35, 0.06), trim, rig, bevel=0.03)
box("Console", (0, 0.3, 0.6), (0.3, 1.2, 0.3), trim, rig, bevel=0.04)
for s in (-1, 1):
    box("Seat", (s * 0.42, -0.45, 0.64), (0.55, 0.58, 0.28), seatm, rig, bevel=0.08)
    box("SeatBack", (s * 0.42, -0.8, 1.02), (0.55, 0.16, 0.8), seatm, rig, rot=(R(-12), 0, 0), bevel=0.08)
    box("Headrest", (s * 0.42, -0.9, 1.52), (0.3, 0.12, 0.2), seatm, rig, bevel=0.05)
box("RearSeat", (0, -1.6, 0.78), (1.6, 0.6, 0.5), seatm, rig, bevel=0.08)
box("Mirror", (0, 1.02, 1.45), (0.26, 0.03, 0.08), trim, rig, bevel=0.01)
steer = link(bpy.data.objects.new("SteerPivot", None))
steer.parent, steer.location, steer.rotation_euler = rig, (-0.42, 0.95, 1.05), (R(62), 0, 0)
bpy.ops.mesh.primitive_torus_add(major_radius=0.19, minor_radius=0.018, location=(0, 0, 0))
ring = bpy.context.object
ring.data.materials.append(trim)
ring.parent = steer
cyl("WheelHub", (0, 0, 0), 0.06, 0.06, trim, steer)
box("Column", (-0.42, 1.1, 0.95), (0.06, 0.4, 0.06), trim, rig, rot=(R(62), 0, 0))
GZ, GY = 0.98, 1.26
for gx in (-0.5, -0.32):
    cyl("Gauge", (gx, GY + 0.01, GZ), 0.065, 0.01, gauge_face, rig, rot=(R(70), 0, 0), n=28)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.065, minor_radius=0.005, location=(gx, GY, GZ), rotation=(R(70), 0, 0))
    g = bpy.context.object
    g.data.materials.append(gauge_ring)
    g.parent = rig
needle_pivot = link(bpy.data.objects.new("NeedlePivot", None))
needle_pivot.parent, needle_pivot.location, needle_pivot.rotation_euler = rig, (-0.5, GY - 0.005, GZ), (R(70), 0, 0)
nd = box("Needle", (0, 0.03, 0), (0.006, 0.06, 0.003), needle_m)
nd.parent = needle_pivot
box("Radio", (0, 1.3, 0.9), (0.24, 0.05, 0.08), trim, rig, rot=(R(70), 0, 0))
for s in (-1, 1):
    light("SPOT", "Headlight", 2500, (1.0, 0.93, 0.8), (s * 0.66, 4.1, 0.86), parent=rig, rot=(R(85), 0, 0),
          spot_size=R(48), spot_blend=0.5, shadow_soft_size=0.05)
light("POINT", "DashGlow", 25, (0.3, 0.6, 1.0), (-0.3, 1.15, 1.08), parent=rig, shadow_soft_size=0.3)
# soft night light falling in through the windows and sunroof, so faces read inside the cabin
light("AREA", "CabinMoon", 5, (0.55, 0.65, 0.9), (0, -0.3, 1.58), parent=rig, rot=(0, 0, 0), size=0.9, use_shadow=False)
light("AREA", "SideSpill", 8, (1.0, 0.62, 0.35), (1.2, -0.4, 1.4), parent=rig, rot=(0, R(-90), 0), size=1.5, use_shadow=False)

# ---------- the two of them: soft bodies (skin modifier), heads that can turn ---------------------
skin_m = mat("Skin", (0.3, 0.2, 0.15), 0.6)
hair_m = mat("Hair", (0.015, 0.01, 0.008), 0.45)
eye_m = mat("Eye", (0.01, 0.01, 0.01), 0.1)
cloth = {"sister": mat("Hoodie", (0.04, 0.012, 0.014), 0.95), "me": mat("Jacket", (0.015, 0.02, 0.035), 0.9)}
heads, people = {}, {}


def body(who, x, arms):
    """Seated torso, arms and legs as one skin-modifier mesh. arms: hand points (car space)."""
    hip, chest, neck = (x, -0.52, 0.86), (x, -0.6, 1.18), (x, -0.62, 1.38)
    sh = [(x - 0.2, -0.6, 1.32), (x + 0.2, -0.6, 1.32)]
    verts = [hip, chest, neck, sh[0], sh[1]]
    edges = [(0, 1), (1, 2), (1, 3), (1, 4)]
    for k, hand in enumerate(arms):
        s = sh[k]
        elbow = ((s[0] + hand[0]) / 2 + (-0.06 if k == 0 else 0.06), (s[1] + hand[1]) / 2 - 0.05, (s[2] + hand[2]) / 2 - 0.12)
        verts += [elbow, hand]
        edges += [(3 + k, len(verts) - 2), (len(verts) - 2, len(verts) - 1)]
    for kx in (-0.12, 0.12):
        verts += [(x + kx, 0.05, 0.86), (x + kx, 0.25, 0.5)]
        edges += [(0, len(verts) - 2), (len(verts) - 2, len(verts) - 1)]
    me = bpy.data.meshes.new(who)
    me.from_pydata(verts, edges, [])
    me.materials.append(cloth[who])
    o = link(bpy.data.objects.new(f"{who}Body", me))
    o.parent = rig
    o.modifiers.new("Skin", "SKIN")
    radii = [0.17, 0.2, 0.06, 0.08, 0.08, 0.055, 0.045, 0.055, 0.045, 0.08, 0.06, 0.08, 0.06]
    for i, r in enumerate(radii[:len(verts)]):
        me.skin_vertices[0].data[i].radius = (r * (1.25 if i in (0, 1) else 1), r)
    me.skin_vertices[0].data[0].use_root = True
    sub = o.modifiers.new("Sub", "SUBSURF")
    sub.levels = sub.render_levels = 2
    hands = [sphere(f"{who}Hand", h, 0.045, skin_m, rig, scale=(0.9, 1.3, 0.7), seg=12) for h in arms]
    piv = link(bpy.data.objects.new(f"{who}Neck", None))
    piv.parent, piv.location = rig, (x, -0.62, 1.42)
    hd = sphere(f"{who}Head", (0, 0, 0.12), 0.1, skin_m, piv, scale=(0.88, 0.98, 1.18))
    ears = [sphere("Ear", (s * 0.088, -0.01, 0.12), 0.025, skin_m, piv, scale=(0.4, 0.8, 1.2), seg=10) for s in (-1, 1)]
    nose = sphere("Nose", (0, 0.095, 0.1), 0.022, skin_m, piv, scale=(0.8, 1.0, 1.4), seg=10)
    eyes = [sphere("Eye", (s * 0.035, 0.084, 0.135), 0.012, eye_m, piv, seg=10) for s in (-1, 1)]
    if who == "sister":
        hr = [sphere("Hair", (0, -0.015, 0.15), 0.108, hair_m, piv, scale=(0.95, 1.02, 1.12)),
              sphere("HairBack", (0, -0.06, 0.0), 0.1, hair_m, piv, scale=(1.0, 0.6, 1.9))]
    else:
        hr = [sphere("Hair", (0, -0.02, 0.18), 0.104, hair_m, piv, scale=(0.95, 1.0, 0.82))]
    heads[who] = piv
    people[who] = [o, hd, nose, *ears, *eyes, *hr, *hands]


body("sister", -0.42, ((-0.6, 0.85, 1.12), (-0.25, 0.85, 1.12)))
body("me", 0.42, ((0.3, -0.05, 0.92), (0.55, -0.05, 0.92)))

# ---------- the thing: a huge ragged membrane, wet black, rippling ----------------------------------
rings, segs = 26, 96
verts, faces = [(0, 0, 0.9)], []
rnd = random.Random(3)
edge = [1 + 0.16 * math.sin(3 * a) + 0.1 * math.sin(7 * a + 1) + 0.08 * math.sin(13 * a + 2) for a in (2 * math.pi * j / segs for j in range(segs))]
for i in range(1, rings + 1):
    r = i / rings
    for j in range(segs):
        a = 2 * math.pi * j / segs
        rr = r * edge[j] * (1 + (0.12 * rnd.random() if i == rings else 0))
        z = 0.9 * (1 - r ** 2) + 0.15 * math.sin(5 * a) * r
        verts.append((rr * math.sin(a) * 8.5, rr * math.cos(a) * 15.0, z))
for j in range(segs):
    faces.append((0, 1 + j, 1 + (j + 1) % segs))
for i in range(rings - 1):
    for j in range(segs):
        a, b = 1 + i * segs + j, 1 + i * segs + (j + 1) % segs
        faces.append((a, a + segs, b + segs, b))
thing = mesh("Mass", verts, faces, [mat("Void", (0.002, 0.002, 0.0025), 0.45, coat=0.15)], smooth=True)
sol = thing.modifiers.new("Solid", "SOLIDIFY")
sol.thickness, sol.offset = 0.35, -1
tex = bpy.data.textures.new("Lumps", "CLOUDS")
tex.noise_scale = 0.8
lumps = thing.modifiers.new("Lumps", "DISPLACE")
lumps.texture, lumps.strength = tex, 0.7
wave = thing.modifiers.new("Ripple", "WAVE")
wave.use_x, wave.use_y = False, True
wave.height, wave.width, wave.speed, wave.narrowness = 0.6, 3.5, 0.18, 0.8
sub = thing.modifiers.new("Sub", "SUBSURF")
sub.levels = sub.render_levels = 1

# ---------- camera ---------------------------------------------------------------------------------
cam_d = bpy.data.cameras.new("Cam")
cam_d.clip_start = 0.02
cam_d.dof.use_dof = True
cam = link(bpy.data.objects.new("Cam", cam_d))
sc.camera = cam
look = link(bpy.data.objects.new("Look", None))
track = cam.constraints.new("TRACK_TO")
track.target, track.track_axis, track.up_axis = look, "TRACK_NEGATIVE_Z", "UP_Y"
track.influence = 0.0


def key(obj, path, frame, value, index=None):
    if index is None:
        setattr(obj, path, value)
        obj.keyframe_insert(path, frame=frame)
    else:
        getattr(obj, path)[index] = value
        obj.keyframe_insert(path, index=index, frame=frame)


def focus(f, dist, fstop):
    cam_d.dof.focus_distance = dist
    cam_d.dof.aperture_fstop = fstop
    cam_d.keyframe_insert("dof.focus_distance", frame=f)
    cam_d.keyframe_insert("dof.aperture_fstop", frame=f)


for f in sorted({1, gas_at, TOTAL}):
    key(rig, "location", f, (CAR_X, car_y(f), 0))
    for wh in wheels:
        key(wh, "rotation_euler", f, (car_y(f) / 0.4, 0, 0))

_last_follow = {}


def cam_at(f, world_loc, rot=None, lens=24, follow=False, target=None, dist=8.0, fstop=8.0):
    """One camera state at frame f. follow: the camera rides with the car (location relative to it)."""
    loc = world_loc
    if follow:
        loc = (CAR_X + world_loc[0], car_y(f) + world_loc[1], world_loc[2])
        prev = _last_follow.get("f")
        if prev is not None and prev[0] < f and f - prev[0] < 400:
            for g in range(prev[0] + 4, f, 4):
                u = (g - prev[0]) / (f - prev[0])
                off = [p0 + (p1 - p0) * u for p0, p1 in zip(prev[1], world_loc)]
                key(cam, "location", g, (CAR_X + off[0], car_y(g) + off[1], off[2]))
        _last_follow["f"] = (f, world_loc)
    else:
        _last_follow["f"] = None
    key(cam, "location", f, loc)
    if rot is not None:
        key(cam, "rotation_euler", f, tuple(R(a) for a in rot))
    key(cam_d, "lens", f, lens)
    track.influence = 1.0 if target is not None else 0.0
    track.keyframe_insert("influence", frame=f)
    if target is not None:
        key(look, "location", f, target)
    focus(f, dist, fstop)


def thing_at(f, dy, z, x=0.0, strength=0.7):
    key(thing, "location", f, (CAR_X + x, car_y(f) + dy, z))
    lumps.strength = strength
    lumps.keyframe_insert("strength", frame=f)


hidden_spans = []
show_thing = lambda a, b: hidden_spans.append((a, b))
_shown_once = set()


def pov(who_hidden, a, b):
    for o in people[who_hidden]:
        if o.name not in _shown_once:
            _shown_once.add(o.name)
            o.hide_render = False
            o.keyframe_insert("hide_render", frame=1)
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=a)
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=b)


car_pt = lambda f, dz=1.0: (CAR_X, car_y(f), dz)
UP = dict(loc=(0.0, -0.18, 1.22), rot=(182, 0, 180), lens=15)
handheld = []  # (start, end, amount): shots that get a nervous handheld drift

for s in SHOTS:
    a, b, name = s["start"], s["end"], s["name"]
    d = b - a
    at = lambda p: int(a + p * d)
    if name == "ext_wide":  # low on the curb ahead, the SUV coming at us out of the dark
        y0 = car_y(a) + 40
        cam_at(a, (-4.5, y0, 0.6), lens=28, target=car_pt(a, 1.2), dist=40, fstop=5.6)
        cam_at(b - 1, (-4.0, y0 + 1.5, 0.5), lens=35, target=car_pt(b, 1.2), dist=max(6, 40 - car_y(b) + car_y(a)), fstop=5.6)
    elif name == "ext_side":
        cam_at(a, (-6.5, 1.5, 1.0), rot=(90, 0, -90), lens=32, follow=True, dist=6.5)
        cam_at(b - 1, (-5.5, -1.0, 1.1), rot=(90, 0, -95), lens=32, follow=True, dist=5.5)
    elif name == "wheel_low":  # tight on the front tire rolling on the wet road
        cam_at(a, (-1.9, 4.6, 0.25), rot=(88, 0, -150), lens=24, follow=True, dist=2.4, fstop=2.8)
        cam_at(b - 1, (-1.8, 4.2, 0.28), rot=(88, 0, -146), lens=26, follow=True, dist=2.2, fstop=2.8)
    elif name == "ext_top":
        cam_at(a, (0, -2.2, 9.5), rot=(14, 0, 0), lens=32, follow=True, dist=8.2)
        cam_at(b - 1, (0, -0.6, 6.4), rot=(8, 0, 0), lens=32, follow=True, dist=5.0)
    elif name == "ext_high":
        cam_at(a, (-2.0, -30, 16), rot=(62, 0, -3), lens=24, follow=True, dist=34)
        cam_at(b - 1, (-1.0, -20, 11), rot=(66, 0, -2), lens=26, follow=True, dist=22)
    elif name == "pov_front":
        cam_at(a, (0.38, -0.5, 1.28), rot=(90, 0, -3), lens=18, follow=True, dist=20)
        cam_at(b - 1, (0.38, -0.42, 1.28), rot=(90.5, 0, -1), lens=21, follow=True, dist=20)
        pov("me", a, b)
        handheld.append((a, b, 0.4))
    elif name == "hood_ahead":  # low on the hood, the empty street rushing at us
        cam_at(a, (0, 4.3, 1.05), rot=(88, 0, 0), lens=20, follow=True, dist=30)
        cam_at(b - 1, (0, 4.3, 1.0), rot=(89, 0, 0), lens=22, follow=True, dist=30)
    elif name in ("dash_close", "gauge_rise"):
        cam_at(a, (-0.42, 0.66, 1.12), rot=(70, 0, 0), lens=40, follow=True, dist=0.62, fstop=2.0)
        cam_at(b - 1, (-0.45, 0.78, 1.08), rot=(70, 0, 0), lens=50, follow=True, dist=0.5, fstop=2.0)
        pov("me", a, b)
        if name == "gauge_rise":
            key(needle_pivot, "rotation_euler", a, (R(70), R(55), 0))
            key(needle_pivot, "rotation_euler", at(0.42), (R(70), R(55), 0))
            key(needle_pivot, "rotation_euler", b, (R(70), R(-25), 0))
        else:
            key(needle_pivot, "rotation_euler", a, (R(70), R(55), 0))
            key(needle_pivot, "rotation_euler", b, (R(70), R(55), 0))
    elif name in ("back_seat", "sister_close", "me_close", "hands_wheel"):
        # from the back seat: the two of them dark against the windshield and the lit street ahead
        side = {"sister_close": -0.3, "hands_wheel": -0.35, "me_close": 0.3}.get(name, 0.0)
        lens = 24 if name == "back_seat" else 30
        cam_at(a, (side * 0.15, -1.3, 1.44), rot=(84, 0, side * -25), lens=lens - 4, follow=True, dist=0.75, fstop=2.8)
        cam_at(b - 1, (side * 0.15, -1.15, 1.43), rot=(84, 0, side * -28), lens=lens, follow=True, dist=0.65, fstop=2.8)
        handheld.append((a, b, 0.4))
    elif name == "rear_window":  # back over the seats, the empty road falling away behind
        cam_at(a, (0, -0.9, 1.45), rot=(86, 0, 180), lens=24, follow=True, dist=20)
        cam_at(b - 1, (0, -1.1, 1.42), rot=(86, 0, 180), lens=28, follow=True, dist=20)
        handheld.append((a, b, 0.4))
    elif name == "ext_chase":
        cam_at(a, (0, -10.5, 2.2), rot=(84, 0, 0), lens=26, follow=True, dist=10.5)
        cam_at(b - 1, (0.6, -7.0, 1.6), rot=(86, 0, 4), lens=28, follow=True, dist=7)
    elif name == "side_window":
        cam_at(a, (0.3, -0.5, 1.28), rot=(90, 0, -90), lens=24, follow=True, dist=15)
        cam_at(b - 1, (0.3, -0.5, 1.28), rot=(90, 0, -94), lens=28, follow=True, dist=15)
        pov("me", a, b)
    elif name == "house_dark":  # dark houses sliding past, not a light on
        cam_at(a, (0.5, -0.3, 1.3), rot=(92, 0, -70), lens=30, follow=True, dist=16)
        cam_at(b - 1, (0.5, -0.3, 1.3), rot=(92, 0, -78), lens=30, follow=True, dist=16)
        pov("me", a, b)
    elif name == "ext_low_pass":
        y0 = car_y(a) + 28
        cam_at(a, (-2.6, y0, 0.3), lens=18, target=car_pt(a, 2.4), dist=25)
        cam_at(b - 1, (-2.6, y0, 0.3), lens=18, target=car_pt(b, 3.0), dist=6)
        thing_at(at(0.1), 70, 16)
        thing_at(at(0.55), 0, 4.2)
        thing_at(at(0.95), -70, 14)
        show_thing(at(0.1), b)
    elif name.startswith("up_sunroof"):
        cam_at(a, UP["loc"], rot=UP["rot"], lens=UP["lens"], follow=True, dist=6, fstop=11)
        end_lens = 17 if name == "up_sunroof_end" else 16
        cam_at(b - 1, UP["loc"], rot=(181, 0, 180), lens=end_lens, follow=True, dist=6, fstop=11)
        pov("me", a, b)
        handheld.append((a, b, 0.35))
        if name == "up_sunroof_pass":
            thing_at(at(0.2), 40, 7.5)
            thing_at(at(0.5), 0, 3.8)
            thing_at(at(0.8), -40, 7.5)
            show_thing(at(0.2), at(0.85))
        elif name == "up_sunroof_dark":
            thing_at(a, 9, 3.4, strength=0.8)
            thing_at(at(0.5), 0, 3.1, strength=1.2)
            thing_at(b, -9, 3.4, strength=0.8)
            show_thing(a, b)
        elif name == "up_sunroof_leave":
            thing_at(a, -9, 3.4)
            thing_at(at(0.3), -45, 8.5)
            show_thing(a, at(0.35))
        elif name == "up_sunroof_end":
            j = PLAN["jump"]
            thing_at(j - 5, 26, 2.8, strength=1.3)
            thing_at(j, 0, 1.85, strength=1.6)
            thing_at(PLAN["black"], -2, 1.8, strength=1.8)
            show_thing(j - 5, TOTAL)
            for f, jit in ((j - 1, (181, 0, 180)), (j + 1, (185, 2, 177)), (j + 3, (177, -1.6, 183)),
                           (j + 5, (183, 0.8, 179)), (j + 8, (181, 0, 180))):
                key(cam, "rotation_euler", f, tuple(R(v) for v in jit))
    elif name == "ext_top_high":
        cam_at(a, (0, 0, 48), rot=(0, 0, 0), lens=30, follow=True, dist=48)
        cam_at(b - 1, (0, 0, 38), rot=(0, 0, 0), lens=30, follow=True, dist=38)
        thing_at(at(0.1), 45, 4.8)
        thing_at(at(0.9), -45, 4.8)
        show_thing(at(0.1), at(0.92))
    elif name == "ext_street_pan":
        y0 = car_y(a) + 14
        cam_at(a, (-7.0, y0, 1.4), lens=24, target=car_pt(a, 1.2), dist=16)
        cam_at(b - 1, (-7.0, y0, 1.4), lens=24, target=car_pt(b, 1.2), dist=12)
    elif name in ("int_two_shot", "int_look"):
        cam_at(a, (0, 1.05, 1.32), rot=(88, 0, 180), lens=18, follow=True, dist=1.6, fstop=4)
        cam_at(b - 1, (0, 0.92, 1.32), rot=(88, 0, 180), lens=20, follow=True, dist=1.5, fstop=4)
        handheld.append((a, b, 0.3))
        if name == "int_look":
            for who, sgn in (("sister", -1), ("me", 1)):
                key(heads[who], "rotation_euler", a, (0, 0, 0))
                key(heads[who], "rotation_euler", at(0.15), (0, 0, 0))
                key(heads[who], "rotation_euler", at(0.32), (0, 0, R(sgn * 40)))
                key(heads[who], "rotation_euler", b, (0, 0, R(sgn * 42)))
        else:
            for who in heads:
                key(heads[who], "rotation_euler", a, (0, 0, 0))
    elif name == "ext_back_high":
        y0 = car_y(a) - 6
        cam_at(a, (CAR_X - 1.5, y0, 6.5), lens=24, target=car_pt(a, 0.8), dist=9)
        cam_at(b - 1, (CAR_X - 1.5, y0, 7.5), lens=26, target=car_pt(b, 0.8), dist=12)
    elif name == "ext_station":
        cam_at(a, (-5, STATION_Y - 10, 2.6), lens=24, target=(SX - 4, STATION_Y, 1.5), dist=22)
        cam_at(b - 1, (-5, STATION_Y - 6, 2.4), lens=26, target=(SX - 5, STATION_Y + 2, 1.5), dist=20)

thing.hide_render = True
thing.keyframe_insert("hide_render", frame=1)
for a, b in hidden_spans:
    thing.hide_render = False
    thing.keyframe_insert("hide_render", frame=a)
    thing.hide_render = True
    thing.keyframe_insert("hide_render", frame=min(b, TOTAL + 1))

set_interp(rig, "LINEAR")
for wh in wheels:
    set_interp(wh, "LINEAR")


def cut_curves(idblock, ease=False):
    """Inside a shot: linear (or eased); a hard cut between shots (no blending across the cut)."""
    starts = {s["start"] for s in SHOTS}
    for fc in curves_of(idblock):
        pts = fc.keyframe_points
        for i, k in enumerate(pts):
            nxt = pts[i + 1].co[0] if i + 1 < len(pts) else None
            k.interpolation = "CONSTANT" if (nxt is not None and int(round(nxt)) in starts) else ("BEZIER" if ease else "LINEAR")


for blk in (cam, cam_d, look, needle_pivot):
    cut_curves(blk)
for h in heads.values():
    cut_curves(h, ease=True)
set_interp(thing, "BEZIER")

# A nervous handheld drift on the camera's rotation in the shots that call for it.
rot_curves = [fc for fc in curves_of(cam) if fc.data_path == "rotation_euler"]
for idx, fc in enumerate(rot_curves[:2]):
    for a, b, amt in handheld:
        nm = fc.modifiers.new("NOISE")
        nm.scale, nm.strength, nm.phase = 18 + 6 * idx, R(1.2) * amt, 3.7 * idx + a * 0.01
        nm.use_restricted_range = True
        nm.frame_start, nm.frame_end = a, b - 1

OUT.mkdir(parents=True, exist_ok=True)
if STILL:
    for f in STILL:
        sc.frame_set(f)
        sc.render.filepath = str(OUT / f"still_{f:05}.jpg")
        bpy.ops.render.render(write_still=True)
else:
    sc.render.filepath = str(OUT / "f_")
    sc.render.use_overwrite = False  # resume: skip frames already on disk
    if RANGE:
        sc.frame_start, sc.frame_end = RANGE
    bpy.ops.render.render(animation=True)
