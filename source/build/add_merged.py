# Local councils that were made in 1996 out of separate Arab villages (user, Dec 2026):
# each village is shown on its own until 1996, the council only from 1996. Locations: Wikipedia (he/en).
# Rewrites the rows it touches in periods.csv / gone.csv, so re-running is safe.
import csv
B='/home/claude/build/'
PH=['שם יישוב','שם בתקופה','משנה','עד שנה','סוג יישוב בתקופה','קו רוחב','קו אורך','הערה','מקור']
MERGED={  # council: [(village, lat, lon, wiki, note)]
 'מעלה עירון':[('מוסמוס',32.543056,35.156389,'מוסמוס',''),('זלפה',32.548889,35.188056,'זלפה (כפר)',''),
               ('מושיירפה',32.55,35.15,'en: Musheirifa','מיקום משוער (בוויקיפדיה רק בדיוק של מאית מעלה)'),
               ('סאלם',32.540556,35.201389,'סאלם (עמק יזרעאל)',''),('ביאדה',32.556389,35.165556,"en: Bayada, Ma'ale Iron",'')],
 'בסמ"ה':[('ברטעה',32.474417,35.092136,'ברטעה','החלק המערבי, בתחומי ישראל'),('עין א-סהלה',32.4906,35.1167,'עין אל-סהלה',''),
          ('מועאוויה',32.529167,35.103056,"en: Mu'awiya, Basma",'')],
}
def P(n,a,b,t,note='',src=''): return dict(zip(PH,[n,'',str(a),'' if b is None else str(b),t,'','',note,src]))
OLD=list(csv.DictReader(open(B+'periods.csv',encoding='utf-8')))
GOLD=list(csv.DictReader(open(B+'gone.csv',encoding='utf-8'))); GH=list(GOLD[0].keys())
rows={}; gone={}
for council,vs in MERGED.items():
    names=', '.join(v[0] for v in vs)
    rows[council]=[P(council,1996,None,'יישוב עירוני','מועצה מקומית שאיחדה את '+names,src='ויקיפדיה: '+council+'; לפי המשתמש')]
    for n,lat,lon,wk,note in vs:
        src='ויקיפדיה: '+wk if not wk.startswith('en:') else 'Wikipedia'+wk[2:]
        rows[n]=[P(n,1800,1996,'כפר',(note+'; ' if note else '')+f'מ־1996 חלק מ{council}',src=src+'; לפי המשתמש')]
        gone[n]=dict(zip(GH,[n,'ואדי עארה','לא יהודי',str(lat),str(lon),'',wk if not wk.startswith('en:') else '']))
out=[r for r in OLD if r['שם יישוב'] not in rows]
for n in rows: out+=rows[n]
with open(B+'periods.csv','w',encoding='utf-8',newline='') as f:
    w=csv.DictWriter(f,PH); w.writeheader(); w.writerows(out)
G=[g for g in GOLD if g['שם יישוב'] not in gone]+list(gone.values())
with open(B+'gone.csv','w',encoding='utf-8',newline='') as f:
    w=csv.DictWriter(f,GH); w.writeheader(); w.writerows(G)
print('periods',len(out),'gone',len(G))
