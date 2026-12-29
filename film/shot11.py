"""Shot 11: vapour rolls off a frozen rocket, ice breaks loose, and it climbs past us until its engines burn the picture white.
blender -b -P shot11.py -- out.blend    (env SMOKE, CLOUDS)"""
import bpy, sys, os, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Quaternion
import space, clouds, blast, look, costume, savanna
from caveman_look import link, Nodes, material
from savanna import mesh, hazed
from throw_motion import key
out = sys.argv[sys.argv.index('--') + 1]; t0 = time.time(); sc = bpy.context.scene; sc.render.fps = 24
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
SMOKE, C = os.environ['SMOKE'], os.environ['CLOUDS']; LAST = 112; GO = 26; ACC = 8.6; EYE = 27.; savanna.SUN_AZ, savanna.SUN_EL = -48., 13.; savanna.HAZE[:] = [(.42, .50, .62), (1.1, .78, .50), .8]
clouds.sky(-48., 13., up=(.030, .095, .30), low=(.40, .52, .72), glow=(1.3, .84, .50), sun=6., col=(1, .80, .58)); S = lambda a, b, x: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(min(1, max(0, (x - a) / (b - a)))); lerp = lambda a, b, u: a + (b - a) * u
rise = lambda t: .5 * ACC * (max(0, t - GO) / 24) ** 2
m, N = material('PadGround'); P = N.n('ShaderNodeNewGeometry').outputs['Position']; n = N.n('ShaderNodeTexNoise', Vector=P, Scale=.004, Detail=9).outputs[0]; N.n('ShaderNodeOutputMaterial', Surface=hazed(N, N.n('ShaderNodeBsdfDiffuse', Color=N.mix(N.ramp(n, .46, .52), (.050, .085, .10), (.17, .16, .11))), 5000.)); link('Land', mesh('Land', [(-30000, -30000, -9), (30000, -30000, -9), (30000, 30000, -9), (-30000, 30000, -9)], [(0, 1, 2, 3)], m))
root = bpy.data.objects.new('Rocket', None); sc.collection.objects.link(root); parts = space.moon_rocket()
for o in parts: o.parent = root
arms = space.launch_tower()
for i, a in enumerate(arms):
    for t in range(0, LAST + 2): a.rotation_euler[2] = math.radians(-104) * S(8 + 2 * i, 40 + 2 * i, t); a.keyframe_insert('rotation_euler', index=2, frame=t)
# fire
from siege import merge
import astronaut as A
fire = space.m_plume('EngineFire', (1., .78, .42), (1., .36, .07), 5., 92.); L = np.linspace(0, 92, 60); F = []
for k in range(5): a = k * math.pi / 2 + math.pi / 4; x, y = (0, 0) if k == 4 else (3.75 * math.cos(a), 3.75 * math.sin(a)); F.append((*A.tube([(x * (1 - .35 * min(1, l / 40)), y * (1 - .35 * min(1, l / 40)), -4.7 - l) for l in L], [1.62 + 2.6 * (l / 92) ** .7 + .22 * math.sin(l * .9 + k) for l in L], 40, False, up=(1, 0, 0)), 0))
fo = link('Fire', merge('Fire', F, [fire])); fo.parent = root; fo.visible_shadow = False
for t in range(0, LAST + 2):
    root.location = (.05 * math.sin(t * 1.9) * S(16, 26, t) * .4, 0, rise(t)); root.keyframe_insert('location', frame=t); g = S(12, 24, t); fo.scale = (1, 1, .02 + g * (1 + .03 * math.sin(t * 2.3))); fo.keyframe_insert('scale', frame=t)
for x, y, z, p, s in ((0, 0, -12, 5.2e5, 4.), (0, 0, -34, 6.5e5, 8.)):
    l = bpy.data.lights.new('FireLight', 'POINT'); l.color = (1, .48, .17); l.shadow_soft_size = s; o = link('FireLight', l); o.parent = root; o.location = (x, y, z)
    for t in range(0, LAST + 2): l.energy = p * S(12, 26, t) * (1 + .10 * math.sin(t * 2.7) + .06 * math.sin(t * 4.1)); l.keyframe_insert('energy', frame=t)
# ice from the cold tanks, shaken loose at ignition
def born(r):
    a = r.uniform(-math.pi, .3) if r.random() < .85 else r.random() * 6.283; hi = r.random() < .35; z = r.uniform(49, 61) if hi else r.uniform(24, 38); t = 12 + 60 * r.random() ** 1.6; e = .5; v = max(0, t - GO) / 24 * ACC * .8; q = 5.12 + r.uniform(0, .25); return t, (math.cos(a) * q, math.sin(a) * q, z + rise(t)), (math.cos(a) * r.uniform(.3, 2.2), math.sin(a) * r.uniform(.3, 2.2), v)
ice, sh = space.flakes(1500, born, LAST); costume.store(ice, sh)
# vapour spilling down the cold skin, and the cloud that boils up from the pad
r = np.random.default_rng(6); vap = blast.material_('Vapour', .75, (.95, .97, 1.), far=True, fill=(.72, .80, .95, .22)); boil = blast.material_('Boil', 5.0, (.95, .93, .90), far=True, fill=(1., .72, .46, .30)); white = blast.material_('Flood', 6., (1, .97, .92), far=True, fill=(1., .86, .66, 1.1))
start = blast.material_('Start', 5., (.97, .98, 1.), far=True, fill=(.95, .95, .96, .8)); cam_at = Vector((-8.2, -10.2, EYE))
for i in range(6): a = r.uniform(-2.9, -.7); z = r.uniform(26, 58) if i > 1 else r.uniform(28, 34); blast.puff(SMOKE, (5.2 * math.cos(a), 5.2 * math.sin(a), z), (math.cos(a) * .5, math.sin(a) * .5, -.9), -20 + 7 * i, r.uniform(.5, .9), vap, float(r.random() * 6.28), 0, 1.)
for dx, dy, dz, s, off in ((.4, 1.4, -.8, .5, 30), (-.8, 2.6, .5, .6, 34), (1.8, 3.6, -.6, .6, 30), (.2, 4.8, 1.4, .7, 34)): blast.puff(SMOKE, cam_at + Vector((dx, dy, dz - 2.2)), (.25, -.1, 1), 1, s, start, float(r.random() * 6.28), off, .6)
for i in range(16): a = i * .3927 + r.normal(0, .1); d = r.uniform(9, 24); blast.puff(SMOKE, (d * math.cos(a) + 5, d * math.sin(a) + 9, -9), (math.cos(a) * .6, math.sin(a) * .6, 1.), 13 + int(r.integers(0, 14)) + (i % 4) * 9, r.uniform(2.6, 3.9), boil, float(r.random() * 6.28), 0, 3.)
for i, (dx, dy, dz, s) in enumerate(((3., 4.5, -9, 3.4), (-2.5, 3.5, -10, 3.4), (1., 7., -13, 4.2), (5.5, 8., -9, 3.6), (0, 1.5, -11, 3.0))): blast.puff(SMOKE, cam_at + Vector((dx, dy, dz)), (.05, .1, 1), 92 + 2 * i, s, white, float(r.random() * 6.28), 18, 2.)
blast.fade(white, [(93, 0.), (99, 1.)]); blast.fade(start, [(0, 1.), (5, .8), (20, 0.)]); blast.fade(vap, [(0, 1.), (10, .8), (34, .32), (70, .12)]); blast.volumes(4., 160, 1)
cam = look.camera(20, 8.); cam.data.clip_end = 60000
for t in range(0, LAST + 2):
    u = S(18, 92, t); sh_ = (.02 + .10 * S(14, 30, t) + .10 * S(76, 96, t)); pos = cam_at + Vector((.8 * u, -.8 * u, .6 * u)) + look.hand_held(t, .02, 8) + Vector((math.sin(t * 2.9), math.sin(t * 3.7 + 1), math.sin(t * 3.1 + 2))) * sh_ * .28; top = Vector((1.2, 0, lerp(66, EYE + 2.5, u))); w = (top - pos).normalized(); look.aim(cam, pos, w, t, roll=-6 + 5 * u + .5 * math.sin(t * 2.2) * sh_ * 5); d = lerp(26, 13, u); cam.data.dof.focus_distance = d; cam.data.dof.keyframe_insert('focus_distance', frame=t)
look.setup(exposure=.0); sc.cycles.max_bounces = 5; sc.frame_start, sc.frame_end = 1, LAST; sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('BUILT', LAST, 'frames', round(time.time() - t0, 1), 's', round(os.path.getsize(out) / 1e6), 'MB')
