import pandas as pd, json, math, sys
df=pd.read_excel(sys.argv[1],sheet_name='יישובים')
popcol=[c for c in df.columns if c.startswith('אוכלוסייה')][0]
M={'סמל יישוב':'id','שם יישוב':'n','שם באנגלית':'en','סוג יישוב':'t','עירוני / כפרי':'u','קבוצת אוכלוסייה':'g',popcol:'p',
   'שנת ייסוד':'y','הערה לשנת ייסוד':'yn','מחוז':'d','נפה':'f','מעמד מוניציפלי':'m','רשות / מועצה':'k',
   'השתייכות ארגונית':'o',"גובה ממוצע (מ')":'h','קו רוחב':'lat','קו אורך':'lon'}
out=[]
for _,row in df.iterrows():
    o={}
    for c,k in M.items():
        v=row[c]
        if isinstance(v,float) and math.isnan(v): continue
        if k in('id','p','y','h'): v=int(v)
        o[k]=v
    out.append(o)
import csv
per={}
for r in csv.DictReader(open('/home/claude/build/periods.csv',encoding='utf-8')):
    q={'a':int(r['משנה']),'b':int(r['עד שנה']) if r['עד שנה'] else None,'t':r['סוג יישוב בתקופה'],'n':r['שם בתקופה'] or None,'note':r['הערה'] or None}
    if r['קו רוחב']: q['lat']=float(r['קו רוחב']); q['lon']=float(r['קו אורך'])
    per.setdefault(r['שם יישוב'],[]).append(q)
def chain(ps):
    a=ps[-1]['a']
    for q in reversed(ps[:-1]):
        if q['b'] is not None and q['b']>=a: a=q['a']
        else: break
    return a
for o in out:
    if o['n'] in per:
        o['per']=per[o['n']]
        if (o.get('yn') or '').startswith('*'): o['ys']=1
for r in csv.DictReader(open('/home/claude/build/gone.csv',encoding='utf-8')):
    ps=per[r['שם יישוב']]; last=ps[-1]; gone=last['b'] is not None
    o={'n':r['שם יישוב'],'t':last['t'],'g':r['קבוצת אוכלוסייה'],'lat':float(r['קו רוחב']),'lon':float(r['קו אורך']),'per':ps,'area':r['אזור'],
       'y':(ps[0]['a'] if gone else chain(ps)),'gone':gone,'wiki':r['ערך בוויקיפדיה']}
    if r['אוכלוסייה בעת הפינוי']: o['pe']=int(r['אוכלוסייה בעת הפינוי'])
    if o['y'] is not None and o['y']<=1800: o['y']=None; o['yn']='ותיק (לפני 1870)'
    out.append(o)

# ---------- sub-groups (user, Dec 2026): CBS 2022 census, threshold 65%, "traditional" counts as mixed ----------
# census2022_relig.txt: delta-coded locality codes + class. Religion: J/M/C/E/O = that religion >=65%; a/b/c/d/o = mixed, main Jews/Muslims/
# Christians/Druze/other. Lifestyle (Jewish localities): H/D/R = secular/religious/haredi >=65%; X/Y/Z/W = mixed, main secular/traditional/
# religious/haredi. Built from "Summarized file of broad geographical units - census 2022" (percentages) and, for localities missing there,
# "Selected data, by localities and statistical areas - the 2022 Census" (main value; mixed when statistical areas disagree).
import re
CEN={}; p0=0
for x in open('/home/claude/build/census2022_relig.txt').read().strip().split(','):
    m=re.match(r'(\d+)(.*)',x); p0+=int(m.group(1)); CEN[p0]=m.group(2)
LIFE={'H':'חילוני','D':'דתי','R':'חרדי'}; LMAIN={'X':'חילוני','Y':'מסורתי','Z':'דתי','W':'חרדי'}
REL={'M':'סוני','C':'נוצרי','E':'דרוזי'}; RMAIN={'a':'יהודי','b':'מוסלמי','c':'נוצרי','d':'דרוזי','o':'אחר','J':'יהודי','M':'מוסלמי','C':'נוצרי','E':'דרוזי','O':'אחר'}
# Bedouin localities: CBS type "שבט בדואי" + Hebrew Wikipedia category "יישובים בדואיים בישראל"; Circassian / Shia by hand (user)
BEDOUIN_WIKI="""א-סייד|אבו קרינאת|אבו תלול|אבטין|אום בטין|אל-פורעה|ביר אל-מכסור|ביר הדאג'|בסמת טבעון|ג'נאביב|ד'הרה|דמיידה|ואדי אל-חמאם|ואדי אל-נעם|זבארגה|זרזיר|ח'וואלד|ח'שם זנה|חוסנייה|חורה|חמדון|טובא-זנגרייה|טייבה (בגליל)|כוחלה|כמאנה|כסייפה|כעביה-טבאש-חג'אג'רה|לקייה|מכחול|מנשית זבדה|סוואעד חמירה|סלאמה|סעווה|עוזייר|ערב א-נעים|ערב א-רמאדין|ערב אל סמניה|ערב אל-עראמשה|ערערה בנגב|קבועה|קודייראת א-צאנע|קסר א-סיר|ראס אל-עין|ראס עלי|רהט|רומת אל-הייב|רכמה|שבלי – אום אל-גנם|שגב שלום|תל שבע|תראבין א-צאנע""".split('|')
norm=lambda t:re.sub(r"[\s\-–'׳\"()]|יישוב|הגליל|בגליל|בנגב|נגב",'',t).replace('יי','י').replace('וו','ו')
BED={norm(x) for x in BEDOUIN_WIKI}
BED|={norm(x) for x in ['אבו קורינאת (יישוב)','אל סייד','כחלה','סלמה','ערב אל נעים','עראמשה','קצר א-סר','רומת הייב',"דריג'את"]}   # same places, CBS spelling
SUNNI_MERGED={'מוסמוס','זלפה','מושיירפה','סאלם','ביאדה','ברטעה','עין א-סהלה','מועאוויה'}   # Wadi Ara villages (merged 1996), like their councils
CIRC={'כפר כמא','ריחאניה','ריחאנייה'}; SHIA={"ע'ג'ר"}
matched=set()
for o in out:
    c=CEN.get(o.get('id')); g=o.get('g'); sg=sm=None
    if g=='יהודי':
        L=(c or '')[1:]
        if L in LIFE: sg=LIFE[L]
        elif L in LMAIN: sg='מעורב'; sm=LMAIN[L]
        elif (o.get('o') or '') in ('הפועל המזרחי','הקיבוץ הדתי'): sg='דתי'          # not in the census: organisational movement (CBS)
        elif (o.get('o') or '')=='פועלי אגודת ישראל': sg='חרדי'
    elif g=='לא יהודי':
        R=(c or '')[:1]
        if R in REL: sg=REL[R]
        elif R in RMAIN: sg='מעורב'; sm=RMAIN[R]
        if o['n'] in SUNNI_MERGED: sg='סוני'
        if o['n'] in SHIA: sg,sm='שיעי',None
        elif o['n'] in CIRC: sg,sm="צ'רקסי",None
        elif 'שבט בדואי' in (o.get('t') or '') or norm(o['n']) in BED:
            if sg in (None,'סוני'): sg='בדואי'; matched.add(norm(o['n']))
    elif g=='מעורב' and c: sm=RMAIN.get(c[:1])
    if sg: o['sg']=sg
    if sm: o['sm']=sm
import collections
print('sub-groups:',collections.Counter((o.get('g'),o.get('sg')) for o in out if not o.get('gone')))

# ---------- type classification (user, Dec 2026) ----------
# Primary (size / status): עיר / מועצה מקומית / יישוב (Jewish, not city or council) / כפר (non-Jewish, not city or council).
# Secondary: קיבוץ (+קיבוץ דתי / קיבוץ תק"מ / קיבוץ שומר צעיר), מושב (+מושב דתי / מושב שיתופי), התנחלות, שבט בדואי,
# מושבה (+מושבת ברון / מושבת יק"א), יישוב מוסדי, היאחזות נח"ל.  Removed: מאחז, ללא אוכלוסייה רשומה, אוחד ליישוב אחר
# (a merged period gets x=1 and keeps the types of the period before it).
SEC=['קיבוץ','קיבוץ דתי','קיבוץ תק"מ','קיבוץ שומר צעיר','מושב','מושב דתי','מושב שיתופי','התנחלות','שבט בדואי',
     'מושבה','מושבת ברון','מושבת יק"א','יישוב מוסדי','היאחזות נח"ל','מעברה']
OLD2SEC={'מעברה':['מעברה'],'קיבוץ':['קיבוץ'],'מושב':['מושב'],'מושב שיתופי':['מושב','מושב שיתופי'],'התנחלות':['התנחלות'],'מאחז':['התנחלות'],
         'שבט בדואי':['שבט בדואי'],'מושבה':['מושבה'],'מושבת ברון':['מושבה','מושבת ברון'],'מושבת יק"א':['מושבה','מושבת יק"א'],
         'יישוב מוסדי':['יישוב מוסדי'],'היאחזות נח"ל':['היאחזות נח"ל']}
NOPOP={'גבעת שמש':['יישוב מוסדי'],'עין כרם-בי"ס חקלאי':['יישוב מוסדי'],'צופייה':['יישוב מוסדי'],'שלווה במדבר':['יישוב מוסדי']}  # Wikipedia
nk=lambda t:re.sub(r'\s*\((קיבוץ|יישוב)\)','',t).replace('-',' ').replace('  ',' ').replace('יי','י').strip()
ARTZI={nk(x) for x in open('/home/claude/build/artzi_wiki.txt',encoding='utf-8').read().strip().split('|')}
REL_MOSHAV={'הפועל המזרחי','פועלי אגודת ישראל','הקיבוץ הדתי'}; REL_KIB={'הקיבוץ הדתי','פועלי אגודת ישראל'}
DOUBT=[]; artzi_hit=set()
BOTH_PRIM={'נווה שלום':'כפר'}   # Jewish-Arab village: both (user)
def classify(tok,o,today=False):
    tok=[t.strip() for t in tok.split(',') if t.strip()]
    if today and o.get('m')=='עירייה': prim='עיר'
    elif today and o.get('m')=='מועצה מקומית': prim='מועצה מקומית'
    elif 'עיר' in tok: prim='עיר'
    elif 'יישוב עירוני' in tok: prim='מועצה מקומית'
    elif 'כפר' in tok or o.get('g')=='לא יהודי': prim='כפר'
    else: prim='יישוב'
    sec=[]
    for t in tok: sec+=OLD2SEC.get(t,[])
    if 'ללא אוכלוסייה רשומה' in tok: sec+=NOPOP.get(o['n'],[])
    org=o.get('o') or ''
    if 'קיבוץ' in sec:
        if org in REL_KIB: sec.append('קיבוץ דתי')
        elif nk(o['n']) in ARTZI: sec.append('קיבוץ שומר צעיר'); artzi_hit.add(nk(o['n']))
        elif org=='התנועה הקיבוצית': sec.append('קיבוץ תק"מ')
    if 'מושב' in sec and org in REL_MOSHAV: sec.append('מושב דתי')
    if 'מושבה' in sec and 'מושב' in sec:
        sec=[t for t in sec if not t.startswith('מושב ') and t!='מושב']
        if today: DOUBT.append((o['n'],'הלמ"ס: מושב; ויקיפדיה/היסטוריה: מושבה → מושבה'))
    sec=sorted(set(sec),key=SEC.index)
    if o['n'] in BOTH_PRIM: prim=prim+', '+BOTH_PRIM[o['n']]
    return ', '.join([prim]+sec)
for o in out:
    o['t0']=o.get('t')
    if o.get('per'):
        prev=None
        for p in o['per']:
            if p['t'].startswith('אוחד ליישוב אחר'): p['x']=1; p['t']=prev or classify('',o)
            else:
                p['t']=classify(p['t'],o); prev=p['t']
        # a moshava stays a moshava after becoming a local council (not after becoming a city)
        mos=[s for s in SEC[9:12] if any(s in q['t'] for q in o['per'])]
        if mos:
            for p in o['per']:
                if p['t'].startswith('מועצה מקומית') and 'מושבה' not in p['t']: p['t']=', '.join([p['t']]+mos)
    if o.get('gone'):
        o['t']=o['per'][-1]['t']
        if o['per'][-1].get('x'): o['x']=1
    elif o['t0']=='אוחד ליישוב אחר' or (o['t0'] or '').startswith('אוחד'):
        o['x']=1; o['t']=o['per'][-1]['t'] if o.get('per') else classify('',o)
    else:
        o['t']=classify(o['t0'] or '',o,today=True)
        if o.get('per') and o['per'][-1]['b'] is None:
            last=o['per'][-1]['t']
            if last.split(',')[0]!=o['t'].split(',')[0]: DOUBT.append((o['n'],'תקופה אחרונה "%s" מול היום "%s"'%(last,o['t'])))
            if 'מושבה' in last and 'מושבה' not in o['t'] and not o['t'].startswith('עיר'):
                tt=[t for t in o['t'].split(', ') if t not in ('מושב','מושב דתי','מושב שיתופי')]
                if len(tt)<len(o['t'].split(', ')): DOUBT.append((o['n'],'הלמ"ס: מושב; בהיסטוריה: מושבה → מושבה'))
                o['t']=', '.join(tt+[s for s in SEC[9:12] if s in last])
    if o.get('g')=='מעורב' and not o['t'].startswith(('עיר','מועצה')) and o['n'] not in BOTH_PRIM: DOUBT.append((o['n'],'קבוצה מעורבת → '+o['t']))
    if (o['t0'] or '').startswith('ללא אוכלוסייה') and o['n'] not in NOPOP and 'התנחלות' not in o['t']: DOUBT.append((o['n'],'ללא אוכלוסייה רשומה → '+o['t']))
    del o['t0']
print('artzi not matched:',sorted(ARTZI-artzi_hit))
print('types:',collections.Counter(t for o in out for t in o['t'].split(', ')))
print('period types:',collections.Counter(t for o in out for p in o.get('per',[]) for t in p['t'].split(', ')))
for d in DOUBT: print('DOUBT',*d)

json.dump({'year':popcol.split()[-1],'rows':out},open('data.json','w'),ensure_ascii=False,separators=(',',':'))
print(len(out))
