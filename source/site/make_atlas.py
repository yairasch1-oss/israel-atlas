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
    '<div id="credit">נתונים: הלשכה המרכזית לסטטיסטיקה, ויקיפדיה · מפה: <a href="https://openfreemap.org" target="_blank">OpenFreeMap</a> <a href="https://www.openmaptiles.org/" target="_blank">© OpenMapTiles</a> <a href="https://www.openstreetmap.org/copyright" target="_blank">© OpenStreetMap</a> · תבליט: <a href="https://registry.opendata.aws/terrain-tiles/" target="_blank">AWS Terrain Tiles</a></div>')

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

# ---------- start ----------
rep("addEventListener('resize',()=>{ const k=view.s/baseS; resize(); const c=[view.cx,view.cy]; fit(); view.s=baseS*k; [view.cx,view.cy]=c; redraw(); });\nresize(); fit(); update();",
    "resize(); update();\nmap.on('load',()=>{ addOverlays(); redraw(); });")

# ---------- basemap style + our own overlays (Green Line, Golan, faded neighbours at country scale) ----------
STYLE=r'''
const LAND='#FBFAF7', WATER='#DCE4E8', ROAD='#E7E4DD', ROAD2='#EFEDE7';
const BASESTYLE={version:8,
 sources:{omt:{type:'vector',url:'https://tiles.openfreemap.org/planet'},
   dem:{type:'raster-dem',tiles:['https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'],encoding:'terrarium',tileSize:256,maxzoom:13,
        attribution:'Terrain: Mapzen / AWS Terrain Tiles'}},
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
     paint:{'line-color':'#E2DED6','line-width':['interpolate',['linear'],['zoom'],6,.5,12,2.2,16,9]}},
  {id:'border',type:'line',source:'omt','source-layer':'boundary',filter:['all',['==',['get','admin_level'],2],['!=',['get','maritime'],1]],
     paint:{'line-color':'#C4C9CC','line-width':['interpolate',['linear'],['zoom'],6,.7,12,1.4]}}
 ]};
function addOverlays(){
  const poly=rings=>({type:'Feature',properties:{},geometry:{type:'Polygon',coordinates:rings}});
  map.addSource('nb',{type:'geojson',data:{type:'FeatureCollection',features:GEO.neighbors.map(poly)}});
  map.addLayer({id:'nb-fade',type:'fill',source:'nb',maxzoom:10,paint:{'fill-color':'#F1F0EB','fill-opacity':['interpolate',['linear'],['zoom'],6,.75,9.5,0]}},'water');
  map.addSource('lines',{type:'geojson',data:{type:'FeatureCollection',features:GEO.lines.map(c=>({type:'Feature',properties:{},geometry:{type:'LineString',coordinates:c}}))}});
  map.addLayer({id:'lines',type:'line',source:'lines',paint:{'line-color':'#AEB4B9','line-width':.9,'line-dasharray':[3,3],
    'line-opacity':['interpolate',['linear'],['zoom'],7,.9,13,.45]}});
}
'''
rep("/* ---------- projection & view (MapLibre) ---------- */",STYLE+"\n/* ---------- projection & view (MapLibre) ---------- */")

assert 'view.' not in T and 'baseS' not in T, [m.start() for m in re.finditer(r'view\.|baseS',T)][:5]
open('/home/claude/site/atlas_template.html','w',encoding='utf-8').write(T)
os.makedirs('/home/claude/israel-atlas',exist_ok=True)
out=T.replace('/*GEO*/null',open('/home/claude/site/geo.json').read()).replace('/*DATA*/null',open('/home/claude/site/data.json').read())
open('/home/claude/israel-atlas/index.html','w',encoding='utf-8').write(out)
# syntax check of the inline script
s=out[out.rindex('<script>')+8:out.rindex('</script>')]
open('/tmp/atlas_check.js','w').write(s); print('written',len(out))
