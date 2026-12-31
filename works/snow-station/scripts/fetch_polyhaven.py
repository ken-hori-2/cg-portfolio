"""Poly Haven(CC0) からテクスチャ/モデル/HDRIを取得する。取得済みは飛ばす。
usage: python -I fetch_polyhaven.py OUTDIR RES asset [asset ...]        # テクスチャ: diff/nor/rough/disp (jpg)
       python -I fetch_polyhaven.py --model OUTDIR RES asset ...        # モデル: gltf一式
       python -I fetch_polyhaven.py --hdri OUTDIR RES asset ...         # HDRI(.hdr)
必要ホスト: api.polyhaven.com, dl.polyhaven.org"""
import sys,os,json,urllib.request,hashlib
from concurrent.futures import ThreadPoolExecutor
MAPS={'Diffuse':'diff','nor_gl':'nor','Rough':'rough','Displacement':'disp','AO':'ao'}
def get(u):
    if not u.startswith(('https://api.polyhaven.com/','https://dl.polyhaven.org/')): raise ValueError('unexpected host '+u)
    return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'landscape-scripts/1.0'}),timeout=90).read()
def save(job):
    e,p=job
    if not os.path.exists(p):
        d=get(e['url'])
        if e.get('md5') and hashlib.md5(d).hexdigest()!=e['md5']: raise ValueError('md5 mismatch '+p)
        os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'wb').write(d)
    return os.path.getsize(p)
def main():
    a=sys.argv[1:]; kind='tex'
    if a[0].startswith('--'): kind=a.pop(0)[2:]
    out,res,*ids=a; out=os.path.realpath(out); jobs=[]
    for i in ids:
        f=json.loads(get('https://api.polyhaven.com/files/'+i))
        if kind=='hdri': jobs.append((f['hdri'][res]['hdr'],f'{out}/{i}.hdr'))
        elif kind=='model':
            g=f['gltf'][res]['gltf']; jobs.append((g,f'{out}/{i}/{i}.gltf'))
            for rel,e in g.get('include',{}).items():
                p=os.path.realpath(f'{out}/{i}/{rel}')
                if not p.startswith(out+os.sep): raise ValueError('bad path '+rel)
                jobs.append((e,p))
            for k,v in f.items():   # glTF(jpg)には葉の透過が入っていないので、アルファと枯れ色を別途取得
                if k.lower().endswith(('alpha','dry_diff')) and 'jpg' in v.get(res,{}): e=v[res]['jpg']; jobs.append((e,f'{out}/{i}/textures/'+os.path.basename(e['url'])))
        else:
            for k,s in MAPS.items():
                if k in f and res in f[k] and 'jpg' in f[k][res]: jobs.append((f[k][res]['jpg'],f'{out}/{i}/{s}.jpg'))
                elif s in('diff','nor','rough'): print('missing',i,k)
    with ThreadPoolExecutor(8) as ex: n=list(ex.map(save,jobs))
    print(f'{len(n)} files, {sum(n)/1e6:.1f} MB -> {out}')
if __name__=='__main__': main()
