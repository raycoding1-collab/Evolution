"""Camera, lens and finishing shared by every shot."""
import bpy, math
import numpy as np
from mathutils import Vector, Quaternion


def camera(lens, fstop, name='Cam'):
    c = bpy.data.cameras.new(name); c.lens = lens; c.sensor_width = 36; c.clip_start, c.clip_end = .02, 8000; c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.aperture_blades = 9
    o = bpy.data.objects.new(name, c); sc = bpy.context.scene; sc.collection.objects.link(o); sc.camera = o; o.rotation_mode = 'QUATERNION'; return o


def hand_held(t, amount, seed=0):
    """The small drift of a camera on a shoulder."""
    f = lambda k: sum(math.sin(t / 24 * w * 6.283 + k * 2.1 + seed + w * 9) * a for w, a in ((.31, 1.), (.73, .5), (1.9, .16)))
    return Vector((f(1), f(2), f(3) * .8)) * amount


_prev = {}


def aim(cam, pos, d, t, roll=0.):
    q = Vector(d).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), math.radians(roll)); p = _prev.get(cam.name)
    if p and p.dot(q) < 0: q = -q
    _prev[cam.name] = q.copy(); cam.location = pos; cam.rotation_quaternion = q; cam.keyframe_insert('location', frame=t); cam.keyframe_insert('rotation_quaternion', frame=t)


def setup(exposure=.45, shutter=.5):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.max_bounces = 7; c.diffuse_bounces = 3; c.glossy_bounces = 3; c.transmission_bounces = 6; c.transparent_max_bounces = 20
    c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 5; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; sc.cycles_curves.shape = 'RIBBONS'; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = shutter; sc.render.use_persistent_data = False
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = exposure; sc.render.resolution_x, sc.render.resolution_y = 1920, 804; sc.render.resolution_percentage = 100


def flare(cam, where, power, last, col=(1., .88, .70)):
    """What a lens does with the Sun in it: a hot core, a star, a long thin streak, and a veil that can swallow the picture. where(t) -> direction to the Sun; power(t) -> (core, veil)."""
    from caveman_look import Nodes, material, link
    from savanna import mesh
    m, N = material('Flare'); P = N.n('ShaderNodeSeparateXYZ', Vector=N.n('ShaderNodeTexCoord').outputs['Object']).outputs; V = {k: N.n('ShaderNodeValue').outputs[0] for k in ('x', 'y', 'a', 'b')}; x = N.math('SUBTRACT', P[0], V['x']); y = N.math('SUBTRACT', P[1], V['y']); r = N.math('SQRT', N.math('ADD', N.math('MULTIPLY', x, x), N.math('MULTIPLY', y, y))); an = N.math('ARCTAN2', y, x)
    lor = lambda v, w, p=1.: N.math('POWER', N.math('DIVIDE', 1., N.math('ADD', 1., N.math('POWER', N.math('ABSOLUTE', N.math('DIVIDE', v, w)), 2.))), p); star = N.math('MULTIPLY', N.math('POWER', N.math('ABSOLUTE', N.math('COSINE', N.math('ADD', N.math('MULTIPLY', an, 7.), .4))), 26.), N.math('EXPONENT', N.math('MULTIPLY', r, -11.))); line = N.math('MULTIPLY', lor(y, .0022), N.math('EXPONENT', N.math('MULTIPLY', N.math('ABSOLUTE', x), -3.2)))
    e = N.math('MULTIPLY', V['a'], N.math('ADD', N.math('ADD', N.math('MULTIPLY', lor(r, .011, 1.25), 14.), N.math('MULTIPLY', star, .7)), N.math('ADD', N.math('MULTIPLY', line, .55), N.math('MULTIPLY', N.math('EXPONENT', N.math('MULTIPLY', r, -7.)), .32)))); veil = N.math('MULTIPLY', V['b'], N.math('ADD', N.math('MULTIPLY', N.math('EXPONENT', N.math('MULTIPLY', r, -4.2)), 1.), .10))
    N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeAddShader', i0=N.n('ShaderNodeBsdfTransparent'), i1=N.n('ShaderNodeEmission', Color=N.mix(N.math('MINIMUM', N.math('MULTIPLY', r, 1.6), 1.), (1, .97, .92), col), Strength=N.math('ADD', e, veil)))); m.cycles.emission_sampling = 'NONE'
    o = link('Flare', mesh('Flare', [(-1.2, -1.2, 0), (1.2, -1.2, 0), (1.2, 1.2, 0), (-1.2, 1.2, 0)], [(0, 1, 2, 3)], m, False)); o.parent = cam; o.location = (0, 0, -1.)
    for k in ('visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter', 'visible_shadow'): setattr(o, k, False)
    sc = bpy.context.scene
    for t in range(0, last + 2):
        sc.frame_set(t); q = cam.matrix_world.to_quaternion().inverted() @ where(t); a, b = power(t); vis = q.z < -.05
        for k, v in (('x', q.x / -q.z if vis else 9.), ('y', q.y / -q.z if vis else 9.), ('a', a if vis else 0.), ('b', b)): V[k].default_value = v; V[k].keyframe_insert('default_value', frame=t)
    return o
