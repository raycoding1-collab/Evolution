"""Puts the simulated gun smoke (smoke_sim.py) into a shot, with fire glowing inside it."""
import bpy, glob, math, os
from mathutils import Vector, Quaternion
from caveman_look import Nodes, link

FRAMES = 60; ORIGIN = Vector((.8, 4., 3.1))          # the muzzle, seen from the corner of the simulated box


def material_(name, dense=9., col=(.80, .78, .75), glow=None, t0=0., far=False, fill=None):
    """glow: (strength, fade in frames) of the fire inside, starting on film frame t0."""
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); N = Nodes(m.node_tree); den = N.attr('density').outputs['Fac']; P = N.n('ShaderNodeTexCoord').outputs['Object']
    n = N.n('ShaderNodeTexNoise', Vector=P, Scale=2.6, Detail=6, Roughness=.68, Distortion=.4).outputs[0]; n2 = N.n('ShaderNodeTexNoise', Vector=P, Scale=9., Detail=4, Roughness=.65).outputs[0]; er = N.math('ADD', N.math('MULTIPLY', N.ramp(n, .70, .32), .42), N.math('MULTIPLY', N.ramp(n2, .70, .32), .16)); dd = N.math('MULTIPLY', N.math('MAXIMUM', N.math('SUBTRACT', den, N.math('MULTIPLY', er, N.ramp(den, .0, 1.3, .35, 1.))), 0.), 1.35)          # noise eats into the edges: cauliflower, not balloon
    if far: dd = N.math('MULTIPLY', den, N.math('ADD', .30, N.math('MULTIPLY', N.ramp(N.n('ShaderNodeTexNoise', Vector=P, Scale=1.7, Detail=2.5, Roughness=.7).outputs[0], .30, .66), 1.1)))          # seen from far away: one simple noise is enough
    k = dict(Color=(*col, 1), Density=N.math('MULTIPLY', dd, dense), Anisotropy=.30); p = N.n('ShaderNodeVolumePrincipled', **k)
    if glow:
        rag = None if far else N.n('ShaderNodeTexNoise', Vector=N.n('ShaderNodeVectorMath', dict(operation='MULTIPLY'), i0=P, i1=(.8, 1.5, 1.5)).outputs[0], Scale=1.5, Detail=7, Roughness=.62, Distortion=.6).outputs[0]
        cut = N.n('ShaderNodeValue').outputs[0]          # the first burst is torn to ragged tongues, not a round balloon
        for t in range(-1, 23): q = min(1., max(0., (t - 7) / 14)); cut.default_value = .56 * (1 - q * q * (3 - 2 * q)); cut.keyframe_insert('default_value', frame=t0 + t)
        if not far: dd = N.math('MULTIPLY', dd, N.n('ShaderNodeMapRange', dict(interpolation_type='SMOOTHSTEP'), Value=N.math('SUBTRACT', rag, cut), From_Min=-.07, From_Max=.07).outputs[0]); N.set(p, 'Density', N.math('MULTIPLY', dd, dense))
        hot = N.n('ShaderNodeVectorMath', dict(operation='LENGTH'), i0=N.n('ShaderNodeVectorMath', dict(operation='MULTIPLY'), i0=N.n('ShaderNodeVectorMath', dict(operation='SUBTRACT'), i0=P, i1=(2.4, 4., 3.1)).outputs[0], i1=(.42, 1., 1.)).outputs[0]).outputs['Value']; core = N.math('POWER', N.ramp(hot, 0., 1.9, 1, 0), 1.6); v = N.n('ShaderNodeValue'); s = v.outputs[0]
        for t in range(-1, glow[1] + 8): s.default_value = 0. if t < 0 else glow[0] * math.exp(-t / glow[1] * 2.6); s.keyframe_insert('default_value', frame=t0 + t)
        N.set(p, 'Emission Color', N.mix(core, (1., .13, .015), (1., .46, .14))); N.set(p, 'Emission Strength', N.math('MULTIPLY', N.math('MULTIPLY', core, dd), s))
    if fill: N.set(p, 'Emission Color', (*fill[:3], 1)); N.set(p, 'Emission Strength', N.math('MULTIPLY', N.math('MULTIPLY', dd, dense), fill[3]))          # light that bounced inside the cloud more often than we can afford to follow
    N.n('ShaderNodeOutputMaterial', Volume=p); return m


def puff(cache, at, towards, t0, scale=1., mat=None, roll=0., offset=0, step=0.):
    """One shot of smoke leaving `at` towards `towards`, fired on film frame t0."""
    f = sorted(glob.glob(os.path.join(cache, 'data', '*.vdb'))); assert len(f) >= FRAMES, (cache, len(f)); v = bpy.data.volumes.new('Smoke'); v.filepath = f[0]; v.is_sequence = True; v.frame_duration = FRAMES - offset; v.frame_start = t0; v.frame_offset = offset; v.sequence_mode = 'CLIP' if not offset else 'EXTEND'; v.materials.append(mat); v.render.step_size = step; v.velocity_scale = 0.    # otherwise Blender swells the smoke's shell by its speed and hangs for minutes with motion blur on
    o = link('Smoke', v); o.rotation_mode = 'QUATERNION'; o.scale = (scale,) * 3; q = Vector(towards).to_track_quat('X', 'Z') @ Quaternion((1, 0, 0), roll); o.rotation_quaternion = q; o.location = Vector(at) - q @ (ORIGIN * scale); return o


def flash(at, t0, power, life=7, size=.5, col=(1., .45, .14)):
    l = bpy.data.lights.new('Flash', 'POINT'); l.color = col; l.shadow_soft_size = size; o = link('Flash', l); o.location = at
    for t in range(-1, life + 1): l.energy = power * max(0., 1 - t / life) ** 2 if t >= 0 else 0.; l.keyframe_insert('energy', frame=t0 + t)
    return o


def embers(at, towards, t0, n=500, speed=26., seed=1):
    """Burning grains of powder thrown out of the barrel."""
    import numpy as np
    r = np.random.default_rng(seed); d = np.array(Vector(towards).normalized()); v = d * (speed * r.random(n)[:, None] ** .7) + r.normal(0, 2.6, (n, 3)); m = bpy.data.meshes.new('Embers'); m.from_pydata([tuple(map(float, at))] * n, [], []); m.attributes.new('v0', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', v.astype(np.float32).ravel()); m.attributes.new('rad', 'FLOAT', 'POINT').data.foreach_set('value', r.uniform(.003, .011, n).astype(np.float32))
    e = bpy.data.materials.new('Ember'); e.use_nodes = True; e.node_tree.nodes.clear(); N = Nodes(e.node_tree); N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeEmission', Color=(1, .30, .05, 1), Strength=60.)); m.materials.append(e); o = link('Embers', m)
    g = bpy.data.node_groups.new('Embers', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); q = g.nodes.new; L = g.links.new
    def at_(nm, t): x = q('GeometryNodeInputNamedAttribute'); x.data_type = t; x.inputs[0].default_value = nm; return x.outputs[0]
    def mt(op, a, b=0.): x = q('ShaderNodeMath'); x.operation = op; [L(v, x.inputs[i]) if isinstance(v, bpy.types.NodeSocket) else setattr(x.inputs[i], 'default_value', v) for i, v in enumerate((a, b))]; return x.outputs[0]
    s = mt('MAXIMUM', mt('DIVIDE', mt('SUBTRACT', q('GeometryNodeInputSceneTime').outputs['Frame'], float(t0)), 24.), 0.); drag = mt('DIVIDE', mt('SUBTRACT', 1., mt('EXPONENT', mt('MULTIPLY', s, -1.6))), 1.6); sc = q('ShaderNodeVectorMath'); sc.operation = 'SCALE'; L(at_('v0', 'FLOAT_VECTOR'), sc.inputs[0]); L(drag, sc.inputs['Scale']); c = q('ShaderNodeCombineXYZ'); L(mt('MULTIPLY', mt('MULTIPLY', s, s), -2.2), c.inputs[2]); ad = q('ShaderNodeVectorMath'); L(sc.outputs[0], ad.inputs[0]); L(c.outputs[0], ad.inputs[1])
    i, u = q('NodeGroupInput'), q('NodeGroupOutput'); sp = q('GeometryNodeSetPosition'); L(i.outputs[0], sp.inputs[0]); L(ad.outputs[0], sp.inputs['Offset']); mp = q('GeometryNodeMeshToPoints'); L(sp.outputs[0], mp.inputs[0]); life = mt('MULTIPLY', mt('GREATER_THAN', s, .001), mt('MAXIMUM', mt('SUBTRACT', 1., mt('DIVIDE', s, 1.5)), 0.)); L(mt('MULTIPLY', at_('rad', 'FLOAT'), life), mp.inputs['Radius']); sm = q('GeometryNodeSetMaterial'); sm.inputs['Material'].default_value = e; L(mp.outputs[0], sm.inputs[0]); L(sm.outputs[0], u.inputs[0]); o.modifiers.new('fly', 'NODES').node_group = g; return o


def volumes(rate=2., steps=256, bounces=3):
    c = bpy.context.scene.cycles; c.volume_bounces = bounces; c.volume_step_rate = rate; c.volume_max_steps = steps


def fade(m, keys):
    """Thins or thickens a smoke material over time: (frame, share)."""
    nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'PRINCIPLED_VOLUME'); v = nt.nodes.new('ShaderNodeValue')
    for t, x in keys: v.outputs[0].default_value = x; v.outputs[0].keyframe_insert('default_value', frame=t)
    for nm in ('Density', 'Emission Strength'):
        k = nt.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; s = p.inputs[nm]
        if s.is_linked: nt.links.new(s.links[0].from_socket, k.inputs[0])
        else: k.inputs[0].default_value = s.default_value
        nt.links.new(v.outputs[0], k.inputs[1]); nt.links.new(k.outputs[0], s)
    return v
