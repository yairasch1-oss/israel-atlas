import openpyxl, sys
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
from itm import itm2wgs
src=openpyxl.load_workbook(sys.argv[1],read_only=True).worksheets[0]
rows=list(src.iter_rows(values_only=True)); h=rows[0]; ix={k:i for i,k in enumerate(h)}
g=lambda r,k:r[ix[k]]
POP=[k for k in h if k.startswith('סך הכל אוכלוסייה')][0]; YEAR=POP.split()[-1]
fb={}
if len(sys.argv)>3:
    rr=list(openpyxl.load_workbook(sys.argv[3],read_only=True).worksheets[0].iter_rows(values_only=True)); fi={k:i for i,k in enumerate(rr[0])}
    fb={r[fi['סמל יישוב']]:r[fi['קואורדינטות']] for r in rr[1:] if r[fi['קואורדינטות']]}
coord_fb=[]
TYPE={191:'מושב',192:'מושב שיתופי',193:'קיבוץ',310:'מושב',320:'מושב שיתופי',330:'קיבוץ',340:'יישוב מוסדי',
      350:'יישוב כפרי',370:'יישוב קהילתי',440:'יישוב מוסדי',450:'כפר',460:'שבט בדואי',510:'ללא אוכלוסייה רשומה'}
REL={1:'יהודי',2:'לא יהודי',3:'לא יהודי',4:'מעורב'}   # Bedouin tribes (code 3) count as לא יהודי (user)
REGIONAL_URBAN={'צור משה':'מושב','עתלית':'יישוב כפרי','קיסריה':'יישוב כפרי'}   # the rest of the 2,000+ Jewish localities in regional councils are יישוב קהילתי
ORG={1:'תנועת המושבים',2:'הפועל המזרחי',3:'הקיבוץ הדתי',8:'פועלי אגודת ישראל',15:'התנועה הקיבוצית'}
out=[]; dropped=[]
for r in rows[1:]:
    t=g(r,'צורת יישוב שוטפת')
    if t in (520,530): continue
    name=g(r,'שם יישוב').strip()
    if name.startswith('מחנה') and name.endswith('*'): dropped.append(name); continue
    status=g(r,'שם מעמד מונציפאלי') or ''
    if t<300: typ='עיר' if status=='עירייה' else ('יישוב עירוני' if t<191 or 250<=t else TYPE[t])
    else: typ=TYPE.get(t,'')
    # CBS gives an "urban" code to every locality of 2,000+ residents, even inside a regional council. Such a locality is not an urban
    # locality (user, Dec 2026): non-Jewish → כפר; Jewish → its real form (Hebrew Wikipedia lead sentence), mostly יישוב קהילתי.
    if typ=='יישוב עירוני' and status.startswith('מועצה אזורית'):
        typ='כפר' if g(r,'דת יישוב')!=1 else REGIONAL_URBAN.get(name,'יישוב קהילתי')
    urban='עירוני' if t<300 else 'כפרי'
    if status.startswith('מועצה אזורית'): mstat,council='חלק ממועצה אזורית',status.replace('מועצה אזורית','').strip()
    elif status in('עירייה','מועצה מקומית'): mstat,council=status,name
    else: mstat,council=status or 'ללא מעמד מוניציפלי',''
    nafa=g(r,'שם נפה'); dist=g(r,'שם מחוז')
    region='יהודה ושומרון' if dist=='אזור יהודה ושומרון' else ('רמת הגולן' if nafa=='גולן' else 'ישראל')
    fy=g(r,'שנת ייסוד'); fnote=''
    if isinstance(fy,str): fnote='ותיק (לפני 1870)'; fy=None
    elif fy is None: fnote='ותיק (לפני 1870)' if typ!='ללא אוכלוסייה רשומה' else 'לא ידוע — להשלמה'
    c=str(g(r,'קואורדינטות') or '')
    if not c and g(r,'סמל יישוב') in fb: c=str(fb[g(r,'סמל יישוב')]); coord_fb.append(name)
    lat,lon=itm2wgs(int(c[:6]),int(c[6:])) if len(c)==12 else (None,None)
    org=g(r,'השתייכות ארגונית'); orgs=ORG.get(org, f'קוד {org}' if org else '')
    types=[typ] if typ else []
    if typ=='מושב שיתופי': types=['מושב','מושב שיתופי']
    if region=='יהודה ושומרון': types.append('התנחלות')
    typ=', '.join(types)
    out.append([g(r,'סמל יישוב'),name,g(r,'שם יישוב באנגלית'),typ,urban,REL.get(g(r,'דת יישוב'),'יהודי'),
        g(r,POP),g(r,'יהודים ואחרים'),g(r,'ערבים'),fy,fnote,dist,nafa,mstat,council,orgs,
        g(r,'גובה ממוצע'),round(lat,6) if lat else None,round(lon,6) if lon else None,None,None])
import csv, urllib.parse
H=['סמל יישוב','שם יישוב','שם באנגלית','סוג יישוב','עירוני / כפרי','קבוצת אוכלוסייה','אוכלוסייה '+YEAR,'יהודים ואחרים','ערבים',
   'שנת ייסוד','הערה לשנת ייסוד','מחוז','נפה','מעמד מוניציפלי','רשות / מועצה','השתייכות ארגונית','גובה ממוצע (מ\')',
   'קו רוחב','קו אורך','קרוי על שם אדם','מקור השם']
SUP={r['שם יישוב']:r for r in csv.DictReader(open('/home/claude/build/supplements_years.csv',encoding='utf-8'))}
sup_used=[]
for o in out:
    r=SUP.get(o[1])
    if r and o[9] is None:
        o[9]=int(r['שנת ייסוד']); note='ויקיפדיה: '+r['ערך בוויקיפדיה']
        if r['הערה']: note+=' — '+r['הערה']
        o[10]=note; sup_used.append(o[1])
# overrides
for r in csv.DictReader(open('/home/claude/build/overrides.csv',encoding='utf-8')):
    for o in out:
        if o[1]==r['שם יישוב']: o[H.index(r['עמודה'])]=r['ערך']
# periods: founding year = start of the current continuous chain of periods (outpost → kibbutz counts as one chain; a gap starts a new one)
def chain_start(ps):
    a=int(ps[-1]['משנה'])
    for q in reversed(ps[:-1]):
        if q['עד שנה'] and int(q['עד שנה'])>=a: a=int(q['משנה'])
        else: break
    return a
def same_place_name(ps):  # same place throughout, and the period before every gap carries the same name
    if any(q['קו רוחב'] for q in ps): return False
    for i in range(len(ps)-1):
        gap = not ps[i]['עד שנה'] or int(ps[i]['עד שנה'])<int(ps[i+1]['משנה'])
        if gap and ps[i]['שם בתקופה']: return False
    return True
STAR=set()
import json
EXT=json.load(open('/home/claude/build/extra_types.json',encoding='utf-8'))
for o in out:
    if o[1] in EXT and EXT[o[1]] not in o[3]: o[3]=o[3]+', '+EXT[o[1]]
PER=list(csv.DictReader(open('/home/claude/build/periods.csv',encoding='utf-8')))
for o in out:
    ps=[p for p in PER if p['שם יישוב']==o[1]]
    if ps:
        c=chain_start(ps)
        if c!=int(ps[0]['משנה']) and same_place_name(ps):   # gap, but same place and name → original year with *
            o[9]=int(ps[0]['משנה']); STAR.add(o[1]); o[10]='* היו הפסקות ביישוב (באותו מקום ובאותו שם) — ראו גיליון "תקופות"'
        elif c<=1800:                                    # chain reaches back to "old" (before 1870): keep it as ותיק
            o[9]=None; o[10]='ותיק (לפני 1870) — ראו גיליון "תקופות"'
        else:
            o[9]=c; o[10]='יישוב עם כמה תקופות — ראו גיליון "תקופות"'
out.sort(key=lambda x:x[1])
wb=openpyxl.Workbook(); ws=wb.active; ws.title='יישובים'; ws.sheet_view.rightToLeft=True
F='Arial'; hdr=PatternFill('solid',fgColor='1F2937'); todo=PatternFill('solid',fgColor='FFF2CC')
ws.append(H)
for row in out: ws.append(row)
n=len(out)+1
for c in ws[1]:
    c.font=Font(name=F,bold=True,color='FFFFFF'); c.fill=hdr; c.alignment=Alignment(horizontal='center',vertical='center',wrap_text=True)
for col in (20,21):
    ws.cell(1,col).fill=PatternFill('solid',fgColor='B45309')
    for r in range(2,n+1): ws.cell(r,col).fill=todo
for row in ws.iter_rows(min_row=2):
    for c in row: c.font=Font(name=F)
for col in (7,8,9): 
    for r in range(2,n+1): ws.cell(r,col).number_format='#,##0'
for col in (1,10,17):
    for r in range(2,n+1): ws.cell(r,col).number_format='0'
for r in range(2,n+1):
    if ws.cell(r,2).value in STAR: ws.cell(r,10).number_format='0"*"'   # still a number, shows 1943*
for col in (18,19):
    for r in range(2,n+1): ws.cell(r,col).number_format='0.000000'
W=[10,24,24,22,11,14,13,13,10,10,18,16,14,18,20,18,11,11,11,16,24]
for i,w in enumerate(W,1): ws.column_dimensions[get_column_letter(i)].width=w
ws.row_dimensions[1].height=32; ws.freeze_panes='C2'
tab=Table(displayName='Yishuvim',ref=f'A1:{get_column_letter(len(H))}{n}')
tab.tableStyleInfo=TableStyleInfo(name='TableStyleLight1',showRowStripes=True); ws.add_table(tab)

d=wb.create_sheet('מילון עמודות'); d.sheet_view.rightToLeft=True
D=[('עמודה','מה יש בה','מקור'),
('סמל יישוב','מזהה קבוע של הלמ"ס. המפתח לחיבור כל דאטה עתידית — לא לשנות','למ"ס'),
('שם יישוב / שם באנגלית','השם הרשמי','למ"ס'),
('סוג יישוב','אפשר כמה ערכים מופרדים בפסיק, למשל "קיבוץ, התנחלות". ערכים: עיר, יישוב עירוני, קיבוץ, מושב, מושב שיתופי, יישוב קהילתי, יישוב כפרי, כפר, יישוב מוסדי, שבט בדואי, התנחלות. לתקופות היסטוריות (בגיליון "תקופות") אפשר גם: מושבה, מושבת ברון, מושבת יק"א, מעברה, היאחזות נח"ל, מאחז. הערך הראשון הוא הסוג הראשי (קובע את הצבע במפה)','למ"ס (קוד "צורת יישוב"); "התנחלות" = יישובי מחוז יהודה ושומרון; מושב שיתופי מסומן גם כמושב'),
('עירוני / כפרי','עירוני = 2,000 תושבים ומעלה לפי הגדרת הלמ"ס','למ"ס'),
('קבוצת אוכלוסייה','יהודי / לא יהודי / מעורב (שבטים בדואים נכללים ב"לא יהודי")','למ"ס (קוד "דת יישוב"). ביישובים בלי נתון (בעיקר חדשים) הוגדר "יהודי" לפי החלטת הפרויקט'),
('אוכלוסייה '+YEAR,'סך התושבים. ריק ביישובים שאין להם נתון (שבטים, יישובים חדשים)','למ"ס'),
('יהודים ואחרים / ערבים','פילוח האוכלוסייה','למ"ס'),
('שנת ייסוד','מספר. ריק כשאין נתון — ראו "הערה לשנת ייסוד"','למ"ס'),
('הערה לשנת ייסוד','"ותיק (לפני 1870)" = ירושלים, חיפה, טבריה, צפת, וכל יישוב שהלמ"ס לא נותנת לו שנה (בעיקר כפרים ערביים ושבטים בדואיים). "לא ידוע — להשלמה" = יישובים חדשים שעוד אין עליהם נתונים','למ"ס + החלטת הפרויקט'),
('מחוז / נפה','החלוקה המנהלית','למ"ס'),
('מעמד מוניציפלי / רשות / מועצה','עירייה, מועצה מקומית, או חלק ממועצה אזורית (ושם המועצה)','למ"ס'),
('השתייכות ארגונית','תנועת התיישבות (בקיבוצים ומושבים). קודים שעוד לא תורגמו מסומנים "קוד N"','למ"ס'),
('גובה ממוצע','במטרים מעל פני הים','למ"ס'),
('קו רוחב / קו אורך','WGS84 — מומר מקואורדינטות רשת ישראל (ITM) של הלמ"ס. דיוק של כמה מטרים','מחושב'),
('קרוי על שם אדם','למילוי (צהוב): כן / לא','בשלב הבא'),
('מקור השם','למילוי (צהוב): למשל "שם מקראי", "על שם אדם", "שם ערבי", "תרגום שם ערבי"','בשלב הבא'),
]
for row in D: d.append(row)
for c in d[1]: c.font=Font(name=F,bold=True,color='FFFFFF'); c.fill=hdr
for row in d.iter_rows(min_row=2):
    for c in row: c.font=Font(name=F); c.alignment=Alignment(wrap_text=True,vertical='top')
d.column_dimensions['A'].width=30; d.column_dimensions['B'].width=80; d.column_dimensions['C'].width=28
d.append([]); d.append(['מקרא צבעים']); d.cell(d.max_row,1).font=Font(name=F,bold=True)
d.append(['עמודה צהובה','עמודות שממלאים ידנית / בשלבים הבאים']); d.cell(d.max_row,1).fill=todo
for c in d[d.max_row]: c.font=Font(name=F)

p=wb.create_sheet('תקופות'); p.sheet_view.rightToLeft=True
PH=['שם יישוב','שם בתקופה','משנה','עד שנה','סוג יישוב בתקופה','קו רוחב','קו אורך','הערה','מקור']; p.append(PH)
for r in PER: p.append([r['שם יישוב'],r['שם בתקופה'] or None,int(r['משנה']),int(r['עד שנה']) if r['עד שנה'] else None,r['סוג יישוב בתקופה'],float(r['קו רוחב']) if r['קו רוחב'] else None,float(r['קו אורך']) if r['קו אורך'] else None,r['הערה'],r['מקור']])
for c in p[1]: c.font=Font(name=F,bold=True,color='FFFFFF'); c.fill=hdr
for row in p.iter_rows(min_row=2):
    for c in row: c.font=Font(name=F)
for col,w in zip('ABCDEFGHI',[16,16,9,9,26,10,10,44,34]): p.column_dimensions[col].width=w
p.append([]); p.append(['איך זה עובד: כל שורה היא תקופה שבה היישוב התקיים. "עד שנה" ריק = קיים היום. "קו רוחב/אורך" ריקים = אותו מיקום כמו היום (מלאים כשהיישוב עמד במקום אחר באותה תקופה). "שם בתקופה" ריק = אותו שם כמו היום (למשל היאחזות נח"ל שקיבלה שם אחר כשהפכה לקיבוץ: שתי שורות רצופות, כל אחת עם השם והסוג שלה). "שנת ייסוד" בגיליון הראשי = תחילת התקופה הנוכחית. באנימציה היישוב מופיע ונעלם לפי התקופות.'])
p.cell(p.max_row,1).font=Font(name=F,italic=True,color='666666')
gsh=wb.create_sheet('יישובים שאינם קיימים',1); gsh.sheet_view.rightToLeft=True
GONE=list(csv.DictReader(open('/home/claude/build/gone.csv',encoding='utf-8')))
GH=['שם יישוב','אזור','קבוצת אוכלוסייה','סוג יישוב (בתקופה האחרונה)','שנת הקמה','שנת סיום','אוכלוסייה בעת הפינוי','קו רוחב','קו אורך','ערך בוויקיפדיה']; gsh.append(GH)
for r in GONE:
    ps=[x for x in PER if x['שם יישוב']==r['שם יישוב']]
    gsh.append([r['שם יישוב'],r['אזור'],r['קבוצת אוכלוסייה'],ps[-1]['סוג יישוב בתקופה'],int(ps[0]['משנה']),int(ps[-1]['עד שנה']) if ps[-1]['עד שנה'] else None,
        int(r['אוכלוסייה בעת הפינוי']) if r['אוכלוסייה בעת הפינוי'] else None,float(r['קו רוחב']),float(r['קו אורך']),r['ערך בוויקיפדיה']])
for c in gsh[1]: c.font=Font(name=F,bold=True,color='FFFFFF'); c.fill=hdr; c.alignment=Alignment(wrap_text=True,vertical='center')
for row in gsh.iter_rows(min_row=2):
    for c in row: c.font=Font(name=F)
for col,w in zip('ABCDEFGHIJ',[14,16,12,26,9,9,11,10,10,24]): gsh.column_dimensions[col].width=w
gsh.freeze_panes='B2'
gsh.append([]); gsh.append(['יישובים שהיו ואינם עוד. התקופות של כל אחד מהם (כולל הקמה מחדש) נמצאות בגיליון "תקופות". "שנת סיום" ריקה = הוקם מחדש וקיים שוב.'])
gsh.cell(gsh.max_row,1).font=Font(name=F,italic=True,color='666666')
s=wb.create_sheet('מקורות והערות'); s.sheet_view.rightToLeft=True
S=[('מקור',f'הלשכה המרכזית לסטטיסטיקה — קובץ יישובים {YEAR} (bycode{YEAR}.xlsx)'),
('קישור',f'https://www.cbs.gov.il/he/publications/doclib/2019/ishuvim/bycode{YEAR}.xlsx'),
('רישיון','רישיון משתמש קצה של הלמ"ס — מותר שימוש ופרסום עם ציון המקור'),
('מספר יישובים בקובץ',len(out)),
('מה הוצא','אזורים סטטיסטיים מחוץ ליישובים (קוד 530), אזורי תעשייה ותעסוקה (קוד 520), ומחנות צבא: '+', '.join(dropped)),
('מה חסר','יישובים לא מוכרים (בעיקר כפרים בדואיים בנגב), מאחזים, יישובים שהוקמו לאחרונה, ויישובים פלסטיניים בשטחי הרשות'),
('עדכון','הלמ"ס מפרסמת קובץ חדש פעם בשנה. בכל עדכון מריצים את סקריפט הבנייה על הקובץ החדש; סמל היישוב נשאר קבוע'),
('קואורדינטות משלימות','לשבטים הבדואיים אין קואורדינטות בקובץ '+YEAR+', והן נלקחו מקובץ 2024: '+', '.join(coord_fb)),
('שנות ייסוד מוויקיפדיה',f'{len(sup_used)} יישובים שאין להם שנת ייסוד בלמ"ס קיבלו שנה מוויקיפדיה העברית (שם הערך מופיע בעמודה "הערה לשנת ייסוד"). הרשימה נשמרת בקובץ supplements_years.csv ומוחלת מחדש בכל עדכון'),
('יישובים חדשים','יישובים שנוספו השנה מופיעים כ"ללא אוכלוסייה רשומה": עדיין אין להם אוכלוסייה, שנת ייסוד וקבוצת אוכלוסייה בקובץ הלמ"ס'),
]
for row in S: s.append(row)
for row in s.iter_rows():
    row[0].font=Font(name=F,bold=True)
    for c in row[1:]: c.font=Font(name=F); c.alignment=Alignment(wrap_text=True,vertical='top')
s.column_dimensions['A'].width=22; s.column_dimensions['B'].width=100
wb.save(sys.argv[2]); print(len(out), dropped, len(coord_fb), sum(1 for o in out if o[17] is None))
