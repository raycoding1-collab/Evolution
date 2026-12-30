"""Shot 17: the stone alone, turning, going home. The title is added in the edit.   blender -b -P shot17.py -- out.blend"""
import bpy, sys, os, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Quaternion
import moonworld, stone, look, astronaut as A
from savanna import direction
from caveman_look import link
from throw_motion import key
out = sys.argv[sys.argv.index('--') + 1]; t0 = time.time(); sc = bpy.context.scene; sc.render.fps = 24
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
LAST = 250; S = lambda a, b, x: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(min(1, max(0, (x - a) / (b - a)))); moonworld.SUN = (141., 27.); moonworld.GIANT = (-120., 5.); moonworld.sky(1.25, 2.6); DOT = direction(*moonworld.DOT); ps = bpy.data.objects['PlanetShine'].data; ps.energy = .22; sun = bpy.data.objects['Sun'].data; sun.energy = 7.
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=5000 * math.tan(math.radians(.19)), location=DOT * 5000); o = bpy.context.object; o.name = 'Home'; o.data.materials.append(A.m_glow('Home', (.07, .30, 1.), 1.7)); o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); moonworld.home(o, 5000 * math.tan(math.radians(.19)), (DOT.cross(Vector((0, 0, 1))).normalized() * -.72 + Vector((0, 0, .42)) - DOT * .55).normalized()); bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=5000 * math.tan(math.radians(.028)), location=(DOT + Vector((.0125, .004, .0045))) * 5000); m = bpy.context.object; m.name = 'HomeMoon'; m.data.materials.append(A.m_glow('HomeMoon', (.9, .88, .84), 3.))
right = DOT.cross(Vector((0, 0, 1))).normalized(); up = right.cross(DOT); moonworld.deep_sky((up * .80 - right * .60 + DOT * .085).normalized(), 1., 1.); st = stone.make(); st.rotation_mode = 'QUATERNION'; ax = (right * .55 + up * .75 + DOT * .35).normalized()
D = lambda t: .150 + .115 * (t / 24) + .185 * max(0, t / 24 - 1.2) ** 2.25
def path(t): d = D(t); s = max(0, t) / 24; k = math.exp(-s * .55); return DOT * d + right * (-.115 * k + .030 * d * (1 - k)) + up * (-.020 * k - .012 * d * (1 - k))
for t in range(-1, LAST + 3): key(st, 'location', path(t), t); key(st, 'rotation_quaternion', Quaternion(ax, .9 + .62 * t / 24) @ Quaternion((0, 0, 1), .5), t)
for k in [k for f in st.animation_data.action.fcurves for k in f.keyframe_points]: k.interpolation = 'LINEAR'
cam = look.camera(50, 90.); cam.data.dof.aperture_blades = 0; cam.data.clip_start = .005; cam.data.clip_end = 60000
for t in range(0, LAST + 2):
    u = S(0, 150, t); d = (DOT + right * (.030 * (1 - u) - .0) + up * (.012 * (1 - u) - .050 * u)).normalized(); look.aim(cam, look.hand_held(t, .0006, 9), d, t, roll=-3 + 3 * u); cam.data.dof.focus_distance = max(.09, path(t).length - .03); cam.data.dof.keyframe_insert('focus_distance', frame=t)
look.setup(exposure=.35); sc.cycles.max_bounces = 4; sc.frame_start, sc.frame_end = 1, LAST; sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('BUILT', LAST, 'frames', round(time.time() - t0, 1), 's', round(os.path.getsize(out) / 1e6), 'MB')
