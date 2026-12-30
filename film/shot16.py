"""Shot 16: the astronaut throws the same stone, towards home.   blender -b astro_body.blend -P shot16.py -- out.blend"""
import bpy, sys, os, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Quaternion
import throw_motion as tm, astro_motion as M, astronaut as A, costume, moonworld, stone, look
from savanna import direction
out = sys.argv[sys.argv.index('--') + 1]; t0 = time.time(); sc = bpy.context.scene; sc.render.fps = 24; h = bpy.data.objects['Astro']; rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); rig.data.pose_position = 'POSE'
END = M.apply(rig); tr, hv, _ = M.release(rig); W = rig.matrix_world; LAST = END + 8
# stone in the glove, then a long flat arc in low gravity
tm.STONE_AT = (.100, .004, .045)
for t, a in ((1, .92), (tr - 2, .92), (tr + 1.5, .35), (tr + 9, .05), (tr + 26, .22)): tm.curl(rig, 'r', a, t)
for t, a in ((1, .22), (tr, .40), (END, .28)): tm.curl(rig, 'l', a, t)
st = stone.make(); st.rotation_mode = 'QUATERNION'; L = tm.in_hand(rig); at = lambda t: (sc.frame_set(int(t), subframe=t % 1), (W @ rig.pose.bones['hand_r'].matrix @ L).copy())[1]; R0 = at(tr); p0 = R0.translation.copy(); v1 = (p0 - at(tr - .5).translation) * 48; goal = (direction(*moonworld.DOT) * 5000 - p0).normalized(); sp = 5.4; prev = None
for t in np.arange(1, LAST + 1.01, .5):
    if t <= tr: m = at(t); p, q = m.translation, m.to_quaternion()
    else: s = (t - tr) / 24; e = min(1., s / .16); vv = v1.lerp(goal * sp, .5 * e) if e < 1 else None; p = p0 + (v1 * (s - s * s / .32) + goal * sp * (s * s / .32) if s < .16 else (v1 * .08 + goal * sp * .08) + goal * sp * (s - .16)); q = Quaternion(Vector((.8, .5, .2)).normalized(), s * 3.4) @ R0.to_quaternion()
    if prev and prev.dot(q) < 0: q = -q
    prev = q.copy(); tm.key(st, 'location', p, t); tm.key(st, 'rotation_quaternion', q, t)
for fc in st.animation_data.action.fcurves:
    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
steps = []
for t in range(1, END + 1): sc.frame_set(t); steps.append([(W @ rig.pose.bones[f'foot_{s}'].head).copy() for s in 'lr'])
M.lead_in(rig); suit = A.build(h, rig); print('SUIT', round(time.time() - t0, 1)); sh = np.load(os.environ['CLOTH'])['a'] if os.path.exists(os.environ.get('CLOTH', '')) else A.simulate(suit, h, rig, -45, END + 1, .5); sh = list(sh); os.environ.get('CLOTH') and not os.path.exists(os.environ['CLOTH']) and np.savez(os.environ['CLOTH'], a=np.array(sh)); sh += [sh[-1]] * (LAST - END); costume.store(suit, sh); f = suit.modifiers.new('fine', 'SUBSURF'); f.levels = 0; f.render_levels = 1; print('CLOTH DONE', round(time.time() - t0, 1))
# the ground remembers him: prints under both boots and a trail leading here from the ship
fw = Vector((.45, -.89, 0)); yaw = lambda d: math.atan2(d[1], d[0]) - math.pi / 2; foot = lambda p, d, dep=.022: (p.x + d[0] * .055, p.y + d[1] * .055, yaw(d), dep); fl = Vector((.62, -.78, 0)).normalized(); fr = Vector((-.25, -.97, 0)).normalized(); pr = [foot(steps[0][0], fl), foot(steps[-1][0], fw), foot(steps[0][1], fr, .026)]
q = Vector((.50, .95, 0)); d = Vector((-.55, .83, 0)).normalized()
for k in range(16): s = 1 if k % 2 else -1; side = Vector((-d.y, d.x, 0)); p = q + d * (.52 * k) + side * (.15 * s) + Vector((.05 * math.sin(k * 5), .05 * math.sin(k * 3), 0)); pr.append((p.x, p.y, yaw((-d - side * .16 * s)[:]), .021 + .004 * math.sin(k * 7)))
land = moonworld.build(pr); dust = bpy.data.materials['Regolith'].copy(); dust.displacement_method = 'BUMP'; dust.name = 'Grains'; a1 = M.to_film(14.3)
l1, r1 = steps[int(a1)][0], steps[int(M.to_film(15))][1]; ts, te = M.to_film(6.6), M.to_film(19)
moonworld.spray('Kick', [(ts, l1.lerp(steps[0][0], .95), fw, 5000, .9, .7), (a1 - 1, l1 + fw * .10, fw, 9000, 1.15, 1.0), (M.to_film(15), steps[0][1], fr, 6000, .8, .9), (te, r1, fw, 9000, 1.25, .45), (te + 6, r1 + fw * .12, fw, 7000, 1.0, .4)], dust, land, .85)
for i, t in enumerate(range(1, END + 1)):                      # boots rest exactly on the dust
    pass
cam = look.camera(35, 5.6); P = []
for t in range(1, LAST + 1): sc.frame_set(t); P.append(st.matrix_world.translation.copy())
ca = math.radians(47)
for t in range(1, LAST + 1):
    u = (t - 1) / (LAST - 1); D = 5.75 - .25 * u; pos = Vector((.27 + math.sin(ca) * D, .20 - math.cos(ca) * D, .70 + .05 * u)) + look.hand_held(t, .006, 4); body = Vector((.10 - .02 * u, .02 - .14 * u, .93)); e = min(1, max(0, (t - tr - 1) / 30)); e = e * e * (3 - 2 * e) * .09; d0 = (body - pos).normalized(); d1 = (P[t - 1] - pos).normalized(); look.aim(cam, pos, d0.slerp(d1, e) if e else d0, t, roll=.4 * math.sin(t * .04))
    cam.data.dof.focus_distance = (Vector((.2, .0, 1.3)) - pos).length * (1 - e) + (P[t - 1] - pos).length * e; cam.data.dof.keyframe_insert('focus_distance', frame=t)
look.setup(exposure=.35); sc.frame_set(50); moonworld.deep_sky(moonworld.across(sc.camera, -.24, .30, 56), .9, .8); sc.cycles.max_bounces = 5; sc.cycles.sample_clamp_indirect = 8; sc.frame_start, sc.frame_end = 1, LAST; sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('BUILT', LAST, 'frames', round(time.time() - t0, 1), 's', round(os.path.getsize(out) / 1e6), 'MB')
