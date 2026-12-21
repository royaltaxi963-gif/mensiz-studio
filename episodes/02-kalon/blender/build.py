import bpy, bmesh, math, json, sys, os, random
from mathutils import Vector

D = '/tmp/claude-0/s/004658077913/scratchpad/kalon/'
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
def ease(o, path, idx, kfs):
    for fr, val in kfs:
        if idx is None: setattr(o, path, val); o.keyframe_insert(path, frame=fr)
        else: getattr(o, path)[idx] = val; o.keyframe_insert(path, index=idx, frame=fr)

def vis(o, keys):
    for t, v in keys:
        o.hide_render = not v; o.keyframe_insert('hide_render', frame=(1 if t <= 0 else F(t)))

M_BRICK2 = tex_mat('brick2', 'brown_brick_02', 0.38, bump=1.1, tint=(1.12, 0.98, 0.82))
M_STONE = tex_mat('stone', 'castle_brick_07', 0.3, bump=1.0, tint=(0.85, 0.8, 0.72))
M_TURQ = flat('turq', (0.03, 0.5, 0.55), 0.25)
M_HOUSE = tex_mat('house', 'clay_plaster', 0.3, tint=(1.2, 1.05, 0.85))

hs, he = B['hook']; fos, foe = B['found']; dps, dpe = B['deep']; rs, re_ = B['rise']
ms, me = B['mortar']; ss, se = B['stairs']; fs, fe = B['final']; ts, te = B['cta']
C = (he + fos) / 2           # cut from finished tower to construction
SLIDE = 5.6                  # "Siri" -> front half slides away
FRONT_DX = -34.0

# ---------------- dimensions ----------------
FR = 5.6; FD = 10.0          # foundation radius/depth
H_SHAFT = 40.0
def r_out(z): return 4.6 + (3.1 - 4.6) * z / H_SHAFT
WALL = 1.1; CORE = 0.7
GX0, GX1, GY1, GZ0 = -26.0, 26.0, 40.0, -14.0

ground = box('ground', GX0, GX1, 0.0, GY1, GZ0, 0.0, M_GROUND, origin=(0, 0, 0))
boolean_diff(ground, ring('cut', 0, FR + 0.03, -FD - 0.5, 0, FR + 0.03, 3, M_DARK, a0=-0.2, a1=math.pi + 0.2, origin=(0, 0, 0)))
groundF = box('groundF', GX0, GX1, -28.0, 0.0, GZ0, 0.0, M_GROUND, origin=(0, 0, 0))
boolean_diff(groundF, ring('cutF', 0, FR + 0.03, -FD - 0.5, 0, FR + 0.03, 3, M_DARK, a0=math.pi - 0.2, a1=2 * math.pi + 0.2, origin=(0, 0, 0)))
plug = ring('plug', 0, FR + 0.02, -FD - 0.02, 0, FR + 0.02, 0.0, M_GROUND, origin=(0, 0, -FD - 0.02))

# town: low mud houses with small domes behind
for i in range(22):
    x, y = random.uniform(GX0 + 2, GX1 - 2), random.uniform(12, GY1 - 3)
    if abs(x) < 7 and y < 16: continue
    w, d, h = random.uniform(2.5, 5), random.uniform(2.5, 5), random.uniform(2.2, 4.2)
    box('house%d' % i, x - w / 2, x + w / 2, y - d / 2, y + d / 2, 0, h, M_HOUSE)
    if random.random() < 0.45:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=min(w, d) * 0.38, location=(x, y, h))
        o = bpy.context.object; o.scale.z = 0.8; o.data.materials.append(M_HOUSE); bpy.ops.object.shade_smooth()
for i in range(6):
    x, y = random.choice([-1, 1]) * random.uniform(9, 22), random.uniform(3, 10)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, location=(x, y, 0))
    dn = bpy.context.object; dn.scale = (random.uniform(3, 5), random.uniform(1.5, 2.5), random.uniform(0.4, 0.8)); dn.data.materials.append(M_SAND); bpy.ops.object.shade_smooth()

# ---------------- tower pieces (back half a0..a1 = 0..pi, front = pi..2pi) ----------------
HALVES = [('', 0.0, math.pi), ('F', math.pi, 2 * math.pi)]
found = {h: [] for h, _, _ in HALVES}; bands = {h: [] for h, _, _ in HALVES}
steps = {h: [] for h, _, _ in HALVES}; top = {h: [] for h, _, _ in HALVES}
for h, a0, a1 in HALVES:
    for k in range(5):
        z0 = -FD + k * 2.0
        found[h].append(ring('found%s%d' % (h, k), 0, FR, z0, 0, FR, z0 + 2.0, M_STONE, a0, a1))
    NB = 16; bh = H_SHAFT / NB
    for k in range(NB):
        z0, z1 = k * bh, (k + 1) * bh
        mat = M_BRICK if k % 2 == 0 else M_BRICK2
        grp = [ring('band%s%02d' % (h, k), r_out(z0) - WALL, r_out(z0), z0, r_out(z1) - WALL, r_out(z1), z1, mat, a0, a1),
               ring('core%s%02d' % (h, k), 0, CORE, z0, 0, CORE, z1, M_BRICK2, a0, a1, seg=16)]
        if k == NB - 1:
            grp.append(ring('turq%s' % h, r_out(z0 + 1.0) + 0.0, r_out(z0 + 1.0) + 0.06, z0 + 1.0, r_out(z0 + 1.8), r_out(z0 + 1.8) + 0.06, z0 + 1.8, M_TURQ, a0, a1))
        bands[h].append(grp)
    # rotunda / lantern
    R0 = r_out(H_SHAFT)
    top[h].append(ring('rbase%s' % h, R0 - 1.0, R0 + 0.15, 40.0, R0 - 1.0, R0 + 0.15, 40.6, M_BRICK2, a0, a1))
    for p in range(8):
        a = a0 + (a1 - a0) * (p + 0.5) / 8
        top[h].append(ring('pil%s%d' % (h, p), R0 - 0.7, R0, 40.6, R0 - 0.7, R0, 43.0, M_BRICK, a - 0.13, a + 0.13, seg=3))
    top[h].append(ring('rtop%s' % h, R0 - 1.0, R0 + 0.1, 43.0, R0 - 1.0, R0 + 0.25, 43.8, M_BRICK2, a0, a1))
    top[h].append(ring('corn%s' % h, R0 - 1.4, R0 + 0.25, 43.8, R0 - 1.4, R0 + 0.75, 45.0, M_BRICK, a0, a1))
    top[h].append(ring('cap%s' % h, 0, R0 + 0.6, 45.0, 0, R0 + 0.1, 45.4, M_BRICK2, a0, a1))
    top[h].append(ring('lan%s' % h, 0, 1.3, 45.4, 0, 1.1, 46.6, M_BRICK, a0, a1, seg=24))
    top[h].append(ring('tip%s' % h, 0, 1.15, 46.6, 0, 0.05, 47.6, M_BRICK2, a0, a1, seg=24))
# rotunda floor inside
NST = 105; STEP_A = math.radians(14.0); STEP_H = H_SHAFT / NST
for k in range(NST):
    a = k * STEP_A + 0.3; z = k * STEP_H
    am = a % (2 * math.pi); h = '' if am < math.pi else 'F'
    ro = r_out(z) - WALL - 0.02
    steps[h].append((k, ring('st%03d' % k, CORE, ro, z, CORE, ro, z + STEP_H + 0.05, M_STONE, a, a + STEP_A, seg=3)))

FRONT = bpy.data.objects.new('FRONT', None); sc.collection.objects.link(FRONT)
front_objs = [groundF] + found['F'] + [o for g in bands['F'] for o in g] + top['F'] + [o for _, o in steps['F']]
back_build = found[''] + [o for g in bands[''] for o in g] + top[''] + [o for _, o in steps['']]
for o in front_objs: o.parent = FRONT

# ---------------- timeline ----------------
# hook: complete tower; front half slides away at "Siri"; cut at C
ease(FRONT, 'location', 0, [(F(SLIDE), 0.0), (F(SLIDE + 0.9), FRONT_DX), (F(fs + 0.2), FRONT_DX), (F(fs + 1.6), 0.0)])
for o in front_objs: vis(o, [(0, True), (C, False), (fs + 0.2, True)])
vis(plug, [(0, False), (C, True), (dps, False)])
ease(plug, 'scale', 2, [(F(C), 1.0), (F(fos + 0.4), 1.0), (F(fos + 2.0), 0.001)])

def build(o, t, hgt=2.5, dur=0.4):
    z = o.location.z
    vis(o, [(0, True), (C, False), (t, True)])
    ease(o, 'location', 2, [(1, z), (F(C) - 1, z), (F(t), z + hgt), (F(t + dur), z)])
    ease(o, 'scale', 2, [(1, 1.0), (F(C) - 1, 1.0), (F(t), 0.2), (F(t + dur), 1.0)])

for k, o in enumerate(found['']): build(o, fos + 2.2 + k * 0.45, hgt=3.0)
t0, t1 = rs + 0.2, re_ - 0.3
for k, g in enumerate(bands['']):
    t = t0 + (t1 - t0) * k / len(bands[''])
    for o in g: build(o, t, hgt=3.0, dur=0.35)
for k, o in steps['']:
    build(o, t0 + (t1 - t0) * (k * STEP_H) / H_SHAFT + 0.1, hgt=1.0, dur=0.25)
for k, o in enumerate(top['']): build(o, ms + 0.1 + k * 0.17, hgt=2.5, dur=0.3)

# sun time-lapse for "ikki yil kutgan"
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(40), math.radians(8), math.radians(-35)))
sun = bpy.context.object; sun.data.energy = 5.0; sun.data.color = (1.0, 0.9, 0.76); sun.data.angle = math.radians(2.5)
ease(sun, 'rotation_euler', 2, [(F(10.3), math.radians(-35)), (F(13.4), math.radians(-35 + 720))])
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

camels = [camel('camel%d' % i, 0, 0) for i in range(5)]
for i, c in enumerate(camels):
    c.parent = None; y = -9.0 - (i % 2) * 0.7
    ease(c, 'location', 0, [(F(fs), -30 - i * 3.4), (F(END), -10 - i * 3.4)])
    c.location.y = y; c.keyframe_insert('location', index=1, frame=1)
    vis(c, [(0, False), (fs + 1.4, True)])
    for fr in range(F(fs), F(END), 8):
        c.location.z = 0.0; c.keyframe_insert('location', index=2, frame=fr)
        c.location.z = 0.07; c.keyframe_insert('location', index=2, frame=fr + 4)
    for p in c.children: vis(p, [(0, False), (fs + 1.4, True)])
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


# ---------------- camera ----------------
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam
cam.data.lens = 34; cam.data.clip_end = 800
tgt = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tgt)
tr = cam.constraints.new('TRACK_TO'); tr.target = tgt
shots = [
    (0.0, (5, -20, 1.5), (0, 0, 30)),
    (3.4, (12, -46, 12), (0, 0, 24)),
    (SLIDE + 1.0, (16, -64, 16), (0, 0, 16)),
    (C - 0.04, (17, -66, 16), (0, 0, 15)),
    (C, (-14, -40, 8), (0, 4, -4)),
    (foe, (-12, -32, 3), (0, 3, -5)),
    (dpe, (-5, -24, -6), (0, 3, -8)),
    (rs + 0.5, (-14, -44, 8), (0, 3, 6)),
    (re_, (-20, -72, 26), (0, 3, 21)),
    (ms + 2.3, (-17, -66, 30), (0, 3, 27)),
    (ms + 3.2, (5, -26, 15), (1, 2, 14)),
    (me, (5, -25, 16), (1, 2, 15)),
    (ss + 0.2, (3, -26, 5), (0, 2, 8)),
    (se, (3, -27, 33), (0, 2, 37)),
    (fs + 0.5, (12, -64, 26), (0, 0, 22)),
    (fe, (28, -76, 16), (0, 0, 21)),
    (END, (31, -78, 15), (0, 0, 21)),
]
for t, cp, tp in shots:
    cam.location = cp; cam.keyframe_insert('location', frame=F(t))
    tgt.location = tp; tgt.keyframe_insert('location', frame=F(t))
# quake shake on "silkinishga" (camera only - tower stays)
q0 = 27.1
base = None
for i in range(10):
    fr = F(q0) + i * 2
    cam.rotation_euler.y = 0
    ease(cam, 'location', 0, [(fr, 5 + (0.35 if i % 2 else -0.35) * (1 - i / 10))])

def fix_interp():
    for act in bpy.data.actions:
        fcs = []
        try:
            for layer in act.layers:
                for strip in layer.strips:
                    for cb in strip.channelbags: fcs += list(cb.fcurves)
        except AttributeError:
            fcs = list(act.fcurves)
        for fc in fcs:
            if fc.data_path == 'hide_render':
                for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
fix_interp()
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
bpy.ops.wm.save_as_mainfile(filepath=D + 'kalon.blend')
print('FRAMES', sc.frame_start, sc.frame_end)
