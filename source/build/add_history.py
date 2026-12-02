# Historical types (moshava / maabara / village → local council → city) and dated renames.
# Sources: Hebrew Wikipedia (article "מושבה" table, full article text of urban localities, dated rename sentences),
# Wikidata P31 start dates. Only tight text matches are used; localities with no reliable date are left as they are.
# Skips localities that already have hand-made periods. Safe to re-run.
import csv, json, openpyxl
B='/home/claude/build/'
PH=['שם יישוב','שם בתקופה','משנה','עד שנה','סוג יישוב בתקופה','קו רוחב','קו אורך','הערה','מקור']
ws=openpyxl.load_workbook(B+'יישובי ישראל - מאגר.xlsx',read_only=True)['יישובים']
H=[c.value for c in next(ws.iter_rows(max_row=1))]
ROWS=[r for r in ws.iter_rows(min_row=2,values_only=True) if r[1]]
BYCODE={int(r[0]):r for r in ROWS}; BYNAME={r[1]:r for r in ROWS}
# codes → [founding type, local-council year, city year]  (Wikipedia full-text matches)
RES=json.loads(open(B+'hist_res.json',encoding='utf-8').read())
RES={int(k):v for k,v in RES.items()}
for k in (4000,1061): RES.pop(k,None)            # Haifa: bad match (old city); נוף הגליל: set by hand below
EXTRA={7900:[None,None,1937],1161:[None,None,1994],1113:[None,2023,None],922:[None,1959,None],1031:[None,None,1996],   # Wikidata
       8300:[None,None,1950],8400:[None,None,1950],8600:[None,1926,1950],8700:[None,1936,1981],7100:[None,1953,1955],
       1061:[None,1963,1974],1020:['מעברה',None,2001],9700:['מושבה',1964,1990]}
for k,v in EXTRA.items(): RES[k]=[v[0] or RES.get(k,[None]*3)[0], v[1] or RES.get(k,[None]*3)[1], v[2] or RES.get(k,[None]*3)[2]]
# moshavot (Wikipedia "מושבה" table): name → (year, baron?)
MOSH={'באר יעקב':(1906,0),'בית גן':(1903,0),'בת שלמה':(1889,1),'גדרה':(1884,0),'זכרון יעקב':(1882,1),'חדרה':(1891,0),'יבנאל':(1901,0),
 'יסוד המעלה':(1883,1),'כפר סבא':(1903,0),'כפר תבור':(1901,0),'כנרת (מושבה)':(1908,0),'מטולה':(1896,1),'מנחמיה':(1901,0),'מצפה':(1908,0),
 'נס ציונה':(1883,0),'מזכרת בתיה':(1883,1),'עתלית':(1903,0),'פתח תקווה':(1878,0),'באר טוביה':(1896,0),'ראש פינה':(1882,1),'ראשון לציון':(1882,1),
 'רחובות':(1890,0),'אבן יהודה':(1932,0),'בנימינה-גבעת עדה':(1922,1),'גן יבנה':(1931,0),'הרצליה':(1924,0),'יקנעם (מושבה)':(1935,0),'כפר אהרון':(1926,0),
 'כפר יונה':(1928,0),'מגדל':(1910,0),'נהריה':(1934,0),'נתניה':(1929,0),'עפולה':(1925,0),'פרדס חנה-כרכור':(1928,1),'קדימה-צורן':(1933,0),
 'קריית אתא':(1925,0),'רעננה':(1922,0),'רמת גן':(1921,0),'רמת השרון':(1923,0),'רמת ישי':(1925,0),'תל מונד':(1929,0),'הוד השרון':(1924,0)}
# dated renames: CBS name → (old name, year changed)
REN={'מזכרת בתיה':('עקרון',1887),'נתיבות':('עזתה',1957),'אור עקיבא':('מעברת קיסרי',1953),'בית שמש':('מעברת הר-טוב',1953),
     'נוף הגליל':('נצרת עילית',2019),'רמת הנשיא טראמפ':('רמת טראמפ',2023),'הוד השרון':('מגדיאל',1964)}
SRC={'הוד השרון':'ויקיפדיה: הוד השרון (איחוד ארבע מושבות ב־1964)'}
OLD=list(csv.DictReader(open(B+'periods.csv',encoding='utf-8'))); HAVE={r['שם יישוב'] for r in OLD}
def P(n,nm,a,b,t,note='',src='ויקיפדיה: '+'{}'): return dict(zip(PH,[n,nm,str(a),'' if b is None else str(b),t,'','',note,src.format(n)]))
new={}; addtype={}; skipped=[]
targets=set(RES)|{int(BYNAME[n][0]) for n in list(MOSH)+list(REN) if n in BYNAME}
for code in targets:
    r=BYCODE.get(code)
    if not r: continue
    n=r[1]; t_now=r[3]; g=r[4] if 'קבוצת אוכלוסייה' not in H else r[H.index('קבוצת אוכלוסייה')]
    if n in HAVE: skipped.append(n); continue
    y=r[9] if isinstance(r[9],int) else None; old=(str(r[10] or '')).startswith('ותיק')
    f,lc,ci=(RES.get(code) or [None,None,None])
    if n in MOSH: f='מושבת ברון' if MOSH[n][1] else 'מושבה'; y=y or MOSH[n][0]
    if f in ('שכונה','עיירת פיתוח','יישוב קהילתי'): f=None
    if t_now.split(',')[0]=='עיר' and old and not ci: continue         # old cities with no dated status change stay cities
    a0=y if y else (1800 if old else None)
    if a0 is None: continue
    if lc and lc<a0: lc=None
    if ci and ci<a0: ci=None
    if lc and ci and lc>=ci: lc=None
    ren=REN.get(n)
    first_end=((ren[1] if ren else None) or lc) if f=='מעברה' else (lc or ci)   # a maabara ends at its rename / local council, never at city status
    early=f or ('כפר' if old and g!='יהודי' else ('יישוב עירוני' if (ci or lc) and not old else None))
    ps=[]
    if early and first_end and first_end>a0:
        ps.append(P(n,'',a0,first_end,early,src=SRC.get(n,'ויקיפדיה: {}')))
        if lc and ci and ci>lc: ps.append(P(n,'',lc,ci,'יישוב עירוני',note='מועצה מקומית'))
        elif ci and first_end<ci: ps.append(P(n,'',first_end,ci,'יישוב עירוני'))
        last=ci or lc or first_end
        ps.append(P(n,'',last,None,t_now,note='הוכרזה כעיר' if ci==last else ('מועצה מקומית' if lc==last else ''),src='למ"ס'))
    elif f in ('מושבה','מושבת ברון') and not first_end:
        if t_now.split(',')[0] not in ('עיר','מושב'): addtype[n]=f        # still a moshava: extra type, no periods
    m=[]                                                                  # merge consecutive periods of the same type
    for p in ps:
        if m and m[-1]['סוג יישוב בתקופה']==p['סוג יישוב בתקופה'] and m[-1]['עד שנה']==p['משנה'] and not p['שם בתקופה']:
            m[-1]=dict(m[-1]); m[-1]['עד שנה']=p['עד שנה']; m[-1]['הערה']=(m[-1]['הערה']+'; '+p['הערה']).strip('; ')
        else: m.append(p)
    ps=m
    if ren and ps:                                                        # split periods at rename year, older name before it
        out=[]
        for p in ps:
            a,b=int(p['משנה']),(int(p['עד שנה']) if p['עד שנה'] else None)
            if a<ren[1] and (b is None or b>ren[1]):
                q=dict(p); q['עד שנה']=str(ren[1]); q['שם בתקופה']=ren[0]; out.append(q)
                q2=dict(p); q2['משנה']=str(ren[1]); out.append(q2)
            else:
                if b is not None and b<=ren[1]: p=dict(p); p['שם בתקופה']=ren[0]
                out.append(p)
        ps=out
    elif ren and not ps and n not in HAVE:
        a=y or 1800
        if a<ren[1]: ps=[P(n,ren[0],a,ren[1],t_now),P(n,'',ren[1],None,t_now,note='שינוי שם',src='למ"ס')]
    if ps: new[n]=ps
out=[r for r in OLD if r['שם יישוב'] not in new]
for n in new: out+=new[n]
with open(B+'periods.csv','w',encoding='utf-8',newline='') as fh:
    w=csv.DictWriter(fh,PH); w.writeheader(); w.writerows(out)
json.dump(addtype,open(B+'extra_types.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
print('localities with new periods:',len(new),'| moshava as extra type:',len(addtype),'| skipped (had periods):',skipped)
for n in ['זכרון יעקב','ראשון לציון','מזכרת בתיה','בית שמש','נוף הגליל','אום אל-פחם','פתח תקווה','רעננה']:
    print(n,[(p['שם בתקופה'],p['משנה'],p['עד שנה'],p['סוג יישוב בתקופה']) for p in new.get(n,[])], addtype.get(n,''))
