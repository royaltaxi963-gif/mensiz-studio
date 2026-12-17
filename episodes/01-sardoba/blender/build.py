import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector

D = '/tmp/claude-0/s/004658077913/scratchpad/sardoba/'
T = D + 'tex/'
FPS = 24
timing = json.load(open(D + 'timing.json'))
B = {b['id']: (b['s'], b['e']) for b in timing['beats']}
END = timing['beats'][-1]['e'] + 1.4
def F(t): return int(round(t * FPS)) + 1

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS
sc.frame_start = 1
sc.frame_end = F(END)
random.seed(7)

# ---------------- materials ----------------
def tex_mat(name, base, scale=0.25, rough_mul=1.0, tint=None, bump=0.6, zmix=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    bsdf = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    def img(fn, col=True):
        n = N.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(T + fn)
        n.projection = 'BOX'; n.projection_blend = 0.25
        if not col: n.image.colorspace_settings.name = 'Non-Color'
        L.new(mp.outputs['Vector'], n.inputs['Vector']); return n
    c = img(base + '_col.jpg'); r = img(base + '_rough.jpg', False); nr = img(base + '_nor.jpg', False)
    colout = c.outputs['Color']
    if tint:
        mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1.0
        L.new(colout, mix.inputs[6]); mix.inputs[7].default_value = (*tint, 1)
        colout = mix.outputs[2]
    L.new(colout, bsdf.inputs['Base Color'])
    L.new(r.outputs['Color'], bsdf.inputs['Roughness'])
    nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = bump
    L.new(nr.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    return m

M_SAND = tex_mat('sand', 'dense_sand', 0.12, tint=(1.15, 1.0, 0.78))
M_SOIL = tex_mat('soil', 'brown_mud_dry', 0.18, tint=(1.05, 0.85, 0.68))
M_BRICK = tex_mat('brick', 'brown_brick_02', 0.55, bump=0.9)
M_PLASTER = tex_mat('plaster', 'clay_plaster', 0.3, tint=(1.35, 1.25, 1.05))

def flat(name, rgb, rough=0.6, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    for k, v in kw.items(): b.inputs[k].default_value = v
    return m

M_WATER = flat('water', (0.05, 0.42, 0.62), 0.04, **{'Transmission Weight': 0.55, 'IOR': 1.33})
M_CAMEL = flat('camel', (0.55, 0.38, 0.2), 0.8)
M_CLOTH = flat('cloth', (0.6, 0.1, 0.08), 0.7)
M_BUSH = flat('bush', (0.32, 0.38, 0.14), 0.9)
M_DARK = flat('dark', (0.04, 0.03, 0.02), 0.9)
M_ROAD = flat('road', (0.62, 0.5, 0.36), 0.95)

# section-face material for ground: sand on top, soil below with darker strata
def ground_mat():
    m = bpy.data.materials.new('ground'); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    out = N['Material Output']; N.remove(N['Principled BSDF'])
    geo = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ')
    L.new(geo.outputs['Position'], sep.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -1.1; mr.inputs['From Max'].default_value = -0.7
    L.new(sep.outputs['Z'], mr.inputs['Value'])
    s1 = N.new('ShaderNodeMixShader'); L.new(mr.outputs['Result'], s1.inputs[0])
    # reuse node trees by appending group-less: build two principled from existing mats via shader nodes copy is complex; simple approach:
    for i, src in enumerate([M_SOIL, M_SAND]):
        # copy nodes
        mapping = {}
        for n in src.node_tree.nodes:
            if n.type == 'OUTPUT_MATERIAL': continue
            nn = N.new(n.bl_idname)
            for attr in ('image', 'projection', 'projection_blend', 'data_type', 'blend_type'):
                if hasattr(n, attr):
                    try: setattr(nn, attr, getattr(n, attr))
                    except Exception: pass
            for a, b2 in zip(n.inputs, nn.inputs):
                if hasattr(a, 'default_value'):
                    try: b2.default_value = a.default_value
                    except Exception: pass
            mapping[n.name] = nn
        for l in src.node_tree.links:
            if l.to_node.type == 'OUTPUT_MATERIAL':
                L.new(mapping[l.from_node.name].outputs[0], s1.inputs[1 + i]); continue
            fo = mapping[l.from_node.name].outputs[list(l.from_node.outputs).index(l.from_socket)]
            ti = mapping[l.to_node.name].inputs[list(l.to_node.inputs).index(l.to_socket)]
            L.new(fo, ti)
    L.new(s1.outputs[0], out.inputs['Surface'])
    return m
M_GROUND = ground_mat()

# ---------------- mesh helpers ----------------
def obj_from_bm(bm, name, mat, origin=(0, 0, 0)):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    o.data.materials.append(mat)
    if origin != (0, 0, 0):
        o.data.transform(__import__('mathutils').Matrix.Translation(-Vector(origin)))
        o.location = origin
    for p in o.data.polygons: p.use_smooth = False
    return o

def ring(name, rb0, rb1, zb, rt0, rt1, zt, mat, a0=0.0, a1=math.pi, seg=56, origin=None):
    """half annulus sector; inner/outer radius at bottom (rb0, rb1) and top (rt0, rt1)"""
    bm = bmesh.new(); rows = []
    for i in range(seg + 1):
        a = a0 + (a1 - a0) * i / seg; c, s = math.cos(a), math.sin(a)
        v = [bm.verts.new((r * c, r * s, z)) for r, z in ((rb0, zb), (rb1, zb), (rt1, zt), (rt0, zt))]
        rows.append(v)
    for i in range(seg):
        A, Bv = rows[i], rows[i + 1]
        for k in range(4):
            bm.faces.new((A[k], A[(k + 1) % 4], Bv[(k + 1) % 4], Bv[k]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(bm, name, mat, origin or (0, 0, zb))

def box(name, x0, x1, y0, y1, z0, z1, mat, origin=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = x0 + (v.co.x + 0.5) * (x1 - x0); v.co.y = y0 + (v.co.y + 0.5) * (y1 - y0); v.co.z = z0 + (v.co.z + 0.5) * (z1 - z0)
    return obj_from_bm(bm, name, mat, origin or ((x0 + x1) / 2, (y0 + y1) / 2, z0))

def boolean_diff(target, cutter):
    mod = target.modifiers.new('b', 'BOOLEAN'); mod.operation = 'DIFFERENCE'; mod.object = cutter; mod.solver = 'EXACT'
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter)

# ---------------- animation helpers ----------------
def ease(o, path, idx, kfs, interp='BEZIER'):
    for fr, val in kfs:
        if idx is None:
            setattr(o, path, val); o.keyframe_insert(path, frame=fr)
        else:
            getattr(o, path)[idx] = val; o.keyframe_insert(path, index=idx, frame=fr)

def appear(o, t):
    o.hide_render = True; o.keyframe_insert('hide_render', frame=1)
    o.hide_render = False; o.keyframe_insert('hide_render', frame=F(t))
    o.hide_viewport = False

def drop_in(o, t, h=2.5, dur=0.45):
    appear(o, t)
    z = o.location.z
    ease(o, 'location', 2, [(F(t), z + h), (F(t + dur), z)])
    ease(o, 'scale', 2, [(F(t), 0.2), (F(t + dur), 1.0)])

def grow(o, axis, t0, t1, frm=0.0, to=1.0):
    appear(o, t0) if frm == 0.0 else None
    ease(o, 'scale', axis, [(F(t0), max(frm, 0.001)), (F(t1), to)])

# ---------------- dimensions ----------------
R_IN = 5.6      # inner radius (water side)
R_WALL = 6.2    # outer radius of brick wall
DEPTH = 12.0
GX0, GX1, GY1, GZ0 = -16.0, 16.0, 24.0, -16.5

# ---------------- ground (back half) ----------------
ground = box('ground', GX0, GX1, 0.0, GY1, GZ0, 0.0, M_GROUND, origin=(0, 0, 0))
cut = ring('cut', 0, R_WALL + 0.02, -DEPTH - 0.6, 0, R_WALL + 0.02, 3, M_DARK, a0=-0.2, a1=math.pi + 0.2, origin=(0, 0, 0))
cut.location.y = 0
bm_fix = cut  # ring sector extends slightly past y<0 to cut cleanly
boolean_diff(ground, cut)
tun = box('tun', R_WALL - 0.3, GX1 + 1, -1.0, 1.6, -DEPTH + 0.2, -DEPTH + 1.6, M_DARK)
boolean_diff(ground, tun)

# front ground (closes section at the end)
groundF = box('groundF', GX0, GX1, -GY1 * 0.6, 0.0, GZ0, 0.0, M_GROUND, origin=(0, 0, 0))
cutF = ring('cutF', 0, R_WALL + 0.02, -DEPTH - 0.6, 0, R_WALL + 0.02, 3, M_DARK, a0=math.pi - 0.2, a1=2 * math.pi + 0.2, origin=(0, 0, 0))
boolean_diff(groundF, cutF)

# dig plug (sand/soil filling the pit)
plug = ring('plug', 0, R_WALL, -DEPTH - 0.6, 0, R_WALL, 0.0, M_GROUND, origin=(0, 0, -DEPTH - 0.6))
# tunnel plug
tplug = box('tplug', R_WALL + 0.03, GX1, 0.0, 1.6, -DEPTH + 0.2, -DEPTH + 1.6, M_SOIL, origin=(R_WALL + 0.03, 0.8, -DEPTH + 0.2))

# road + dunes + bushes on top
road = box('road', GX0, GX1, 13.0, 16.5, 0.0, 0.03, M_ROAD)
for i in range(7):
    x, y = random.uniform(GX0 + 2, GX1 - 2), random.uniform(17.5, GY1 - 1.5)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, location=(x, y, 0))
    d = bpy.context.object; d.scale = (random.uniform(2.5, 4.5), random.uniform(1.5, 2.5), random.uniform(0.4, 0.9)); d.data.materials.append(M_SAND)
    bpy.ops.object.shade_smooth()
for i in range(16):
    x, y = random.uniform(GX0 + 1, GX1 - 1), random.uniform(1.5, GY1 - 1)
    if math.hypot(x, y) < R_WALL + 2 or 12.5 < y < 17: continue
    for k in range(3):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=random.uniform(0.3, 0.55), location=(x + random.uniform(-.4, .4), y + random.uniform(-.4, .4), 0.25))
        bpy.context.object.data.materials.append(M_BUSH)

# ---------------- walls: brick courses (back half) ----------------
course_h = 0.6
n_courses = int(DEPTH / course_h)
wall_courses = []
for k in range(n_courses):
    z0 = -DEPTH + k * course_h
    wall_courses.append(ring('wall%02d' % k, R_IN, R_WALL, z0, R_IN, R_WALL, z0 + course_h, M_BRICK))
# pit floor
floor = ring('floor', 0, R_WALL, -DEPTH - 0.6, 0, R_WALL, -DEPTH, M_BRICK)
# plaster lining
lining = ring('lining', R_IN - 0.08, R_IN, -DEPTH, R_IN - 0.08, R_IN, 0.0, M_PLASTER, origin=(0, 0, -DEPTH))
# water
WATER_TOP = -2.2
water = ring('water', 0, R_IN - 0.08, -DEPTH, 0, R_IN - 0.08, WATER_TOP, M_WATER, origin=(0, 0, -DEPTH))
twater = box('twater', R_WALL + 0.03, GX1, 0.03, 1.5, -DEPTH + 0.2, -DEPTH + 1.25, M_WATER, origin=(GX1, 0.75, -DEPTH + 0.2))

# ---------------- dome (stepped brick courses) ----------------
R_D = R_WALL      # outer dome radius
TH = 0.6
DRUM = 1.2        # low drum above ground
def dome_courses(name, a0, a1, z_base):
    cs = []
    # drum
    cs.append(ring(name + 'drum', R_IN, R_WALL, z_base, R_IN, R_WALL, z_base + DRUM, M_BRICK, a0, a1))
    n = 12
    for k in range(n):
        p0 = (math.pi / 2) * k / n; p1 = (math.pi / 2) * (k + 1) / n * 0.93 if k == n - 1 else (math.pi / 2) * (k + 1) / n
        if k == n - 1: break
        ro0, ro1 = R_D * math.cos(p0), R_D * math.cos(p1)
        ri0, ri1 = max(R_D - TH, 0.01) * math.cos(p0), max(R_D - TH, 0.01) * math.cos(p1)
        z0 = z_base + DRUM + R_D * math.sin(p0); z1 = z_base + DRUM + R_D * math.sin(p1)
        cs.append(ring(name + '%02d' % k, ri0, ro0 + 0.12, z0, ri1, ro1 + 0.12, z1, M_BRICK, a0, a1, seg=48))
    # top lantern (vent)
    zt = z_base + DRUM + R_D * math.sin(p0)
    cs.append(ring(name + 'lant', 0.55, 1.05, zt - 0.2, 0.55, 1.0, zt + 1.0, M_BRICK, a0, a1, seg=24))
    cs.append(ring(name + 'cap', 0.0, 1.2, zt + 1.0, 0.0, 0.2, zt + 1.6, M_BRICK, a0, a1, seg=24))
    return cs
dome = dome_courses('dome', 0, math.pi, 0.0)
domeF = dome_courses('domeF', math.pi, 2 * math.pi, 0.0)
wallF = ring('wallF', R_IN, R_WALL, -0.6, R_IN, R_WALL, 0.0, M_BRICK, math.pi, 2 * math.pi)

# portal (entrance pishtaq) at angle ~160deg
ang = math.radians(158)
px, py = (R_WALL + 0.9) * math.cos(ang), (R_WALL + 0.9) * math.sin(ang)
portal = []
pw, pd, ph = 3.4, 1.6, 4.6
pb = box('portal', -pd / 2, pd / 2, -pw / 2, pw / 2, 0.0, ph, M_BRICK, origin=(0, 0, 0))
door = box('door', -pd / 2 - 0.05, -pd / 2 + 0.6, -0.8, 0.8, 0.0, 2.6, M_DARK, origin=(0, 0, 0))
for o in (pb, door):
    o.location = (px, py, 0); o.rotation_euler.z = ang
arch = ring('arch', 0.0, 0.8, 0, 0.0, 0.8, 1.2, M_DARK, 0, math.pi, seg=16, origin=(0,0,0))
arch.rotation_euler = (math.pi/2, 0, ang + math.pi/2); arch.location = (px + (-pd/2-0.05)*math.cos(ang), py + (-pd/2-0.05)*math.sin(ang), 2.6)
arch.scale = (1, 1, 1)
portal = [pb, door, arch]

# stairs: spiral along inner wall from portal angle down to the water
stairs = []
n_st = 26
for k in range(n_st):
    a = math.radians(158 - k * 4.2)
    z = -0.35 - k * 0.38
    w = ring('step%02d' % k, R_IN - 1.6, R_IN - 0.05, z - 0.38, R_IN - 1.6, R_IN - 0.05, z, M_BRICK, a - math.radians(2.3), a + math.radians(2.3), seg=3)
    stairs.append(w)

# ---------------- camels ----------------
def camel(name, x, y):
    parts = []
    def sph(loc, scl, mat=M_CAMEL):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1, location=loc)
        o = bpy.context.object; o.scale = scl; o.data.materials.append(mat); bpy.ops.object.shade_smooth(); parts.append(o)
    def leg(loc):
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.09, depth=1.3, location=loc)
        o = bpy.context.object; o.data.materials.append(M_CAMEL); parts.append(o)
    sph((0, 0, 1.75), (0.95, 0.42, 0.45)); sph((0, 0, 2.2), (0.42, 0.3, 0.38))
    sph((0.95, 0, 2.15), (0.16, 0.14, 0.5)); sph((1.18, 0, 2.6), (0.32, 0.13, 0.14))
    sph((-0.1, 0, 2.05), (0.5, 0.46, 0.12), M_CLOTH)
    for dx in (-0.6, 0.6):
        for dy in (-0.2, 0.2): leg((dx, dy, 0.65))
    emp = bpy.data.objects.new(name, None); sc.collection.objects.link(emp)
    for p in parts: p.parent = emp
    emp.location = (x, y, 0); return emp
camels = [camel('camel%d' % i, -22 - i * 3.2, 14.6 + (i % 2) * 0.6) for i in range(4)]

# ---------------- timeline ----------------
hs, he = B['hook']; rs, re_ = B['road']; ds, de = B['dig']; ws, we = B['wall']
cs_, ce = B['canal']; dms, dme = B['dome']; ss, se = B['stairs']; fs, fe = B['final']; ts, te = B['cta']

# camels walk in during hook/road, stop near center-left
for i, c in enumerate(camels):
    x0 = c.location.x
    ease(c, 'location', 0, [(F(0), x0 + 4), (F(re_), x0 + 22), (F(fs), x0 + 22), (F(END), x0 + 30)])
    for fr in range(1, F(END), 8):
        c.location.z = 0.0; c.keyframe_insert('location', index=2, frame=fr)
        c.location.z = 0.07; c.keyframe_insert('location', index=2, frame=fr + 4)

# dig: plug shrinks downward
ease(plug, 'scale', 2, [(F(ds + 0.3), 1.0), (F(de), 0.001)])
plug.keyframe_insert('hide_render', frame=1)
plug.hide_render = True; plug.keyframe_insert('hide_render', frame=F(de) + 1)

# walls rise course by course
floor_t = ws + 0.2
appear(floor, floor_t)
span = (we - ws) * 0.62
for k, c in enumerate(wall_courses):
    drop_in(c, ws + 0.3 + span * k / n_courses, h=1.8, dur=0.35)
# lining "plaster" wipe up
grow(lining, 2, ws + 0.3 + span + 0.2, we - 0.1)

# canal: tunnel opens, then water flows in, then pit fills
ease(tplug, 'scale', 0, [(F(cs_), 1.0), (F(cs_ + 1.6), 0.001)])
tplug.keyframe_insert('hide_render', frame=1); tplug.hide_render = True; tplug.keyframe_insert('hide_render', frame=F(cs_ + 1.6) + 1)
grow(twater, 0, cs_ + 1.4, cs_ + 2.4)
grow(water, 2, cs_ + 2.2, ce + 0.8)

# dome builds during dome beat (after "Lekin quyosh..." clause ~ 40% in)
d0 = dms + (dme - dms) * 0.32; d1 = dme - 0.8
for k, c in enumerate(dome):
    drop_in(c, d0 + (d1 - d0) * k / len(dome), h=2.0, dur=0.4)

# stairs top -> down
for k, s in enumerate(stairs):
    drop_in(s, ss + 0.1 + (se - ss + 0.3) * k / n_st, h=1.0, dur=0.25)
for o in portal: drop_in(o, ss, h=2.5, dur=0.5)

# final: front half closes
groundF.location.z = 0
appear(groundF, fs)
ease(groundF, 'location', 2, [(F(fs), -45.0), (F(fs + 1.6), 0.0)])
appear(wallF, fs + 1.2)
for k, c in enumerate(domeF):
    drop_in(c, fs + 1.6 + 1.6 * k / len(domeF), h=2.5, dur=0.35)

# ---------------- world / light ----------------
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
N = w.node_tree.nodes; L = w.node_tree.links
bg = N['Background']; env = N.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(T + 'sky.hdr')
L.new(env.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 0.7
# camera sees gradient instead of HDRI
lp = N.new('ShaderNodeLightPath'); grad_bg = N.new('ShaderNodeBackground')
tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Window'], sep.inputs[0])
ramp = N.new('ShaderNodeValToRGB'); L.new(sep.outputs['Y'], ramp.inputs['Fac'])
ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (0.98, 0.78, 0.52, 1)
ramp.color_ramp.elements[1].position = 1.0; ramp.color_ramp.elements[1].color = (0.18, 0.45, 0.9, 1)
L.new(ramp.outputs['Color'], grad_bg.inputs['Color'])
mixw = N.new('ShaderNodeMixShader'); L.new(lp.outputs['Is Camera Ray'], mixw.inputs[0])
L.new(bg.outputs[0], mixw.inputs[1]); L.new(grad_bg.outputs[0], mixw.inputs[2])
L.new(mixw.outputs[0], N['World Output'].inputs['Surface'])

bpy.ops.object.light_add(type='SUN', rotation=(math.radians(40), math.radians(8), math.radians(-35)))
sun = bpy.context.object; sun.data.energy = 5.0; sun.data.color = (1.0, 0.9, 0.76); sun.data.angle = math.radians(2.5)

# ---------------- camera ----------------
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam
cam.data.lens = 38; cam.data.clip_end = 600
tgt = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tgt)
tr = cam.constraints.new('TRACK_TO'); tr.target = tgt
shots = [
    (0.0,  (-24, -48, 24), (0, 6, -3)),
    (he - 0.6, (-20, -42, 19), (0, 6, -3)),
    (rs + 0.4, (-16, -46, 26), (-2, 11, 0)),
    (re_, (-12, -44, 22), (0, 9, 0)),
    (ds + 0.3, (-12, -34, 10), (0, 2, -6)),
    (we, (-8, -30, 5), (0, 2, -6.5)),
    (cs_ + 0.4, (4, -30, -3), (5, 2, -9)),
    (ce, (0, -32, -1), (3, 2, -7)),
    (dms + 0.6, (-10, -38, 13), (0, 3, 0)),
    (dme - 0.2, (-12, -36, 15), (0, 3, 1.5)),
    (ss + 0.2, (-14, -24, 2), (-3, 3, -3)),
    (se, (-13, -25, 3), (-3, 3, -3.5)),
    (fs + 0.6, (-26, -44, 24), (0, 2, 1)),
    (fe, (-40, -30, 20), (0, 2, 2)),
    (END, (-42, -26, 20), (0, 2, 2)),
]
for t, cp, tp in shots:
    cam.location = cp; cam.keyframe_insert('location', frame=F(t))
    tgt.location = tp; tgt.keyframe_insert('location', frame=F(t))

# smooth all f-curves
for o in bpy.data.objects:
    if o.animation_data and o.animation_data.action:
        try:
            for fc in o.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    if fc.data_path == 'hide_render': kp.interpolation = 'CONSTANT'
        except AttributeError:
            pass
# Blender 5 layered actions: set constant interpolation for hide_render via channelbags
for act in bpy.data.actions:
    try:
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        if fc.data_path == 'hide_render':
                            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
    except AttributeError:
        pass

# ---------------- render settings ----------------
r = sc.render
r.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get('SAMPLES', 20)); sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4; sc.cycles.transmission_bounces = 4; sc.cycles.diffuse_bounces = 2
sc.cycles.use_adaptive_sampling = True
r.resolution_x = 720; r.resolution_y = 1280; r.resolution_percentage = 100
r.use_persistent_data = True
try:
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'Medium High Contrast'
except Exception:
    try: sc.view_settings.look = 'Punchy'
    except Exception: pass
sc.view_settings.exposure = -0.35
r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 93
bpy.ops.wm.save_as_mainfile(filepath=D + 'sardoba.blend')
print('FRAMES', sc.frame_start, sc.frame_end)
