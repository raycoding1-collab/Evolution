"""The stone that travels through the whole film: pale, palm-sized, one dark band."""
import bpy, bmesh, math
import numpy as np
from caveman_look import Nodes, material, link


def make(name='Stone', size=.0345):
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=5, radius=1); rng = np.random.default_rng(3)
    pl = rng.normal(0, 1, (8, 3)); pl /= np.linalg.norm(pl, axis=1)[:, None]; cut = rng.uniform(.80, .97, 8); q = rng.normal(0, 1.4, (6, 3)); ph = rng.random(6) * 6
    for v in b.verts:
        p = np.array(v.co)
        for n, c in zip(pl, cut):
            h = p @ n; p = p - n * max(0, h - c) * .7
        p = p * (1 + .035 * sum(math.sin(p @ q[i] * 1.6 + ph[i]) for i in range(6))); v.co = p * np.array([1.0, 1.16, .74]) * size
    m = bpy.data.meshes.new(name); b.to_mesh(m); b.free(); m.polygons.foreach_set('use_smooth', [True] * len(m.polygons))
    mt, N = material('BandedStone'); mt.displacement_method = 'BOTH'; P = N.n('ShaderNodeTexCoord').outputs['Object']; x = N.n('ShaderNodeSeparateXYZ', Vector=P)
    n1 = N.n('ShaderNodeTexNoise', Vector=P, Scale=70, Detail=8, Roughness=.6).outputs[0]; n2 = N.n('ShaderNodeTexNoise', Vector=P, Scale=420, Detail=6, Roughness=.7).outputs[0]
    along = N.math('ADD', N.math('ADD', x.outputs[1], N.math('MULTIPLY', x.outputs[0], .35)), N.math('MULTIPLY', N.math('SUBTRACT', n1, .5), .010))
    d = N.math('ABSOLUTE', N.math('SUBTRACT', along, .006)); band = N.ramp(d, .0048, .0062, 1, 0); thin = N.math('MULTIPLY', N.ramp(N.math('ABSOLUTE', N.math('SUBTRACT', along, -.0085)), .0006, .0014, 1, 0), .55)
    c = N.mix(N.ramp(n1, .3, .7), (.47, .40, .315), (.66, .595, .49)); c = N.mix(N.math('MULTIPLY', N.ramp(n2, .52, .74), .55), c, (.30, .235, .165)); n3 = N.n('ShaderNodeTexNoise', Vector=P, Scale=24, Detail=9, Roughness=.68).outputs[0]; c = N.mix(N.math('MULTIPLY', N.ramp(n3, .50, .70), .55), c, (.36, .275, .19)); c = N.mix(N.math('MAXIMUM', band, thin), c, (.045, .030, .024))
    pit = N.ramp(N.n('ShaderNodeTexVoronoi', dict(feature='F1'), Vector=P, Scale=330).outputs['Distance'], .05, .30)
    h = N.math('ADD', N.math('MULTIPLY', n2, .00045), N.math('ADD', N.math('MULTIPLY', pit, .00020), N.math('MULTIPLY', n1, .0020)))
    p = N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.72, Subsurface_Weight=.08, Subsurface_Scale=.002); N.set(p, 'Specular IOR Level', .35)
    N.n('ShaderNodeOutputMaterial', Surface=p, Displacement=N.n('ShaderNodeDisplacement', Height=h, Midlevel=.0008, Scale=1.)); m.materials.append(mt)
    return link(name, m)
