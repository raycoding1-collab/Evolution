import sys,glob,OpenImageIO as oiio,numpy as np
bad=0;n=0
for f in sorted(glob.glob(sys.argv[-1]+'/*/*.exr')):
    n+=1
    i=oiio.ImageInput.open(f)
    a=i.read_image('float') if i else None
    if a is None or not np.isfinite(a).all(): bad+=1;print('BAD',f)
print('checked',n,'bad',bad)
