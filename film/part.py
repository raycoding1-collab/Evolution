"""Which frames does this part render?   part.py farm.json part parts  ->  lines 'shot frames'. Frames are dealt out like cards, so every part gets a fair mix."""
import json, sys
j, k, n = json.load(open(sys.argv[1])), int(sys.argv[2]), int(sys.argv[3]); every = []
for s, spec in j['shots'].items():
    for x in str(spec).split(','):
        a = [int(v) for v in x.split('-')]; every += [(s, f) for f in range(a[0], a[-1] + 1)]
mine = every[k::n]
for s in j['shots']:
    f = [str(b) for a, b in mine if a == s]
    if f: print(s, ','.join(f))
