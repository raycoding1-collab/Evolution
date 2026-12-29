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
