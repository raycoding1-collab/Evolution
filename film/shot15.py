"""Shot 15: the same face, three hundred thousand years on, behind glass. Eyes come up from the stone and find a small blue light.   blender -b caveman.blend -P shot15.py -- out.blend"""
import bpy, sys, os, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Quaternion, Euler
from mathutils.bvhtree import BVHTree
import throw_motion as tm, costume, look, moonworld, astronaut as A, caveman_look as CL
from caveman_look import Nodes, material, link, smooth
from savanna import direction, mesh
out = sys.argv[sys.argv.index('--') + 1]; t0 = time.time(); sc = bpy.context.scene; sc.render.fps = 24; END = 96
h, rig = bpy.data.objects['Caveman'], bpy.data.objects['Caveman.rig']; rig.animation_data_clear(); rig.data.pose_position = 'POSE'
for o in list(bpy.data.objects):
    if o.type == 'CURVES' and o.name in ('Hair', 'BabyHair', 'Beard', 'BodyHair'): bpy.data.objects.remove(o)
heavy = [o for o in bpy.data.objects if o.type == 'CURVES']
for o in heavy: o.hide_viewport = True
h.modifiers['fine'].show_viewport = False
for n in bpy.data.materials['Skin'].node_tree.nodes:                             # washed
    if n.type == 'TEX_IMAGE' and 'head_' in n.image.filepath: im = bpy.data.images.load(os.path.join(os.environ['MAPS_CLEAN'], os.path.basename(n.image.filepath.replace('\\', '/')))); im.colorspace_settings.name = n.image.colorspace_settings.name; n.image = im
# suit and helmet on the same body; the garment settles, then holds still
for b in rig.pose.bones: b.matrix_basis.identity(); b.rotation_mode = 'QUATERNION'


def turn(bone, e, t):
    m = rig.data.bones[bone].matrix_local.to_quaternion(); q = Euler([math.radians(v) for v in e], 'XYZ').to_quaternion(); pb = rig.pose.bones[bone]; pb.rotation_quaternion = m.inverted() @ q @ m; pb.keyframe_insert('rotation_quaternion', frame=t)


for s, a in (('l', 38), ('r', -38)):
    turn(f'upperarm_{s}', (0, 0, 0), -45); turn(f'upperarm_{s}', (0, a, 0), -20); turn(f'upperarm_{s}', (0, a, 0), END + 1)
A.boots = A.gloves = lambda *a: None                                       # out of the picture
suit = A.build(h, rig); h.hide_render = False; sh = A.simulate(suit, h, rig, -45, 4, 1.); costume.store(suit, sh[-1:], 1); sb = suit.modifiers.new('fine', 'SUBSURF'); sb.levels = 0; sb.render_levels = 1
S = lambda a, b, t: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(min(1, max(0, (t - a) / (b - a)))); N_ = lambda t, k: sum(math.sin(t / 24 * w * 6.283 + k * 1.9) * a for w, a in ((.21, 1.), (.47, .55), (1.1, .18)))
for t in range(-1, END + 2):
    up = S(22, 54, t); set_ = S(66, 84, t); turn('neck_01', (4 - 10 * up + .3 * N_(t, 1) + 1.5 * set_, .5 * N_(t, 2), 5 * up), t); turn('head', (6 - 14 * up + .4 * N_(t, 3) + 2. * set_, 1.5 - 2.5 * up + .4 * N_(t, 4), -4 + 13 * up + .5 * N_(t, 5)), t)
DOT = direction(*moonworld.DOT); down = Vector((.05, -1, -.50)).normalized(); rng = np.random.default_rng(14); jit = Vector((0, 0, 0)); hold = 0


def gaze(t):
    global jit, hold
    if t >= hold: jit = Vector(rng.normal(0, .012, 3)); hold = t + int(rng.integers(9, 26))
    return (down.lerp(DOT, .42 * S(16, 22, t) + .58 * S(23, 50, t)) + jit * (1 if t < 66 else .4)).normalized()


tm.look_at(rig, gaze, list(range(1, END + 1))); bl = [(1, 0), (14, 0), (16, 1.), (17, 1.), (21, 0), (70, 0), (72, .95), (73, .95), (76, 0), (END, 0)]; LR = ('left', 'right')
tm.express(h, {**{f'eye-{s}-closure': [(1, .20), (16, .24)] + [(t, max(v, 0.)) for t, v in bl[1:]] for s in LR}, **{f'eye-{s}-opened-up': [(20, 0), (32, .45), (64, .38), (84, .15)] for s in LR}, **{f'eyebrows-{s}-inner-up': [(20, .05), (42, .55), (66, .45), (84, .25)] for s in LR}, **{f'eyebrows-{s}-down': [(1, .25), (24, .20), (42, 0), (68, .05), (86, .35), (END, .35)] for s in LR}, 'mouth-compression': [(1, .15), (24, .05), (70, 0), (END, 0)], 'mouth-open': [(28, 0), (44, .10), (68, .07), (84, .0)], 'mouth-retraction': [(60, 0), (88, .42), (END, .45)], 'nose-left-dilatation': [(66, 0), (80, .5), (END, .2)], 'nose-right-dilatation': [(66, 0), (80, .5), (END, .2)]})
rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
# a cloth cap with ear cups and a small microphone. Its shape is the head's own, pressed smooth
rest = np.zeros(len(h.data.vertices) * 3, np.float32); h.data.attributes['rest'].data.foreach_get('vector', rest); rest = rest.reshape(-1, 3).astype(float); hd = rest[:, 2] > 1.44; tr = [tuple(p.vertices) for p in h.data.polygons]; bvh = BVHTree.FromPolygons([tuple(p) for p in rest], [q for q in tr if all(hd[i] for i in q)]); C = Vector((0, -.045, 1.628)); nu, nv = 512, 300; ph = np.arange(nu) / nu * 2 * math.pi - math.pi; th = np.linspace(.02, math.pi * .80, nv); rad = np.zeros((nv, nu))
D = lambda t, p: Vector((math.sin(t) * math.sin(p), -math.sin(t) * math.cos(p), math.cos(t)))
for i, t in enumerate(th):
    for j, p in enumerate(ph): d = D(t, p); hit = bvh.ray_cast(C + d * .4, -d, .4)[0]; rad[i, j] = (hit - C).length if hit else np.nan
rad = np.where(np.isnan(rad), np.nanmedian(rad), rad); big = rad.copy()
for _ in range(6): big = np.maximum.reduce([big] + [np.roll(big, k, 1) for k in (-1, 1)] + [np.vstack([big[:1], big[:-1]]), np.vstack([big[1:], big[-1:]])])
for _ in range(240): big = (np.roll(big, 1, 1) + np.roll(big, -1, 1) + np.vstack([big[:1], big[:-1]]) + np.vstack([big[1:], big[-1:]]) + 2 * big) / 6
g = 1.; el = math.pi / 2 - th; TH, PH = np.meshgrid(th, ph, indexing='ij'); X = big * np.sin(TH) * np.sin(PH); Zc = C.z + big * np.cos(TH); Yc = C.y - big * np.sin(TH) * np.cos(PH); hole = lambda x, z: (np.abs(x) / .0660) ** 2.8 + (np.abs(z - 1.622) / np.where(z > 1.622, .076, .100)) ** 2.8; q = np.where((Yc < -.035), hole(X, Zc), 9.); hug = smooth(1.0, 2.1, q); r_ = np.maximum(rad + .0016, big * hug + rad * (1 - hug)) + .0016 + .0028 * hug; wr = np.random.default_rng(2)
crease = .0011 * np.sin(PH * 9 + 2 * np.sin(TH * 5)) * np.sin(TH * 11 + np.sin(PH * 4)); seam = -.0016 * (np.exp(-(X / .0025) ** 2) * (Zc > 1.68) + np.exp(-((np.abs(X) - .043) / .0022) ** 2) * (Zc > 1.66)); r2 = r_ + crease + seam; V = np.stack([C.x + r2 * np.sin(TH) * np.sin(PH), C.y - r2 * np.sin(TH) * np.cos(PH), C.z + r2 * np.cos(TH)], -1); F = []; I = np.arange(nu * nv).reshape(nv, nu); W = q.copy()
for i in range(nv - 1):
    for j in range(nu):
        f = (I[i, j], I[i + 1, j], I[i + 1, (j + 1) % nu], I[i, (j + 1) % nu])
        if min(W.flat[k] for k in f) >= 1.: F.append(tuple(int(k) for k in f)[::-1])
V = V.reshape(-1, 3)
used = sorted({k for f in F for k in f}); mp = {k: i for i, k in enumerate(used)}
mt, N = material('CapCloth'); P = N.n('ShaderNodeTexCoord').outputs['Object']; wv = N.math('ADD', N.n('ShaderNodeTexWave', dict(bands_direction='X'), Vector=P, Scale=520., Distortion=1.).outputs[1], N.n('ShaderNodeTexWave', dict(bands_direction='Z'), Vector=P, Scale=520., Distortion=1.).outputs[1]); n1 = N.n('ShaderNodeTexNoise', Vector=P, Scale=40, Detail=8, Roughness=.65).outputs[0]; sx = N.math('ABSOLUTE', N.n('ShaderNodeSeparateXYZ', Vector=P).outputs[0]); dark = N.ramp(sx, .0425, .0440); N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeBsdfPrincipled', Base_Color=N.mix(dark, N.mix(n1, (.56, .55, .53), (.68, .67, .65)), N.mix(n1, (.020, .021, .025), (.045, .046, .052))), Roughness=.9, Sheen_Weight=.35, Normal=N.n('ShaderNodeBump', Height=N.math('ADD', wv, N.math('MULTIPLY', n1, 2.)), Strength=.35, Distance=.0004)))
cap = link('Cap', mesh('Cap', V[used], [tuple(mp[k] for k in f) for f in F], mt)); so = cap.modifiers.new('t', 'SOLIDIFY'); so.thickness = .0026; so.offset = -1; cap.modifiers.new('fine', 'SUBSURF').render_levels = 1; A.to_bone(cap, rig, 'head')
pipe = []                                                                          # a sewn edge round the opening
for a in np.linspace(0, 2 * math.pi, 161)[:-1]:
    c_, s_ = math.cos(a), math.sin(a); hz_ = .076 if s_ > 0 else .100; k = ((abs(c_) / .0660) ** 2.8 + (abs(s_) / hz_) ** 2.8) ** (-1 / 2.8); x, z = c_ * k, 1.622 + s_ * k; t_ = bvh.ray_cast(Vector((x, -.4, z)), Vector((0, 1, 0)), .8)[0]; pipe.append((x, (t_.y if t_ else -.05) - .0022, z))
pipe = np.array(pipe); y = pipe[:, 1]
for _ in range(10): y = (np.roll(y, 1) + 2 * y + np.roll(y, -1)) / 4
pipe[:, 1] = np.minimum(y, pipe[:, 1] + .002); pm = material('CapEdge')[0]; pn = Nodes(pm.node_tree); pn.n('ShaderNodeOutputMaterial', Surface=pn.n('ShaderNodeBsdfPrincipled', Base_Color=(.030, .031, .036, 1), Roughness=.8)); A.to_bone(A.obj('CapEdge', *A.tube(np.concatenate([pipe, pipe[:2]]), [.0026] * 162, 12, False), pm), rig, 'head')
M = A.MAT; P_ = lambda nm, vf, mat: A.to_bone(A.obj(nm, *vf, mat), rig, 'head')
for sx in (-1, 1): P_('EarCup', A.lathe([(0, 0), (.030, 0), (.033, .004), (.033, .012), (.028, .018), (.012, .020), (0, .020)], np.array([sx * .0815, -.030, 1.612]), (sx, 0, 0), 48), M['dark'])
t = np.linspace(0, 1, 40)[:, None]; b0, b1, b2, b3 = (np.array(v) for v in ((-.090, -.045, 1.600), (-.090, -.105, 1.575), (-.062, -.150, 1.556), (-.026, -.166, 1.553))); bm_ = (1 - t) ** 3 * b0 + 3 * (1 - t) ** 2 * t * b1 + 3 * (1 - t) * t * t * b2 + t ** 3 * b3; P_('Boom', A.tube(bm_, [.0016] * 40, 12), M['dark']); P_('Mic', A.tube([b3 + (b3 - bm_[-4]) * k for k in np.linspace(-.5, 1.6, 7)], [.002, .0042, .005, .005, .005, .0042, .002], 20), M['dark'])
rig.data.pose_position = 'POSE'; bpy.context.view_layer.update()
# gold glass one can see into, once there is light behind it; a breath on it
m, N = material('ClearVisor'); P = N.n('ShaderNodeTexCoord').outputs['Object']; n = N.n('ShaderNodeTexNoise', Vector=P, Scale=30, Detail=8, Roughness=.7).outputs[0]; bk = N.n('ShaderNodeNewGeometry').outputs['Backfacing']; B = N.n('ShaderNodeValue').outputs[0]
for t in range(0, END + 2): e = (t / 24 + .55) % 3.4; B.default_value = .85 * smooth(.0, .9, e) * (1 - smooth(1.1, 3.1, e)); B.keyframe_insert('default_value', frame=t)
fre = N.n('ShaderNodeFresnel', IOR=1.5); gold = N.n('ShaderNodeBsdfGlossy', Color=(1., .74, .38, 1), Roughness=N.math('ADD', .012, N.math('MULTIPLY', N.ramp(n, .55, .8), .05))); see = N.n('ShaderNodeBsdfTransparent', Color=N.mix(bk, (.96, .92, .83), (1, 1, 1))); x = N.n('ShaderNodeMixShader', i0=N.math('MULTIPLY', N.math('ADD', .13, N.math('MULTIPLY', fre, .9)), N.math('SUBTRACT', 1., bk)), i1=see, i2=gold); mouth = N.n('ShaderNodeVectorMath', dict(operation='DISTANCE'), i0=P, i1=(0, -.225, 1.545)).outputs['Value']; fog = N.math('MULTIPLY', N.math('MULTIPLY', N.ramp(N.math('ADD', mouth, N.math('MULTIPLY', N.math('SUBTRACT', n, .5), .05)), .070, .012), B), N.math('MULTIPLY', N.math('SUBTRACT', 1., bk), .30)); smear = N.math('MULTIPLY', N.ramp(n, .60, .85), .016)
N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeMixShader', i0=N.math('ADD', fog, smear), i1=x, i2=N.n('ShaderNodeAddShader', i0=N.n('ShaderNodeBsdfDiffuse', Color=(.75, .78, .82, 1)), i1=N.n('ShaderNodeBsdfTranslucent', Color=(.75, .78, .82, 1))))); vz = bpy.data.objects['Visor']; vz.data.materials.clear(); vz.data.materials.append(m)
hc = Vector(rig.data.bones['head'].head_local) * 1.; hc = Vector((0, hc.y - .018, hc.z + .085)); helm = bpy.data.objects['Helmet']; helm.data.materials.clear(); hm, N = material('HelmetTwoSided'); N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeMixShader', i0=N.n('ShaderNodeNewGeometry').outputs['Backfacing'], i1=N.n('ShaderNodeBsdfPrincipled', Base_Color=(.62, .61, .59, 1), Roughness=.42), i2=N.n('ShaderNodeBsdfPrincipled', Base_Color=(.10, .10, .11, 1), Roughness=.8))); helm.data.materials.append(M['shell']); helm.data.materials.append(M['dark']); so = next(q for q in helm.modifiers if q.type == 'SOLIDIFY'); so.material_offset = 1
for o in bpy.data.objects:                                                         # the helmet sits a little lower on this taller head
    if o.name.split('.')[0] in ('Helmet', 'Visor', 'LampBox', 'Lamp', 'Pivot'): m4 = o.matrix_world.copy(); m4.translation.z -= .024; o.matrix_world = m4
# the lamps are off: ribbed glass over a mirror bowl, in a dark rim
m, N = material('LampGlass'); r = N.attr('lr').outputs['Fac']; ribs = N.math('ABSOLUTE', N.math('SINE', N.math('MULTIPLY', r, 25.))); bulb = N.ramp(r, .24, .20); c = N.mix(N.ramp(r, .25, .95), (.05, .055, .065), (.42, .44, .47)); c = N.mix(bulb, c, (.55, .47, .22)); N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Metallic=N.math('SUBTRACT', .92, bulb), Roughness=.16, Coat_Weight=1., Coat_Roughness=.02, Normal=N.n('ShaderNodeBump', Height=ribs, Strength=.75, Distance=.0012)))
for o in [o for o in bpy.data.objects if o.name.split('.')[0] == 'Lamp']:
    v = np.array([p.co for p in o.data.vertices]); c = np.r_[(v.min(0) + v.max(0)) / 2]; front = v[:, 1].min(); a = o.data.attributes.new('lr', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.hypot(v[:, 0] - c[0], v[:, 2] - c[2]).astype(np.float32) / .018); o.data.materials.clear(); o.data.materials.append(m)
    q = A.obj('LampRim', *A.lathe([(.0172, -.006), (.0172, .0062), (.0184, .0078), (.0200, .0078), (.0212, .0062), (.0212, -.006)], (c[0], front + .004, c[2]), (0, -1, 0), 48), M['dark']); q.parent, q.parent_type, q.parent_bone = o.parent, o.parent_type, o.parent_bone; q.matrix_parent_inverse = o.matrix_parent_inverse.copy(); q.matrix_basis = o.matrix_basis.copy()
for n in M['lamp'].node_tree.nodes:
    if n.type == 'EMISSION': n.inputs['Strength'].default_value *= .03
for x, z, w in ((-.075, .085, .20), (.075, .085, .15)): l = bpy.data.lights.new('HelmetLight', 'AREA'); l.energy = w; l.size = .035; l.color = (.88, .94, 1.); o = link('HelmetLight', l); o.location = hc + Vector((x, -.105, z)); o.rotation_euler = (Vector((0, -.12, 1.615)) - o.location).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; o.visible_glossy = z < 0
moonworld.GIANT = (176., 10.); land = moonworld.build([])
# home, seen only in mirrors: in the glass and in his eyes
bm2 = bpy.data.meshes.new('HomeGlint'); e = A.m_glow('HomeGlow', (.16, .42, 1.), 90.); bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=400 * math.tan(math.radians(1.0)), location=DOT * 400); o = bpy.context.object; o.name = 'HomeGlint'; o.data.materials.append(e); o.visible_camera = o.visible_diffuse = o.visible_transmission = o.visible_shadow = False
l = bpy.data.lights.new('Ground', 'AREA'); l.energy = 5.5; l.size = .9; l.color = (1., .94, .86); o = link('Ground', l); o.location = (.35, -1.9, 1.35); o.rotation_euler = (Vector((0, -.14, 1.63)) - o.location).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = o.visible_glossy = False           # sunlit ground in front of him
l = bpy.data.lights.new('Catch', 'AREA'); l.energy = 1.1; l.size = .22; l.color = (.80, .90, 1.); o = link('Catch', l); o.location = (.42, -1.45, 1.95); o.rotation_euler = (Vector((0, -.14, 1.63)) - o.location).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False
# where the glass would show him home: the point of the ball that mirrors that direction into the lens
m, N = material('HomeSpot'); r = N.n('ShaderNodeVectorMath', dict(operation='LENGTH'), i0=N.n('ShaderNodeTexCoord').outputs['Object']).outputs['Value']; core = N.ramp(r, .0024, .0017); halo = N.math('MULTIPLY', N.math('POWER', N.ramp(r, .020, .0), 3.), .10); N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeAddShader', i0=N.n('ShaderNodeBsdfTransparent'), i1=N.n('ShaderNodeEmission', Color=(.055, .24, 1., 1), Strength=N.math('MULTIPLY', N.math('ADD', core, halo), 3.4)))); m.cycles.emission_sampling = 'NONE'
bpy.ops.mesh.primitive_circle_add(vertices=48, radius=.020, fill_type='NGON'); spot = bpy.context.object; spot.name = 'HomeSpot'; spot.data.materials.append(m); spot.rotation_mode = 'QUATERNION'; spot.visible_diffuse = spot.visible_glossy = spot.visible_shadow = False; BALL = Vector(vz.matrix_world @ (sum((v.co for v in vz.data.vertices), Vector()) / len(vz.data.vertices))); BALL = Vector((0, hc.y, hc.z - .024)); AX = Vector((.158, .158 * 1.10, .158 * 1.08))
cam = look.camera(85, 2.8); W = rig.matrix_world
for t in range(1, END + 1):
    sc.frame_set(t); Mh = (W @ rig.pose.bones['head'].matrix) @ rig.data.bones['head'].matrix_local.inverted(); eye = (Mh @ Vector((.029, -.143, 1.629)) + Mh @ Vector((-.029, -.143, 1.629))) / 2; u = (t - 1) / (END - 1); u = u * u * (3 - 2 * u)
    if t == 1: f = eye.copy()
    f = f.lerp(eye, .10); az, D_ = math.radians(13 + 3 * u), 1.52 - .26 * u; pos = Vector((math.sin(az) * D_, -.12 - math.cos(az) * D_, 1.60)) + look.hand_held(t, .0022, 3); aim = Vector((f.x * .5 - .006, -.12, f.z - .016)); look.aim(cam, pos, (aim - pos).normalized(), t); n_ = ((pos - BALL).normalized() + direction(86, 46)).normalized();                                                        # moved from his forehead to the dark of the helmet
    k_ = 1 / math.sqrt(sum((n_[i] * AX[i]) ** 2 for i in range(3))); p_ = BALL + Vector([n_[i] * AX[i] ** 2 * k_ for i in range(3)]) + n_ * .0012; spot.location = p_; spot.rotation_quaternion = n_.to_track_quat('Z', 'Y'); spot.keyframe_insert('location', frame=t); spot.keyframe_insert('rotation_quaternion', frame=t); cam.data.dof.focus_distance = (eye + (pos - eye).normalized() * .003 - pos).dot((aim - pos).normalized()); cam.data.dof.keyframe_insert('focus_distance', frame=t)
look.setup(exposure=.45); sc.cycles.max_bounces = 8; sc.cycles.transparent_max_bounces = 16; sc.cycles.caustics_reflective = False; sc.cycles.sample_clamp_indirect = 8; sc.frame_start, sc.frame_end = 1, END
for o in heavy: o.hide_viewport = False
h.modifiers['fine'].show_viewport = True; sc.frame_set(1); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('BUILT', END, 'frames', round(time.time() - t0, 1), 's', round(os.path.getsize(out) / 1e6), 'MB')
