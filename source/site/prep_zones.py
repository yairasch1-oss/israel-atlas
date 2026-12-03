import os
# Adds control zones to geo.json, so the map can fade whatever was not under Israeli control in the year on view.
#   zones: sinai (Egypt east of the Suez Canal / Gulf of Suez), wb (Judea & Samaria), gaza, golan
#   nb2:   the neighbours to fade always (Egypt with Sinai cut out as a hole; Gaza taken out)
# Reads and rewrites geo.json (Natural Earth polygons made by prep_geo.py). Safe to re-run.
import json
G=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'geo.json')))
# convex window east of the canal and the Gulf of Suez (counter-clockwise)
EAST=[(32.33,31.75),(32.40,30.5),(32.58,29.9),(32.85,29.0),(33.35,28.3),(33.9,27.75),(34.35,27.5),(36.0,27.45),(36.0,31.75)]
def clip(subject,window):                       # Sutherland–Hodgman: any polygon against a convex window
    def inside(p,a,b): return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])>=0
    def inter(p,q,a,b):
        x1,y1=p; x2,y2=q; x3,y3=a; x4,y4=b
        d=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4); t=((x1-x3)*(y3-y4)-(y1-y3)*(x3-x4))/d
        return (x1+t*(x2-x1),y1+t*(y2-y1))
    out=subject
    for i in range(len(window)):
        a,b=window[i],window[(i+1)%len(window)]; inp=out; out=[]
        if not inp: break
        s=inp[-1]
        for e in inp:
            if inside(e,a,b):
                if not inside(s,a,b): out.append(inter(s,e,a,b))
                out.append(e)
            elif inside(s,a,b): out.append(inter(s,e,a,b))
            s=e
    return [[round(x,4),round(y,4)] for x,y in out]
nb=G['neighbors']
egypt_i=max(range(len(nb)),key=lambda i:len(nb[i][0]) if min(p[0] for p in nb[i][0])<30 else 0)   # the big Egypt polygon
gaza_i=[i for i,p in enumerate(nb) if 34.1<min(q[0] for q in p[0])<34.3 and 31.1<min(q[1] for q in p[0])<31.3][0]
egypt=nb[egypt_i][0]
sinai=clip(egypt,EAST)
def area(r): return sum(r[i][0]*r[(i+1)%len(r)][1]-r[(i+1)%len(r)][0]*r[i][1] for i in range(len(r)))/2
hole=sinai[::-1] if (area(sinai)>0)==(area(egypt)>0) else sinai     # a hole winds the other way
G['nb2']=[p for i,p in enumerate(nb) if i not in (egypt_i,gaza_i)]+[[egypt,hole]]
G['zones']={'sinai':[[sinai]],'gaza':[nb[gaza_i]],'wb':[[G['lines'][0]]],'golan':[[G['lines'][1]]]}
json.dump(G,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'geo.json'),'w'),separators=(',',':'))
xs=[p[0] for p in sinai]; ys=[p[1] for p in sinai]
print('egypt',egypt_i,'gaza',gaza_i,'sinai pts',len(sinai),'bbox',min(xs),max(xs),min(ys),max(ys))
