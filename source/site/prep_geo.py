import json,sys
NE='/home/claude/data/ne/geojson/'
X0,X1,Y0,Y1=27.0,43.0,24.5,37.5
def clip(ring):
    def cl(pts,inside,inter):
        out=[]
        for i in range(len(pts)):
            a,b=pts[i-1],pts[i]
            if inside(b):
                if not inside(a): out.append(inter(a,b))
                out.append(b)
            elif inside(a): out.append(inter(a,b))
        return out
    def ix(a,b,x): t=(x-a[0])/(b[0]-a[0]); return (x,a[1]+t*(b[1]-a[1]))
    def iy(a,b,y): t=(y-a[1])/(b[1]-a[1]); return (a[0]+t*(b[0]-a[0]),y)
    p=ring
    for ins,it in [(lambda q:q[0]>=X0,lambda a,b:ix(a,b,X0)),(lambda q:q[0]<=X1,lambda a,b:ix(a,b,X1)),
                   (lambda q:q[1]>=Y0,lambda a,b:iy(a,b,Y0)),(lambda q:q[1]<=Y1,lambda a,b:iy(a,b,Y1))]:
        if not p: break
        p=cl(p,ins,it)
    return [[round(x,4),round(y,4)] for x,y in p]
def polys(g): return g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
def rings(g):
    out=[]
    for poly in polys(g):
        r=[clip(ring) for ring in poly]; r=[x for x in r if len(x)>2]
        if r: out.append(r)
    return out
C={f['properties']['ADMIN']:f['geometry'] for f in json.load(open(NE+'ne_10m_admin_0_countries.geojson'))['features']}
D={f['properties']['NAME']:f['geometry'] for f in json.load(open(NE+'ne_10m_admin_0_disputed_areas.geojson'))['features']}
pal=polys(C['Palestine'])
gaza=[p for p in pal if min(x for x,y in p[0])<34.6]; wb=[p for p in pal if min(x for x,y in p[0])>=34.6]
out={'israel':rings(C['Israel'])+rings({'type':'MultiPolygon','coordinates':wb}),
     'neighbors':sum([rings(C[n]) for n in ['Lebanon','Syria','Jordan','Egypt','Saudi Arabia']],[])+rings({'type':'MultiPolygon','coordinates':gaza}),
     'lines':[r[0] for r in rings({'type':'MultiPolygon','coordinates':wb})]+[r[0] for r in rings(D['Golan Heights'])],
     'lakes':[]}
for f in json.load(open(NE+'ne_10m_lakes.geojson'))['features']:
    if f['properties'].get('name') in ('Sea of Galilee','Dead Sea'): out['lakes']+=rings(f['geometry'])
json.dump(out,open('geo.json','w'),separators=(',',':'))
import os; print(os.path.getsize('geo.json'), {k:len(v) for k,v in out.items()})
