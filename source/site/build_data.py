# source/יישובי ישראל - מאגר.xlsx (the master: sheets מקומות + תקופות) → data.json for the site. No other input, no rules that change the data:
# this only reshapes it. Run: python3 build_data.py <atlas.xlsx>
import sys, os, json, collections
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(os.path.dirname(HERE))
from openpyxl import load_workbook
wb=load_workbook(sys.argv[1] if len(sys.argv)>1 else os.path.join(ROOT,'source','יישובי ישראל - מאגר.xlsx'),read_only=True)
def rows(name):
    it=wb[name].iter_rows(values_only=True); h=next(it)
    return [dict(zip(h,['' if v is None else v for v in r])) for r in it if any(v not in (None,'') for v in r)]
PRIM=['עיר','מועצה מקומית','עיירה','יישוב','כפר','מחנה פליטים']
TPAR={'קיבוץ דתי':'קיבוץ','קיבוץ תק"מ':'קיבוץ','קיבוץ שומר צעיר':'קיבוץ','מושב דתי':'מושב','מושב שיתופי':'מושב','מושבת ברון':'מושבה','מושבת יק"א':'מושבה'}
TRAITS=['קיבוץ','קיבוץ דתי','קיבוץ תק"מ','קיבוץ שומר צעיר','מושב','מושב דתי','מושב שיתופי','התנחלות','שבט בדואי','מושבה','מושבת ברון','מושבת יק"א','יישוב מוסדי','היאחזות נח"ל','מעברה']
ERR=[]
def types(p):
    st=[x.strip() for x in str(p['מעמד']).split(',') if x.strip()]
    tr=[x.strip() for x in str(p['אופי']).split(',') if x.strip()]
    for x in st:
        if x not in PRIM: ERR.append((p['שם יישוב'],p['משנה'],'מעמד לא מוכר: '+x))
    for x in tr:
        if x not in TRAITS: ERR.append((p['שם יישוב'],p['משנה'],'אופי לא מוכר: '+x))
    tr=tr+[TPAR[x] for x in tr if x in TPAR and TPAR[x] not in tr]
    tr=sorted(set(tr),key=lambda x:TRAITS.index(x) if x in TRAITS else 99)
    return ', '.join(st+tr)
num=lambda v:None if v=='' else int(v)
PER=collections.defaultdict(list)
for p in rows('תקופות'): PER[str(p['מזהה'])].append(p)
# population by census year (sheet אוכלוסייה); rows marked לבדיקה, or counted together with a neighbour, stay in the workbook only
POP=collections.defaultdict(list); REL=collections.defaultdict(list)
for r in (rows('אוכלוסייה') if 'אוכלוסייה' in wb.sheetnames else []):
    if 'לבדיקה' in str(r['הערה']) or 'סמוך' in str(r['הערה']): continue
    POP[str(r['מזהה'])].append([int(r['שנה']),int(r['סך הכול'])])
    if r['תת קבוצה']: REL[str(r['מזהה'])].append([int(r['שנה']),r['תת קבוצה'],r['בעיקר']])
out=[]
K={'שם באנגלית':'en','קבוצת אוכלוסייה':'g','תת קבוצה':'sg','בעיקר':'sm','אוכלוסייה':'p','אוכלוסייה בעת הפינוי':'pe','מחוז':'d','נפה':'f',
   'מעמד מוניציפלי':'m','רשות / מועצה':'k','השתייכות ארגונית':'o',"גובה (מ')":'h','אזור':'area','ערך בוויקיפדיה':'wiki',
   'דרגת רשות (רש"פ)':'pd','רשות מקומית (רש"פ)':'pa','מחוז (רש"פ)':'pg'}
for pl in rows('מקומות'):
    pid=str(pl['מזהה']); o={'id':pid,'n':pl['שם'],'lat':float(pl['קו רוחב']),'lon':float(pl['קו אורך'])}
    for c,k in K.items():
        if pl.get(c,'')!='': o[k]=pl[c]
    if pl['שנת ייסוד']!='': o['y']=int(pl['שנת ייסוד'])
    if pid in POP: o['pop']=sorted(POP[pid])
    if pid in REL and o.get('g')=='לא יהודי': o['rel']=sorted(REL[pid])   # sub-group as counted in that year
    if pl['כוכבית']: o['ys']=1
    if pl['הערה לשנת ייסוד']: o['yn']=pl['הערה לשנת ייסוד']
    if pl['להסתיר בתצוגת היום']: o['hide']=1
    if pl['ישראלי']!='': o['il']=0 if pl['ישראלי']=='לא' else int(pl['ישראלי'])   # 0 = never Israeli, year = Israeli from then
    ps=sorted(PER.get(pid,[]),key=lambda p:p['משנה'] if p['משנה']!='' else 0)
    if not ps: ERR.append((pl['שם'],'','אין תקופות')); continue
    per=[]
    for p in ps:
        q={'a':num(p['משנה']),'b':num(p['עד שנה']),'t':types(p),'n':p['שם בתקופה'] or None,'note':p['הערה'] or None}
        if p['קו רוחב']!='': q['lat']=float(p['קו רוחב']); q['lon']=float(p['קו אורך'])
        if p['מצב']=='חלק מיישוב אחר': q['x']=1; q['into']=p['חלק מ־'] or None
        elif p['מצב'] not in ('קיים',''): ERR.append((pl['שם'],p['משנה'],'מצב לא מוכר: '+p['מצב']))
        per.append(q)
    last=per[-1]
    o['t']=last['t']
    if last['b'] is not None: o['gone']=True              # no open period: does not exist today
    elif last.get('x'): o['x']=1
    if last['a'] is None: o['unk']=1                       # start unknown: today's map only
    else: o['per']=per
    if 'y' not in o and per[0]['a'] is not None and per[0]['a']<=1800 and not o.get('yn'): o['yn']='ותיק (לפני 1870)'
    out.append(o)
for e in ERR: print('ERROR',*e)
c=collections.Counter(t for o in out if not o.get('gone') for t in o['t'].split(', '))
print(len(out),'places;',sum(1 for o in out if o.get('gone')),'not existing today;',dict(c))
json.dump({'year':'2024','rows':out},open(os.path.join(HERE,'data.json'),'w'),ensure_ascii=False,separators=(',',':'))
