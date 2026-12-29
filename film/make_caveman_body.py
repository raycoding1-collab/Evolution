import bpy, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import human
out, motion = sys.argv[sys.argv.index('--') + 1:]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene
sc.render.fps = 24
h, rig = human.build('Caveman', human.CAVEMAN_MACRO, human.CAVEMAN_DETAIL)
src = human.import_motion(motion)
a, b = human.retarget(src, rig, 186, 262, start=1)
human.strip_helpers(h)
sc.frame_start, sc.frame_end = 1, int(b)
zs = [(h.matrix_world @ v.co).z for v in h.data.vertices]
print('FRAMES', a, b, 'verts', len(h.data.vertices), 'height', max(zs))
bpy.ops.wm.save_as_mainfile(filepath=out)
