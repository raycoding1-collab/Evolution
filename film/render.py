"""Renders chosen frames of a built shot.   blender -b shot.blend -P render.py -- outdir frames(1,5,9-12) width samples [threads] [blur 0/1]"""
import bpy, sys, os, time
a = sys.argv[sys.argv.index('--') + 1:]; out, W, spp = a[0], int(a[2]), int(a[3]); sc = bpy.context.scene; os.makedirs(out, exist_ok=True); fr = []
for x in a[1].split(','): p = x.split('-'); fr += list(range(int(p[0]), int(p[-1]) + 1))
sc.render.resolution_y = int(round(W * sc.render.resolution_y / sc.render.resolution_x / 2)) * 2; sc.render.resolution_x = W; sc.cycles.samples = spp
if len(a) > 4 and int(a[4]): sc.render.threads_mode = 'FIXED'; sc.render.threads = int(a[4])
if len(a) > 5 and a[5] == '0': sc.render.use_motion_blur = False
if os.environ.get('LIGHT'):                                # quick looks: coarser skin, and hair thinned evenly
    for o in bpy.data.objects:
        for m in o.modifiers:
            if m.type == 'SUBSURF': m.render_levels = 1
sc.render.image_settings.file_format = os.environ.get('FMT', 'JPEG'); sc.render.image_settings.quality = 93
if sc.render.image_settings.file_format == 'PNG': sc.render.image_settings.color_depth = '16'
ext = {'JPEG': 'jpg', 'PNG': 'png'}[sc.render.image_settings.file_format]
for f in fr:
    p = os.path.join(out, f'{f:04d}.{ext}')
    if os.path.exists(p): continue
    t = time.time(); sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True); print('FRAME', f, round(time.time() - t, 1), 's', flush=True)
