"""python3 fetch_assets.py DIR   -> downloads every Poly Haven asset the film uses (CC0) into DIR (the PH folder)"""
import sys,json,os,urllib.request,hashlib
from concurrent.futures import ThreadPoolExecutor as TP
R=os.path.abspath(sys.argv[1]); UA={'User-Agent':'blender-asset-fetch/1.0'}
def get(u,p,md5=None):
    if os.path.exists(p) and os.path.getsize(p): return
    assert u.startswith('https://dl.polyhaven.org/'); os.makedirs(os.path.dirname(p),exist_ok=True); d=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=120).read()
    if md5 and hashlib.md5(d).hexdigest()!=md5: raise IOError('md5 '+u)
    open(p,'wb').write(d)
def one(j):
    kind,res,i=j
    try:
        f=json.load(urllib.request.urlopen(urllib.request.Request(f'https://api.polyhaven.com/files/{i}',headers=UA),timeout=60)); jobs=[]
        if kind=='hdri': q=f['hdri'][res]['hdr']; jobs=[(q['url'],f'{R}/hdri/{i}_{res}.hdr',q['md5'])]
        elif kind=='tex':
            for m,s in(('Diffuse','d'),('nor_gl','n'),('Rough','r'),('Displacement','h')):
                if m in f and res in f[m]: k='jpg' if 'jpg' in f[m][res] else 'png'; jobs.append((f[m][res][k]['url'],f'{R}/tex/{i}_{s}.{k}',f[m][res][k]['md5']))
        else:
            r=res if res in f['blend'] else sorted(f['blend'])[0]; q=f['blend'][r]['blend']; b=f'{R}/model/{i}'; jobs=[(q['url'],f'{b}/{i}.blend',q['md5'])]
            for k,v in q.get('include',{}).items():
                p=os.path.normpath(f'{b}/{k}'); assert p.startswith(b+'/'); jobs.append((v['url'],p,v['md5']))
        with TP(4) as t: list(t.map(lambda a:get(*a),jobs))
        return f'ok {i} {sum(os.path.getsize(j[1]) for j in jobs)//1024}KB'
    except Exception as e: return f'FAIL {i} {e!r}'
SKY='belfast_sunset_puresky evening_road_01_puresky kloppenheim_06_puresky kloppenheim_07_puresky qwantani_dusk_2_puresky rosendal_park_sunset_puresky'.split()
TEX='aerial_grass_rock aerial_rocks_02 blue_metal_plate brown_mud_dry castle_brick_02_red cobblestone_floor_08 dirt_floor dry_ground_rocks medieval_blocks_03 red_brick_03 red_laterite_soil_stones rock_face_03 rustic_stone_wall_02 rusty_metal_02 sandstone_blocks_05 weathered_planks'.split()
MODEL='boulder_01 dutch_ship_large_01 dutch_ship_large_02 moon_rock_01 moon_rock_03 namaqualand_boulder_02 namaqualand_boulder_05 rock_07 rock_09 stone_01'.split(); PLANT='searsia_burchellii shrub_04 wild_rooibos_bush'.split()
J=[('hdri',r,i) for i in SKY for r in('1k','4k')]+[('tex','2k',i) for i in TEX]+[('model','2k',i) for i in MODEL]+[('model','1k',i) for i in PLANT]
with TP(4) as t: R_=list(t.map(one,J))
print('\n'.join(R_)); sys.exit(any(r.startswith('FAIL') for r in R_))
