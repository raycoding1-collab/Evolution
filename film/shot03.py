"""Shot 3: he throws the stone at the Moon.   blender -b caveman.blend -P shot03.py -- out.blend"""
import bpy, sys, os, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
import throw_motion as tm, stone, costume, savanna, look
out = sys.argv[sys.argv.index('--') + 1]; t0 = time.time(); sc = bpy.context.scene; sc.render.fps = 24
h, rig = bpy.data.objects['Caveman'], bpy.data.objects['Caveman.rig']
heavy = [o for o in bpy.data.objects if o.type == 'CURVES']; sub = h.modifiers['fine']
for o in heavy: o.hide_viewport = True                     # only while building; renders are not affected
sub.show_viewport = False
st = stone.make(); p1, v = tm.apply(rig, st); END = tm.END; tr = tm.to_film(tm.RELEASE)
moon = savanna.direction(-31, 20)
tm.look_at(rig, moon, range(1, END + 1, 3)); tm.hair_sway(rig, 1, END)
E = dict(E1=.35)
tm.express(h, {**{f'eyebrows-{s}-down': [(1, .55), (tr - 6, .8), (tr, 1.), (tr + 14, .5)] for s in ('left', 'right')}, **{f'eye-{s}-slit': [(1, .10), (tr - 3, .35), (tr + 1, .5), (tr + 14, .1)] for s in ('left', 'right')},
               'mouth-compression': [(1, .2), (tr - 4, .7), (tr + 1, .9), (tr + 14, .3)], 'nose-compression': [(1, 0), (tr, .6), (tr + 12, .1)], 'neck-platysma': [(1, 0), (tr, .7), (tr + 10, .1)]})
print('ACTING', round(time.time() - t0, 1)); costume.dress(h, rig, f1=END + 1); print('DRESSED', round(time.time() - t0, 1)); savanna.build()
sc.objects['Ground'].hide_viewport = False
# camera: three-quarter front, low, feet in frame; after the release it whips round to follow the stone
cam = look.camera(35, 4.0); K = lambda t: st_at(t)
T = np.arange(1, END + 1); P = []
for t in T: sc.frame_set(int(t)); P.append(st.matrix_world.translation.copy())
for t in T:
    u = (t - 1) / (END - 1); pos = Vector((1.62 - .10 * u, -4.95 + .25 * u, .72 + .05 * u)) + look.hand_held(t, .010); body = Vector((.20 - .16 * u, -.36 - .10 * u, .80))
    e = min(1, max(0, (t - tr - 1.5) / 15)); e = e * e * (3 - 2 * e); d0 = (body - pos).normalized(); d1 = (P[t - 1] - pos).normalized(); look.aim(cam, pos, d0.slerp(d1, e) if e else d0, t, roll=.6 * math.sin(t * .05) - 3 * math.sin(math.pi * e))
    cam.data.dof.focus_distance = (Vector((.35 - .1 * u, -.45, 1.3)) - pos).length * (1 - e) + (P[t - 1] - pos).length * e; cam.data.dof.keyframe_insert('focus_distance', frame=int(t))
look.setup(exposure=.45); sc.frame_start, sc.frame_end = 1, END
for o in heavy: o.hide_viewport = False
sub.show_viewport = True; sc.frame_set(1); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('BUILT', END, 'frames', round(time.time() - t0, 1), 's', round(os.path.getsize(out) / 1e6), 'MB')
