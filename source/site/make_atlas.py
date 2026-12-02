# Builds the MapLibre version (atlas/index.html) from template.html.
# MapLibre draws the basemap (OpenFreeMap vector tiles, OpenStreetMap data); our own canvas overlay keeps
# drawing the localities and Hebrew labels exactly as before, positioned with map.project().
import json, re, os
T=open('/home/claude/site/template.html',encoding='utf-8').read()
def rep(a,b,cnt=1):
    global T
    assert T.count(a)>=1, 'missing: '+a[:70]
    T=T.replace(a,b) if cnt==0 else T.replace(a,b,cnt)

# ---------- head: MapLibre ----------
rep('</head>','''<link href="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css" rel="stylesheet">
<script src="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.js"></script>
</head>''')
rep('#map{position:absolute;inset:0;touch-action:none;cursor:grab}\n#map.drag{cursor:grabbing}',
    '#gl{position:absolute;inset:0}\n#map{position:absolute;inset:0;pointer-events:none;z-index:1}\n#credit a{color:inherit}')
rep('<canvas id="map"></canvas>','<div id="gl"></div>\n<canvas id="map"></canvas>')
rep('<div id="credit">נתונים: הלשכה המרכזית לסטטיסטיקה · Natural Earth</div>',
    '<div id="credit">נתונים: הלשכה המרכזית לסטטיסטיקה, ויקיפדיה · מפה: <a href="https://openfreemap.org" target="_blank">OpenFreeMap</a> <a href="https://www.openmaptiles.org/" target="_blank">© OpenMapTiles</a> <a href="https://www.openstreetmap.org/copyright" target="_blank">© OpenStreetMap</a> · תבליט: <a href="https://registry.opendata.aws/terrain-tiles/" target="_blank">AWS Terrain Tiles</a> · קווי 1949: <a href="https://www.openhistoricalmap.org" target="_blank">OpenHistoricalMap</a></div>')

# ---------- projection & view ----------
old_view=T[T.index('/* ---------- projection & view ---------- */'):T.index('ROWS.forEach(d=>{ const pp=d.p||d.pe;')]
T=T.replace(old_view,'''/* ---------- projection & view (MapLibre) ---------- */
const cv=document.getElementById('map'), ctx=cv.getContext('2d');
let W=0,H=0,DPR=1, Z0=7.3;
const BOUNDS=[[34.2,29.45],[35.95,33.42]], PAD={top:92,bottom:28,left:28,right:28};
const map=new maplibregl.Map({container:'gl', style:BASESTYLE, bounds:BOUNDS, fitBoundsOptions:{padding:PAD},
  minZoom:5.5, maxZoom:17, maxBounds:[[30,27],[40,36]], attributionControl:false, dragRotate:false, pitchWithRotate:false, touchPitch:false});
map.touchZoomRotate.disableRotation();
Z0=map.getZoom();
const px=(lon,lat)=>{ const p=map.project([lon,lat]); return [p.x,p.y]; };
const zf=()=>Math.min(60,Math.pow(2,map.getZoom()-Z0));          // zoom factor relative to the country view
function fit(){ map.fitBounds(BOUNDS,{padding:PAD,duration:0}); }
function resize(){
  DPR=window.devicePixelRatio||1; W=cv.parentElement.clientWidth||innerWidth; H=cv.parentElement.clientHeight||innerHeight;
  cv.width=W*DPR; cv.height=H*DPR; cv.style.width=W+'px'; cv.style.height=H+'px';
}
''')
rep('const z=Math.pow(view.s/baseS,.38);','const z=Math.pow(Math.min(zf(),8),.38);   // dots stop growing past town scale')
rep("ctx.fillStyle=c; ctx.globalAlpha=r>6?.72:.95;","ctx.fillStyle=c; ctx.globalAlpha=r>6?(zf()>8?.38:.72):.95; /* see-through at street scale */")

# ---------- drawing: no hand-drawn basemap any more ----------
old_base=T[T.index("  ctx.fillStyle='#E4E9EB'; ctx.fillRect(0,0,W,H);"):T.index('  VIS=ROWS.filter(visible)')]
T=T.replace(old_base,'  ctx.clearRect(0,0,W,H);\n')
rep('const strokeW=Math.min(1,.5*Math.pow(view.s/baseS,.3));','const strokeW=Math.min(1,.5*Math.pow(zf(),.3));')
rep('const z=view.s/baseS, thr=230000/Math.pow(z,2.3), boxes=[];','const z=zf(), thr=230000/Math.pow(z,2.3), boxes=[];')

# ---------- interaction: MapLibre handles pan / zoom ----------
a=T.index('/* ---------- interaction: pan / zoom ---------- */'); b=T.index('/* ---------- hover / select ---------- */')
T=T[:a]+'''/* ---------- interaction: MapLibre handles pan / zoom ---------- */
map.on('move',redraw); map.on('resize',()=>{resize();redraw();});
map.on('mousedown',closePops); map.on('touchstart',closePops);
map.on('mousemove',e=>onHover(e.point.x,e.point.y));
map.on('mouseout',()=>{hover=null; tip.style.display='none'; redraw();});
map.on('dragstart',()=>{tip.style.display='none';});
map.on('click',e=>select(pick(e.point.x,e.point.y)));
document.getElementById('zin').onclick=()=>map.zoomIn({duration:220});
document.getElementById('zout').onclick=()=>map.zoomOut({duration:220});

'''+T[b:]
rep("cv.style.cursor=d?'pointer':'';","map.getCanvas().style.cursor=d?'pointer':'';")

# ---------- layer switcher: base (map / relief / satellite) + historical map of the year ----------
rep('#zoom button+button{border-top:1px solid var(--line)}','''#zoom button+button{border-top:1px solid var(--line)}
#c-layers{position:absolute;top:150px;right:16px;z-index:4;width:36px;height:36px;border:1px solid var(--ink);border-radius:8px;background:#fff;cursor:pointer;display:flex;align-items:center;justify-content:center;color:var(--ink);padding:0}
#c-layers:hover{background:#F1F0EC}#c-layers.on{background:var(--ink);color:#fff}
#p-layers .seg{display:flex;border:1px solid var(--ink);border-radius:16px;overflow:hidden;margin-bottom:4px}
#p-layers .seg label{flex:1;justify-content:center;padding:5px 0;margin:0;font-size:13px}
#p-layers .seg input{display:none}
#p-layers .seg label:has(input:checked){background:var(--ink);color:#fff}
#p-layers .seg label+label{border-inline-start:1px solid var(--ink)}
''')
rep('<div id="tip"></div>','''<button id="c-layers" data-pop="p-layers" aria-label="שכבות מפה" title="שכבות מפה"><svg width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round"><path d="M9 2.5 16 6.2 9 9.9 2 6.2Z"/><path d="M2 9.2 9 12.9 16 9.2"/><path d="M2 12.2 9 15.9 16 12.2"/></svg></button>
<div class="pop" id="p-layers" style="width:220px">
  <h4>רקע</h4>
  <div class="seg"><label><input type="radio" name="base" value="map" checked>מפה</label><label><input type="radio" name="base" value="relief">תבליט</label></div>
</div>
<div id="tip"></div>''')
rep("  legend(); redraw();\n}","  legend(); syncLayers(); redraw();\n}")
rep('/* ---------- start ---------- */','''/* ---------- layer switcher ---------- */
document.querySelectorAll('#p-layers input[name=base]').forEach(i=>i.onchange=()=>{ LY.base=i.value; syncLayers(); });

/* ---------- start ---------- */''')

# ---------- start ----------
rep("addEventListener('resize',()=>{ const k=view.s/baseS; resize(); const c=[view.cx,view.cy]; fit(); view.s=baseS*k; [view.cx,view.cy]=c; redraw(); });\nresize(); fit(); update();",
    "resize(); update();\nmap.on('load',()=>{ addOverlays(); redraw(); });")

# ---------- basemap style + our own overlays (Green Line, Golan, faded neighbours at country scale) ----------
STYLE=r'''
const LAND='#FBFAF7', WATER='#DCE4E8', ROAD='#E7E4DD', ROAD2='#EFEDE7';
const BASESTYLE={version:8,
 sources:{omt:{type:'vector',url:'https://tiles.openfreemap.org/planet'},
   dem:{type:'raster-dem',tiles:['https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'],encoding:'terrarium',tileSize:256,maxzoom:13}},
 layers:[
  {id:'bg',type:'background',paint:{'background-color':LAND}},
  {id:'sand',type:'fill',source:'omt','source-layer':'landcover',filter:['==',['get','class'],'sand'],paint:{'fill-color':'#F3EFE4'}},
  {id:'wood',type:'fill',source:'omt','source-layer':'landcover',filter:['match',['get','class'],['wood','forest'],true,false],paint:{'fill-color':'#EDF0E6','fill-opacity':.8}},
  {id:'grass',type:'fill',source:'omt','source-layer':'landcover',filter:['match',['get','class'],['grass','farmland'],true,false],minzoom:9,paint:{'fill-color':'#F3F4EC','fill-opacity':.6}},
  {id:'park',type:'fill',source:'omt','source-layer':'park',paint:{'fill-color':'#EAEFE3','fill-opacity':.7}},
  {id:'built',type:'fill',source:'omt','source-layer':'landuse',filter:['match',['get','class'],['residential','suburb','neighbourhood','commercial','industrial','retail'],true,false],
     paint:{'fill-color':'#F0EEE8','fill-opacity':['interpolate',['linear'],['zoom'],7,.6,12,1]}},
  {id:'hillshade',type:'hillshade',source:'dem',paint:{'hillshade-shadow-color':'#6E6A60','hillshade-highlight-color':'#FFFFFF','hillshade-accent-color':'#8A857A',
     'hillshade-exaggeration':['interpolate',['linear'],['zoom'],6,.35,10,.25,14,.15],'hillshade-illumination-direction':315}},
  {id:'water',type:'fill',source:'omt','source-layer':'water',paint:{'fill-color':WATER}},
  {id:'river',type:'line',source:'omt','source-layer':'waterway',minzoom:8,paint:{'line-color':WATER,'line-width':['interpolate',['linear'],['zoom'],8,.6,14,2]}},
  {id:'building',type:'fill',source:'omt','source-layer':'building',minzoom:13,paint:{'fill-color':'#EAE7E0','fill-outline-color':'#E1DDD5'}},
  {id:'rail',type:'line',source:'omt','source-layer':'transportation',minzoom:9,filter:['==',['get','class'],'rail'],paint:{'line-color':'#D9D6CF','line-width':.8,'line-dasharray':[3,2]}},
  {id:'minor',type:'line',source:'omt','source-layer':'transportation',minzoom:12,filter:['match',['get','class'],['minor','service','tertiary'],true,false],
     paint:{'line-color':ROAD2,'line-width':['interpolate',['linear'],['zoom'],12,.6,16,5]}},
  {id:'major',type:'line',source:'omt','source-layer':'transportation',minzoom:7,filter:['match',['get','class'],['primary','secondary'],true,false],
     paint:{'line-color':ROAD,'line-width':['interpolate',['linear'],['zoom'],7,.4,12,1.6,16,7]}},
  {id:'motorway',type:'line',source:'omt','source-layer':'transportation',filter:['match',['get','class'],['motorway','trunk'],true,false],
     paint:{'line-color':'#E2DED6','line-width':['interpolate',['linear'],['zoom'],6,.5,12,2.2,16,9]}}
 ]};

/* borders from OpenStreetMap (OpenMapTiles boundary layer), drawn according to the year on view:
   GL  = Israel on one side and nothing on the other: the 1949 armistice line (Green Line) around Judea & Samaria and Gaza
   JW  = Jordan on one side and nothing on the other: the Jordan River line (Mandate border; inside Jordan 1948–1967)
   SYc = the line Syria claims = the Mandate border with Syria, west of the Golan
   ILc = the line Israel claims = the eastern edge of the Golan (from 1967) */
const NOSIDE=k=>['==',['coalesce',['get',k],''],''];
const B_BASE=['all',['==',['get','admin_level'],2],['!=',['get','maritime'],1]];
const B_GL=['any',['all',['==',['get','adm0_l'],'ISR'],NOSIDE('adm0_r')],['all',['==',['get','adm0_r'],'ISR'],NOSIDE('adm0_l')]];
const B_JW=['any',['all',['==',['get','adm0_l'],'JOR'],NOSIDE('adm0_r')],['all',['==',['get','adm0_r'],'JOR'],NOSIDE('adm0_l')]];
const B_SY=['==',['get','claimed_by'],'SY'], B_IL=['==',['get','claimed_by'],'IL'];
function borderFilters(y){
  const now=y==null, gl=now||y>=1967,   /* 1949–1966: the armistice line itself (layer arm), not today's line */ jw=now||y<1948||y>=1967, il=now||y>=1967, syDash=now||y>=1967;
  const solid=['all',B_BASE,['!',B_GL],['!',B_JW],['!',B_IL],['!',B_SY]];
  const extra=[]; if(jw) extra.push(B_JW); if(il) extra.push(B_IL); if(!syDash) extra.push(B_SY);
  const dash=[]; if(gl) dash.push(B_GL); if(syDash) dash.push(B_SY);
  return {solid:['any',solid,['all',B_BASE,['any',false,...extra]]], dash:['all',B_BASE,['any',false,...dash]]};
}

/* who held what: areas not under Israeli control in the year on view are faded like the neighbours */
function fadedZones(y){
  const z=[];
  if(y==null||y<1967||y>=1982) z.push('sinai');                 // Sinai: under Israel 1967–1982
  if(y==null||(y>=1948&&y<1967)||y>=2005) z.push('gaza');       // Gaza: Egypt 1948–67, Israel 1967–2005
  if(y!=null&&y>=1948&&y<1967) z.push('wb');                    // Judea & Samaria: Jordan 1948–67 (Mandate before)
  if(y!=null&&y<1967) z.push('golan');                          // Golan: Syria until 1967
  return z;
}
const LY={base:'map'};
let READY=false, LASTKEY='';
const FADE={'fill-color':'#E4E2DB','fill-opacity':['interpolate',['linear'],['zoom'],6,.9,9,.75,10.5,.35,11.5,0]};   // fades out at street scale, where the Natural Earth edges are too rough
function addOverlays(){
  const poly=(rings,k)=>({type:'Feature',properties:{k:k||''},geometry:{type:'Polygon',coordinates:rings}});
  map.addSource('nb',{type:'geojson',data:{type:'FeatureCollection',features:GEO.nb2.map(r=>poly(r))}});
  map.addLayer({id:'nb-fade',type:'fill',source:'nb',maxzoom:12,paint:FADE},'water');
  const zf=[]; Object.entries(GEO.zones).forEach(([k,ps])=>ps.forEach(r=>zf.push(poly(r,k))));
  map.addSource('zones',{type:'geojson',data:{type:'FeatureCollection',features:zf}});
  map.addLayer({id:'zone-fade',type:'fill',source:'zones',maxzoom:12,filter:['in',['get','k'],['literal',[]]],paint:FADE},'water');
  map.addLayer({id:'border',type:'line',source:'omt','source-layer':'boundary',filter:B_BASE,
    paint:{'line-color':'#B9BFC3','line-width':['interpolate',['linear'],['zoom'],6,.7,12,1.4]}});
  // 1949 armistice lines (incl. the city line through Jerusalem) for 1949–1966: OpenHistoricalMap, relation 2864015 (CC0)
  map.addSource('arm',{type:'geojson',data:{type:'FeatureCollection',features:[...GEO.arm.wb,...GEO.arm.gaza,...GEO.arm.scopus]   /* + the Mount Scopus enclave (approximate) */.map(c=>({type:'Feature',properties:{},geometry:{type:'LineString',coordinates:c}}))}});
  map.addLayer({id:'arm',type:'line',source:'arm',layout:{visibility:'none'},paint:{'line-color':'#AEB4B9','line-width':['interpolate',['linear'],['zoom'],6,.8,12,1.5]}});   // 1949–1967: the de facto border, solid
  map.addLayer({id:'border-dash',type:'line',source:'omt','source-layer':'boundary',filter:['==',['get','admin_level'],-1],
    paint:{'line-color':'#A9B0B5','line-width':['interpolate',['linear'],['zoom'],6,.8,12,1.3],'line-dasharray':[3,3]}});
  READY=true; LASTKEY=''; syncLayers();
}
const vis=(id,on)=>{ if(map.getLayer(id)) map.setLayoutProperty(id,'visibility',on?'visible':'none'); };
function syncLayers(){
  if(!READY) return;
  const y=S.when, b=LY.base, key=[y,b].join('|'); if(key===LASTKEY) return; LASTKEY=key;
  const modern=y==null;                       // today's roads and built-up areas only on today's map
  ['sand','wood','grass','park'].forEach(id=>vis(id,b==='map'));
  ['built','building','rail','minor','major','motorway'].forEach(id=>vis(id,b==='map'&&modern));
  map.setPaintProperty('hillshade','hillshade-exaggeration',b==='relief'
    ?['interpolate',['linear'],['zoom'],6,.7,10,.55,14,.35]:['interpolate',['linear'],['zoom'],6,.35,10,.25,14,.15]);
  const f=borderFilters(y); map.setFilter('border',f.solid); map.setFilter('border-dash',f.dash);
  vis('arm',y!=null&&y>=1949&&y<1967);
  map.setFilter('zone-fade',['in',['get','k'],['literal',fadedZones(y)]]);
  const pre48=y!=null&&y<1948;                 // before 1948: no borders and no shading at all (user)
  ['border','border-dash','arm','nb-fade','zone-fade'].forEach(id=>{ if(pre48) vis(id,false); else if(id!=='arm') vis(id,true); });
  document.getElementById('c-layers').classList.toggle('on',b!=='map');
}
'''
rep("/* ---------- projection & view (MapLibre) ---------- */",STYLE+"\n/* ---------- projection & view (MapLibre) ---------- */")

assert 'view.' not in T and 'baseS' not in T, [m.start() for m in re.finditer(r'view\.|baseS',T)][:5]
open('/home/claude/site/atlas_template.html','w',encoding='utf-8').write(T)
os.makedirs('/home/claude/israel-atlas',exist_ok=True)
_g=json.load(open('/home/claude/site/geo.json'))
_g['arm']=json.load(open('/home/claude/site/armistice.json'))
out=T.replace('/*GEO*/null',json.dumps({k:_g[k] for k in ('nb2','zones','arm')},separators=(',',':'))).replace('/*DATA*/null',open('/home/claude/site/data.json').read())
open('/home/claude/israel-atlas/index.html','w',encoding='utf-8').write(out)
# syntax check of the inline script
s=out[out.rindex('<script>')+8:out.rindex('</script>')]
open('/tmp/atlas_check.js','w').write(s); print('written',len(out))
