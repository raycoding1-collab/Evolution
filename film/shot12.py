"""Shot 12: orbit before dawn. The spent stage falls away over sleeping cities, a station slides by, and the Sun comes round the edge of the world.
blender -b -P shot12.py -- out.blend"""
import bpy, sys, os, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Quaternion, Matrix
import space, moonworld, look, savanna
from savanna import direction
from caveman_look import link, Nodes, material
from throw_motion import key
out = sys.argv[sys.argv.index('--') + 1]; t0 = time.time(); sc = bpy.context.scene; sc.render.fps = 24
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
LAST = 108; S = lambda a, b, x: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(min(1, max(0, (x - a) / (b - a)))); lerp = lambda a, b, u: a + (b - a) * u
SUN = lambda t: (194., -21.5 + 5.2 * S(20, LAST, t))          # the horizon of a 6371 km ball lies 19.9 degrees below level at this height
moonworld.SUN = SUN(1); moonworld.GIANT = (0., 25.); moonworld.sky(); sun = bpy.data.objects['Sun']; sun.data.energy = 0.; sun.data.color = (1, .80, .60); sun.rotation_mode = 'QUATERNION'; ps = bpy.data.objects['PlanetShine']; ps.data.energy = .9; ps.data.color = (.62, .74, 1.); ps.data.angle = math.radians(80)
for t in range(0, LAST + 2): key(sun, 'rotation_quaternion', direction(*SUN(t)).to_track_quat('Z', 'Y'), t); sun.data.energy = 16. * S(46, 84, t); sun.data.keyframe_insert('energy', frame=t)
E = space.earth(sun=lambda t: direction(*SUN(t)), turn=(.62, .35, 1.1), drift=(.010, LAST))
# the Sun itself, with the glare of a lens looking into it
m, N = material('SunDisc'); g = N.n('ShaderNodeNewGeometry'); f = N.math('ABSOLUTE', N.n('ShaderNodeVectorMath', dict(operation='DOT_PRODUCT'), i0=g.outputs['Normal'], i1=g.outputs['Incoming']).outputs['Value']); N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeEmission', Color=(1., .86, .66, 1), Strength=900.)); bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=90000 * math.tan(math.radians(.34))); d = bpy.context.object; d.name = 'SunDisc'; d.data.materials.append(m); d.visible_diffuse = d.visible_glossy = False
for t in range(0, LAST + 2): d.location = direction(*SUN(t)) * 90000; d.keyframe_insert('location', frame=t)
# upper stages fly nose first to the left; the first stage lets go and drops behind
low, high = space.moon_rocket(); face = Vector((-.90, .42, .06)).normalized(); q0 = face.to_track_quat('Z', 'Y'); c0 = Vector((0, 0, 0)); fr = Quaternion(face, .6) @ q0
for t in range(0, LAST + 2):
    s = t / 24; p = c0 + face * (-72 + 1.4 * s); key(high, 'location', p, t); key(high, 'rotation_quaternion', Quaternion(face, .6 + .05 * s) @ q0, t); e = max(0, t - 2) / 24; w = Quaternion(Vector((.25, .62, .74)).normalized(), .055 * e ** 1.5) @ fr; piv = c0 + face * (-72 + 1.4 * s + 42 - 1.2 * e - 6.4 * e ** 1.5) + Vector((.3, -.6, -3.4)) * e ** 1.5; key(low, 'rotation_quaternion', w, t); key(low, 'location', piv - w @ Vector((0, 0, 42)), t)
# frozen gas and flakes of paint shaken out of the gap
def born(r): a = r.random() * 6.283; v = q0 @ Vector((math.cos(a) * r.uniform(.5, 7), math.sin(a) * r.uniform(.5, 7), r.normal(-1., 3.))); p = c0 + face * (-72 + 42 + r.uniform(-1, 1)) + q0 @ Vector((math.cos(a) * 4.9, math.sin(a) * 4.9, 0)); return r.uniform(-8, 10), p, v
import costume
ice, sh = space.flakes(700, born, LAST, 9, (.02, .22), 0.); costume.store(ice, sh)
st = space.station(); st.scale = (1., 1., 1.)
for t in range(0, LAST + 2): s = t / 24; key(st, 'location', Vector((-190 + 34. * s, 330 - 16. * s, -38 - 2.2 * s)), t); key(st, 'rotation_quaternion', Quaternion((0, 0, 1), .75 + .012 * s) @ Quaternion((1, 0, 0), .42) @ Quaternion((0, 1, 0), .12), t)
for o in (low, high, st):
    for k in [k for f in o.animation_data.action.fcurves for k in f.keyframe_points]: k.interpolation = 'LINEAR'
fl = bpy.data.lights.new('Key', 'SUN'); fl.energy = 1.1; fl.color = (.70, .80, 1.); fl.angle = math.radians(12); o = link('Key', fl); o.rotation_euler = direction(-62, 34).to_track_quat('Z', 'Y').to_euler()
cam = look.camera(26, 11.); cam.data.clip_end = 400000
for t in range(0, LAST + 2):
    u = S(1, LAST, t); s = t / 24; pos = Vector((-14 + 20 * u, -98 + 20 * u, 44 - 7 * u)) + look.hand_held(t, .05, 2); aim = Vector((lerp(-6, 6, u), 0, lerp(-6, -4, u))); look.aim(cam, pos, (aim - pos).normalized(), t, roll=lerp(-7, 3, u)); cam.data.dof.focus_distance = 90; cam.data.dof.keyframe_insert('focus_distance', frame=t)
look.setup(exposure=.35); sc.frame_set(50); moonworld.deep_sky(moonworld.across(cam, .22, .33, 32), .8, .8)
look.flare(cam, lambda t: direction(*SUN(t)), lambda t: (1.1 * S(60, 84, t) + 3. * S(84, LAST, t), .22 * S(66, 88, t) + 26. * S(84, LAST, t) ** 2.2), LAST)
sc.cycles.max_bounces = 5; sc.frame_start, sc.frame_end = 1, LAST; sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('BUILT', LAST, 'frames', round(time.time() - t0, 1), 's', round(os.path.getsize(out) / 1e6), 'MB')
