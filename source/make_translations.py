# Builds full English and Arabic copies of the master workbook, from the master itself:
# names come from the sheet "תרגום שמות" (by ID), everything else from "תרגום מונחים" (# in a phrase = any number).
# Run after every change to the master:  python3 source/make_translations.py
import os, re, sys, copy, collections
from openpyxl import load_workbook, Workbook
from openpyxl.styles import Font, PatternFill
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(HERE,'translations'); os.makedirs(OUT,exist_ok=True)
wb=load_workbook(os.path.join(HERE,'יישובי ישראל - מאגר.xlsx'),read_only=True)
def rows(n):
    it=wb[n].iter_rows(values_only=True); h=[x for x in next(it)]; return h,[list(r) for r in it if any(v is not None for v in r)]
_,N=rows('תרגום שמות'); _,TM=rows('תרגום מונחים')
MON='ינואר פברואר מרץ אפריל מאי יוני יולי אוגוסט ספטמבר אוקטובר נובמבר דצמבר'.split()
MONL={'en':'January February March April May June July August September October November December'.split(),'ar':'يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر'.split()}
W={'en':dict(aff='Affiliation',src='Name source',mus='Muslims',chr='Christians',dru='Druze',dep='Depopulated',join='merged into {}',site='on the site of the abandoned village of {}',now='',uni='local council uniting {}',merg='merged into {}',with_='merged with {}',he='Hebrew Wikipedia',en='English Wikipedia',ar='Arabic Wikipedia',gm='Google Maps',wd='Wikidata',auto='automatic transliteration, not found in Wikipedia or Google Maps',cbs='CBS',user='editor',sub='Subdistrict',via='via',my='municipality year',sep=', '),
   'ar':dict(aff='الانتماء',src='مصدر الاسم',mus='مسلمون',chr='مسيحيون',dru='دروز',dep='أُخلي من سكانه',join='ضُم إلى {}',site='على أرض قرية {} المهجّرة',now='',uni='مجلس محلي ضم {}',merg='ضُم إلى {}',with_='اتحد مع {}',he='ويكيبيديا العبرية',en='ويكيبيديا الإنجليزية',ar='ويكيبيديا العربية',gm='خرائط غوغل',wd='ويكي بيانات',auto='نقل حرفي آلي، غير موجود في ويكيبيديا أو خرائط غوغل',cbs='دائرة الإحصاء المركزية',user='المحرر',sub='قضاء',via='عبر',my='سنة البلدية',sep='، ')}
SRC={'מפקד המנדט #':('British Mandate census #','تعداد الانتداب البريطاني #'),'סקר הכפרים, אפריל #':('Village Statistics, April #','إحصاءات القرى، أبريل #'),'מפקד ירדן #':('Jordanian census #','التعداد الأردني #'),'מפקד הלמ"ס # (לוי / פרלמן)':('Israeli CBS census # (Levy / Perlmann)','تعداد دائرة الإحصاء الإسرائيلية # (ليفي / بيرلمان)'),'מפקד הרשות הפלסטינית #':('Palestinian census (PCBS) #','التعداد الفلسطيني #'),'למ"ס (bycode#) ותיקונים ידניים':('CBS (bycode#) with manual corrections','دائرة الإحصاء (bycode#) مع تصحيحات يدوية')}
def build(lang):
    L=1 if lang=='ar' else 0; w=W[lang]; miss=collections.Counter()
    name={str(r[0]):r[2+L] for r in N}; byhe={}
    for r in N: byhe.setdefault(re.sub(r'\s*\(.*?\)','',str(r[1])),r[2+L]); byhe[str(r[1])]=r[2+L]
    term={}; phr={}
    for c,h,e,a in TM:
        (phr if '#' in str(h) else term)[str(h)]=[e,a][L]
        if str(c)=='מקום': byhe.setdefault(str(h),[e,a][L])
    for h,v in SRC.items(): phr[h]=v[L]
    pats=[(re.compile('^'+re.escape(h).replace(r'\#',r'(\d+)')+'$'),v) for h,v in phr.items()]
    def P(x):
        x=x.strip()
        for c in (x,re.sub(r'\s*\(.*?\)$','',x),x.replace('־','-')):
            if c in byhe: return byhe[c]
        miss[('place',x)]+=1; return x
    def date(s):
        for i,m in enumerate(MON): s=re.sub(r'\bב?'+m+r'\b',MONL[lang][i],s)
        for a,e,r in (('לא ידוע','unknown','غير معروف'),('תחילת','early','مطلع'),('סוף','late','أواخر'),('אמצע','mid','منتصف'),('לפני','before','قبل'),('אחרי','after','بعد'),(' או ',' or ',' أو '),(' ו־',' and ',' و'),('מבצע בן עמי','Operation Ben-Ami','عملية بن عامي')): s=s.replace(a,(e,r)[L])
        return s
    def seg(s):
        s=s.strip()
        if s in term: return term[s]
        for p,v in pats:
            m=p.match(s)
            if m:
                g=list(m.groups()); return re.sub('#',lambda _:g.pop(0) if g else '#',v)
        m=re.match(r'^התרוקן: (.*)$',s)
        if m: return w['dep']+': '+date(m[1])
        m=re.match(r'^(?:צורפה|צורפו) ל־?(.+?)(?: \(ב־(\d+) (.+)\))?$',s)
        if m: return w['join'].format(P(m[1]))+(f' ({m[2]}: {P(m[3])})' if m[2] else '')
        m=re.match(r'^בשטח הכפר הנטוש (.+)$',s)
        if m: return w['site'].format(P(m[1].replace('־','-')))
        m=re.match(r'^אוחד(?:ה)? ל(.+?)(?: \(ומ־(\d+) (.+)\))?$',s)
        if m: return w['merg'].format(P(m[1]))+(f' ({m[2]}: {P(m[3])})' if m[2] else '')
        m=re.match(r'^אוחדה עם (.+?)(?: ב־(\d+))?$',s)
        if m: return w['with_'].format(P(m[1]))+(f' ({m[2]})' if m[2] else '')
        m=re.match(r'^מועצה מקומית שאיחדה את (.+)$',s)
        if m: return w['uni'].format(w['sep'].join(P(x) for x in re.split(r', | ו(?=[א-ת])',m[1])))
        m=re.match(r'^שיוך: (.+?): (\d+) מוסלמים, (\d+) נוצרים(?:, (\d+) דרוזים)?$',s)
        if m: return f"{w['aff']}: {seg(m[1])}: {m[2]} {w['mus']}{w['sep']}{m[3]} {w['chr']}"+(f"{w['sep']}{m[4]} {w['dru']}" if m[4] else '')
        m=re.match(r'^שיוך: (.+)$',s)
        if m: return w['aff']+': '+seg(m[1])
        m=re.match(r'^מקור השם: (.+)$',s)
        if m: return w['src']+': '+{'ויקיפדיה העברית':w['he'],'גוגל מפות':w['gm'],'ויקינתונים':w['wd']}.get(m[1],w['auto'])
        m=re.match(r'^(.+) — דרך ויקיפדיה האנגלית: (.+)$',s)
        if m: return f"{seg(m[1])} — {w['via']} {w['en']}: {m[2]}"
        for a,b in (('ויקיפדיה האנגלית: ',w['en']),('ויקיפדיה: ',w['he'])):
            if s.startswith(a): return b+': '+s[len(a):]
        if s=='למ"ס': return w['cbs']
        m=re.match(r'^שנת העירייה: (.+)$',s)
        if m: return w['my']+': '+{'ויקיפדיה הערבית':w['ar'],'ויקיפדיה האנגלית':w['en']}.get(m[1],m[1])
        if re.search('[א-ת]',s): miss[('text',s)]+=1
        return s
    def val(col,v,pid):
        if v is None or not isinstance(v,str) or not re.search('[א-ת]',v): return v
        if col in ('שם','שם יישוב'): return name.get(pid,v)
        if col=='ערך בוויקיפדיה': return v
        if col=='שם בתקופה': return byhe.get(v,v)
        if col in ('חלק מ־','רשות מקומית (רש"פ)'): 
            m=re.match(r'^(.+?) \(ומ־(\d+) (.+)\)$',v); return f'{P(m[1])} ({m[2]}: {P(m[3])})' if m else P(v)
        if col=='רשות / מועצה': return term.get(v) or P(v)
        if col=='אזור' and v.startswith('נפת '): return (term.get(v[4:],v[4:])+' '+w['sub']) if lang=='en' else w['sub']+' '+term.get(v[4:],v[4:])
        if col in ('מעמד','אופי'): return w['sep'].join(term.get(x.strip(),x) for x in v.split(','))
        if v in term: return term[v]
        return '; '.join(seg(x) for x in re.split(r'\s*;\s+',v))
    out=Workbook(); out.remove(out.active)
    for sh,t in (('מקומות',('Places','الأماكن')),('תקופות',('Periods','الفترات')),('אוכלוסייה',('Population','السكان'))):
        h,R=rows(sh); ws=out.create_sheet(t[L]); ws.sheet_view.rightToLeft=lang=='ar'
        ws.append([term.get(x,x) for x in h])
        for r in R: ws.append([val(c,v,str(r[0])) for c,v in zip(h,r)])
        for c in ws[1]: c.font=Font(bold=True,color='FFFFFF'); c.fill=PatternFill('solid',fgColor='1E2328'); ws.column_dimensions[c.column_letter].width=max(10,min(34,len(str(c.value))+6))
        for c in 'BC' if sh=='מקומות' else 'B': ws.column_dimensions[c].width=28
        ws.freeze_panes='C2'; ws.auto_filter.ref=ws.dimensions
    f=os.path.join(OUT,{'en':'Israel Localities - English.xlsx','ar':'Israel Localities - Arabic.xlsx'}[lang]); out.save(f)
    print(lang,'untranslated:',sum(miss.values()),miss.most_common(60))
for l in ('en','ar'): build(l)
