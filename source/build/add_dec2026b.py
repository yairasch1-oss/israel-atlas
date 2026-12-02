# User decisions, Dec 2026 (second round):
#  - localities destroyed or abandoned in 1948 leave the map only in 1949 (period end 1948 → 1949), unless the
#    locality goes on at once somewhere else (a period starting in 1948)
#  - Jordanian Jerusalem 1948–1967 as its own point; after 1967 it is merged into ירושלים (faded, like יפו)
# Safe to re-run.
import csv
B='/home/claude/build/'
PH=['שם יישוב','שם בתקופה','משנה','עד שנה','סוג יישוב בתקופה','קו רוחב','קו אורך','הערה','מקור']
R=list(csv.DictReader(open(B+'periods.csv',encoding='utf-8')))
by={}
for r in R: by.setdefault(r['שם יישוב'],[]).append(r)
moved=[]
for n,ps in by.items():
    if any(q['משנה']=='1948' for q in ps): continue
    for p in ps:
        if p['עד שנה']=='1948': p['עד שנה']='1949'; moved.append(n)
J='ירושלים הירדנית'
R=[r for r in R if r['שם יישוב']!=J]
src='ויקיפדיה: ירושלים תחת שלטון ירדני; לפי המשתמש'
R+=[dict(zip(PH,[J,'',  '1948','1967','עיר','','','מזרח העיר והעיר העתיקה בשליטת ירדן',src])),
    dict(zip(PH,[J,'',  '1967','',    'אוחד ליישוב אחר','','','אוחד לירושלים אחרי מלחמת ששת הימים',src]))]
with open(B+'periods.csv','w',encoding='utf-8',newline='') as f:
    w=csv.DictWriter(f,PH); w.writeheader(); w.writerows(R)
G=list(csv.DictReader(open(B+'gone.csv',encoding='utf-8'))); GH=list(G[0].keys())
G=[g for g in G if g['שם יישוב']!=J]+[dict(zip(GH,[J,'ירושלים','לא יהודי','31.7805','35.234','','ירושלים תחת שלטון ירדני']))]
with open(B+'gone.csv','w',encoding='utf-8',newline='') as f:
    w=csv.DictWriter(f,GH); w.writeheader(); w.writerows(G)
print('1948→1949:',moved)
