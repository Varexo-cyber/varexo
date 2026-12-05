"""Monolith canyon scene. Run: blender --background --python monoliths.py [-- preview]
Builds real meshes (modifiers applied), saves monoliths.blend, renders a still."""
import bpy, bmesh, random, math, sys, os
from mathutils import Vector

PREVIEW = "preview" in sys.argv
OUT = os.path.dirname(os.path.abspath(__file__))
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene

# ---------- materials ----------
def rock_mat(name, dark=0.06, light=0.22):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    bsdf = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 3; n1.inputs["Detail"].default_value = 15
    vor = N.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 6
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (dark, dark, dark * 1.05, 1)
    ramp.color_ramp.elements[1].color = (light, light, light * 1.05, 1)
    mix = N.new("ShaderNodeMath"); mix.operation = "MULTIPLY"
    L.new(tc.outputs["Object"], n1.inputs["Vector"]); L.new(tc.outputs["Object"], vor.inputs["Vector"])
    L.new(n1.outputs["Fac"], mix.inputs[0]); L.new(vor.outputs["Distance"], mix.inputs[1])
    L.new(mix.outputs[0], ramp.inputs["Fac"]); L.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.85
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6
    L.new(mix.outputs[0], bump.inputs["Height"]); L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m

def ground_mat():
    m = bpy.data.materials.new("WetGround"); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N["Principled BSDF"]
    n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 0.4; n.inputs["Detail"].default_value = 8
    r = N.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = 0.38; r.color_ramp.elements[1].position = 0.42
    r.color_ramp.elements[0].color = (0.02,0.02,0.02,1); r.color_ramp.elements[1].color = (0.75,0.75,0.75,1)
    L.new(n.outputs["Fac"], r.inputs["Fac"])
    L.new(r.outputs["Color"], b.inputs["Roughness"])   # puddles = black = glossy
    c = N.new("ShaderNodeTexNoise"); c.inputs["Scale"].default_value = 8
    cr = N.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].color = (0.01, 0.01, 0.011, 1); cr.color_ramp.elements[1].color = (0.07, 0.07, 0.075, 1)
    L.new(c.outputs["Fac"], cr.inputs["Fac"]); L.new(cr.outputs["Color"], b.inputs["Base Color"])
    return m

ROCK = rock_mat("Rock"); GROUND = ground_mat()

# ---------- helpers ----------
def displace(obj, scale, strength, tex_type="VORONOI", levels=5):
    sub = obj.modifiers.new("sub", "SUBSURF"); sub.levels = sub.render_levels = levels
    sub.subdivision_type = "SIMPLE"
    for i, (s, st) in enumerate([(scale, strength), (scale * 4, strength * 0.3)]):
        t = bpy.data.textures.new(f"{obj.name}_t{i}", tex_type)
        if tex_type == "VORONOI": t.noise_scale = s
        else: t.noise_scale = s
        d = obj.modifiers.new(f"disp{i}", "DISPLACE"); d.texture = t; d.strength = st
        d.texture_coords = "GLOBAL" if i else "LOCAL"
    bpy.context.view_layer.objects.active = obj
    for m in list(obj.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)

def pillar(name, loc, size, rot=0, lv=5):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.object; o.name = name; o.scale = size; o.rotation_euler.z = rot
    bpy.ops.object.transform_apply(scale=True)
    # bevel blockiness away slightly, then carve
    bev = o.modifiers.new("bev", "BEVEL"); bev.width = min(size) * 0.15; bev.segments = 2
    bpy.ops.object.modifier_apply(modifier="bev")
    displace(o, max(size) * 0.35, min(size) * 0.25, levels=lv)
    t = bpy.data.textures.new(name + "_strata", "STUCCI"); t.noise_scale = 1.2
    e = bpy.data.objects.new(name + "_strataE", None); scn.collection.objects.link(e)
    e.location = o.location; e.scale = (6, 6, 0.6)
    d = o.modifiers.new("strata", "DISPLACE"); d.texture = t; d.strength = min(size) * 0.18
    d.texture_coords = "OBJECT"; d.texture_coords_object = e
    t2 = bpy.data.textures.new(name + "_crack", "DISTORTED_NOISE"); t2.noise_scale = 0.8; t2.distortion = 2
    d2 = o.modifiers.new("crack", "DISPLACE"); d2.texture = t2; d2.strength = min(size) * 0.12; d2.texture_coords = "GLOBAL"
    bpy.ops.object.modifier_apply(modifier="strata"); bpy.ops.object.modifier_apply(modifier="crack")
    o.data.materials.append(ROCK); bpy.ops.object.shade_smooth()
    return o

lv = 6 if PREVIEW else 7

# ---------- monoliths ----------
pillar("Monolith_Center", (0, 60, 22), (3.5, 3.5, 26), 0.3, lv)
pillar("Cliff_Left", (-22, 30, 18), (7, 9, 30), -0.2, lv)
pillar("Cliff_Right", (20, 26, 22), (6, 8, 32), 0.25, lv)
pillar("Pillar_FarL", (-12, 80, 14), (3, 3, 20), 0.6, lv - 1)
pillar("Pillar_FarR", (14, 85, 12), (3, 4, 18), -0.4, lv - 1)
pillar("Frame_Left", (-9, 6, 15), (2.5, 3, 25), 0.1, lv - 1)

# ---------- ground ----------
bpy.ops.mesh.primitive_plane_add(size=140, location=(0, 60, 0))
g = bpy.context.object; g.name = "Ground"
displace(g, 1.5, 0.8, "CLOUDS", levels=9 if not PREVIEW else 8)
g.data.materials.append(GROUND); bpy.ops.object.shade_smooth()

# ---------- debris (instanced real meshes) ----------
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, location=(0, -100, 0))
base = bpy.context.object; base.name = "DebrisBase"
displace(base, 0.6, 0.5, levels=1)
base.data.materials.append(ROCK)
coll = bpy.data.collections.new("Debris"); scn.collection.children.link(coll)
for i in range(260):
    o = base.copy(); coll.objects.link(o)
    o.location = (random.gauss(0, 9), random.uniform(30, 80), random.uniform(5, 55))
    s = random.uniform(0.06, 0.45) * (1 + o.location.z / 60)
    o.scale = (s * random.uniform(.6, 1.4), s, s * random.uniform(.5, 1.2))
    o.rotation_euler = [random.uniform(0, 6.28) for _ in range(3)]
for i in range(220):  # ground rocks, denser near camera
    o = base.copy(); coll.objects.link(o)
    y = random.uniform(-3, 70) ** 1.0
    o.location = (random.uniform(-6 - y * .4, 6 + y * .4), y, 0.05)
    s = random.uniform(0.1, 0.6) * (1 + y / 25); o.scale = (s * 1.5, s, s * 0.5)
    o.rotation_euler.z = random.uniform(0, 6.28)
base.hide_render = base.hide_viewport = True

# ---------- hooded figure ----------
bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.45, depth=1.8, location=(0.5, 34, 0.9))
fig = bpy.context.object; fig.name = "Figure"
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.22, location=(0.5, 34, 1.85))
hood = bpy.context.object
fm = bpy.data.materials.new("Cloak"); fm.diffuse_color = (0.01, 0.01, 0.01, 1)
fm.use_nodes = True; fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.01, 0.01, 0.01, 1)
for o in (fig, hood): o.data.materials.append(fm)

# ---------- world, fog, light ----------
w = bpy.data.worlds.new("World"); scn.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.55, 0.6, 0.66, 1); bg.inputs[1].default_value = 0.6
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 60, 30))
fog = bpy.context.object; fog.name = "FogVolume"; fog.scale = (160, 160, 60)
fm2 = bpy.data.materials.new("Fog"); fm2.use_nodes = True; nt = fm2.node_tree
nt.nodes.remove(nt.nodes["Principled BSDF"])
vol = nt.nodes.new("ShaderNodeVolumePrincipled")
vol.inputs["Color"].default_value = (0.85, 0.88, 0.92, 1); vol.inputs["Anisotropy"].default_value = 0.5
# denser fog near ground: density = base * (1 - height)
tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -0.5; mr.inputs["From Max"].default_value = 0.2
mr.inputs["To Min"].default_value = 0.018; mr.inputs["To Max"].default_value = 0.002
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.5
mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
nt.links.new(tc.outputs["Object"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
nt.links.new(mr.outputs[0], mul.inputs[0]); nt.links.new(nz.outputs["Fac"], mul.inputs[1])
nt.links.new(mul.outputs[0], vol.inputs["Density"])
nt.links.new(vol.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
fog.data.materials.append(fm2)

bpy.ops.object.light_add(type="SUN", rotation=(math.radians(25), math.radians(-10), 0))
sun = bpy.context.object; sun.data.energy = 6; sun.data.angle = math.radians(3)
sun.data.color = (0.92, 0.95, 1.0)

# ---------- camera ----------
bpy.ops.object.camera_add(location=(0.5, -6, 1.2))
cam = bpy.context.object; scn.camera = cam
cam.data.lens = 20
cam.rotation_euler = (math.radians(100), 0, 0)
cam.data.dof.use_dof = True; cam.data.dof.focus_distance = 40; cam.data.dof.aperture_fstop = 8

# ---------- render ----------
r = scn.render; r.engine = "CYCLES"
r.resolution_x, r.resolution_y = 1080, 1920
r.resolution_percentage = 30 if PREVIEW else 100
scn.cycles.samples = 48 if PREVIEW else 1024
scn.cycles.use_denoising = True
scn.cycles.volume_step_rate = 4 if PREVIEW else 1
scn.cycles.max_bounces = 6
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            prefs.compute_device_type = t; prefs.get_devices()
            if any(d.type == t for d in prefs.devices):
                for d in prefs.devices: d.use = True
                scn.cycles.device = "GPU"; print("GPU:", t); break
        except Exception: pass
except Exception: pass
scn.view_settings.view_transform = "AgX"
scn.view_settings.look = "AgX - High Contrast"
scn.view_settings.exposure = 0.0

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "monoliths.blend"))
r.filepath = os.path.join(OUT, "preview.png" if PREVIEW else "render.png")
bpy.ops.render.render(write_still=True)
print("DONE", r.filepath)
