import sys,os; sys.path.insert(0,os.path.dirname(__file__))
import lib; from lib import *; import heroes as H
out=sys.argv[sys.argv.index('--')+1]; names=sys.argv[sys.argv.index('--')+2:]
s=reset(); setup(s,640,300,24); s.render.use_motion_blur=False; s.render.image_settings.file_format='PNG'; s.view_settings.view_transform='AgX'
sky(s,.35,2.2,.12,3.5,(1,.85,.65))
c=link(bpy.data.objects.new('c',bpy.data.cameras.new('c'))); s.camera=c; c.data.lens=45
c.location=(3.4,-5.4,2.0); c.rotation_euler=(-Vector(c.location)).to_track_quat('-Z','Y').to_euler()
for nm in names:
    r=empty(nm); h=H.Hero(nm,r); h.state('main')
    if nm=='ww2': H.prop_blades(r)
    s.render.filepath=f'{out}/{nm}.png'; bpy.ops.render.render(write_still=True)
    for o in list(r.children): bpy.data.objects.remove(o)
