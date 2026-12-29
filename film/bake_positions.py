"""Writes, for every texel of the head's own texture window, where on the resting head it lies. All painting is done from that."""
import bpy, sys, os
import numpy as np
out, res = sys.argv[-2], int(sys.argv[-1])
h = bpy.data.objects['Caveman']
rig = bpy.data.objects['Caveman.rig']
rig.data.pose_position = 'REST'
me = h.data
g = h.vertex_groups['head'].index
w = np.zeros(len(me.vertices))
for v in me.vertices:
    for x in v.groups:
        if x.group == g:
            w[v.index] = x.weight
lips = h.vertex_groups['lips'].index
lp = np.array([max([x.weight for x in v.groups if x.group == lips], default=0) for v in me.vertices])
src = me.uv_layers['UVMap']                 # always the original layout, so running twice gives the same window
n = len(me.loops)
uv = np.empty(n * 2); src.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
vi = np.empty(n, int); me.loops.foreach_get('vertex_index', vi)
rest = np.empty(len(me.vertices) * 3); me.attributes['rest'].data.foreach_get('vector', rest); rest = rest.reshape(-1, 3)
# window = the big island that holds the face, found by growing from the tip of the nose
from collections import defaultdict
key = {}
at_uv = defaultdict(list)
for p in me.polygons:
    for l in p.loop_indices:
        at_uv[(int(vi[l]), round(uv[l, 0], 5), round(uv[l, 1], 5))].append(p.index)
nose = int(np.argmin(np.where(w > .5, rest[:, 1], 9)))
todo = [p.index for p in me.polygons if nose in p.vertices]
isl = set(todo)
while todo:
    p = me.polygons[todo.pop()]
    for l in p.loop_indices:
        for q in at_uv[(int(vi[l]), round(uv[l, 0], 5), round(uv[l, 1], 5))]:
            if q not in isl:
                isl.add(q); todo.append(q)
L = np.array([l for q in isl for l in me.polygons[q].loop_indices])
lo, hi = uv[L].min(0), uv[L].max(0)
s = (hi - lo).max() * 1.01
off = (lo + hi) / 2 - s / 2
print('ISLAND', len(isl), lo, hi)
nu = me.uv_layers.new(name='headuv') if 'headuv' not in me.uv_layers else me.uv_layers['headuv']
nu.data.foreach_set('uv', ((uv - off) / s).ravel())
print('WINDOW', off, s)
a = me.attributes.get('lipmask') or me.attributes.new('lipmask', 'FLOAT', 'POINT')
a.data.foreach_set('value', lp)
bpy.ops.object.select_all(action='DESELECT'); h.select_set(True); bpy.context.view_layer.objects.active = h
me.uv_layers.active = nu
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.use_denoising = False
sc.render.bake.margin = 6
m = bpy.data.materials.new('bake'); m.use_nodes = True
t = m.node_tree; t.nodes.clear()
at = t.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'rest'
la = t.nodes.new('ShaderNodeAttribute'); la.attribute_name = 'lipmask'
em = t.nodes.new('ShaderNodeEmission'); o = t.nodes.new('ShaderNodeOutputMaterial')
t.links.new(em.outputs[0], o.inputs[0])
im = t.nodes.new('ShaderNodeTexImage'); t.nodes.active = im
me.materials.clear(); me.materials.append(m)
res_ = {}
for nm, sock in (('pos', at.outputs['Vector']), ('lip', la.outputs['Fac'])):
    img = bpy.data.images.new(nm, res, res, float_buffer=True, alpha=False); img.colorspace_settings.name = 'Non-Color'
    im.image = img
    t.links.new(sock, em.inputs[0])
    bpy.ops.object.bake(type='EMIT')
    px = np.empty(res * res * 4, np.float32); img.pixels.foreach_get(px)
    res_[nm] = px.reshape(res, res, 4)[..., :3]
np.savez(out, pos=res_['pos'], lip=res_['lip'][..., 0], off=off, s=s)
bpy.data.materials.remove(m)
bpy.ops.wm.save_mainfile()
print('BAKED')
