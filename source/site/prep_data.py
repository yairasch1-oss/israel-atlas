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
json.dump({'year':popcol.split()[-1],'rows':out},open('data.json','w'),ensure_ascii=False,separators=(',',':'))
print(len(out))
