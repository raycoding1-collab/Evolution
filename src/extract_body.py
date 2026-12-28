"""blender -b --factory-startup --disable-autoexec -P extract_body.py -- human_base_meshes_bundle.blend OUTDIR"""
import bpy,sys,numpy as np
src,out=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=src,load_ui=False,use_scripts=False)
o=bpy.data.objects['GEO-body_male_realistic']; m=o.modifiers[0]
for lv,n in((1,'body'),(2,'body2')):
    m.levels=lv; bpy.context.view_layer.update(); me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    co=np.zeros(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',co)
    np.savez_compressed(f'{out}/{n}.npz',v=co.reshape(-1,3),f=np.array([(list(p.vertices)+[p.vertices[-1]])[:4] for p in me.polygons],np.int32))
