
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const LBL={name_ar:'الاسم',name_en:'الاسم (EN)',mill_type:'نوع المعصرة',gov:'المحافظة',source:'المصدر',confidence:'الثقة بالموقع',verification:'التحقق',location_precision:'دقة الموقع',evidence:'الدليل',
communityname_arabic:'التجمع',communityname_english:'التجمع (EN)',governoratename_arabic:'المحافظة',pop_2017:'السكان (تعداد 2017)',pop_2021:'السكان (تقدير PCBS 2021)',pop:'السكان',pop_2021:'سكان 2021',pop_source:'مصدر السكان',
nearest_mill_name:'أقرب معصرة',nearest_mill_km:'المسافة لأقرب معصرة (كم)',mills_5km:'معاصر ضمن 5 كم',mills_10km:'معاصر ضمن 10 كم',access_class:'فئة الوصول',
spring_m:'أقرب ينبع (م)',waterway_m:'أقرب مجرى (م)',dem_stream_m:'أقرب وادٍ DEM (م)',protected_m:'أقرب محمية (م)',buildings_100m:'مبانٍ ضمن 100 م',flag:'ملاحظات بيئية',
km:'نصف القطر (كم)',communities:'عدد التجمعات',population:'السكان',grove_km2:'بساتين زيتون (كم²)',
d_grove:'البعد عن البساتين (م)',d_road:'البعد عن طريق (م)',d_comm:'البعد عن تجمع (م)',d_mill:'البعد عن معصرة (م)',d_spring:'البعد عن ينبع (م)',d_stream:'البعد عن وادٍ (م)',in_protected:'داخل محمية',bldg_150m:'مبانٍ ضمن 150 م',elev_m:'الارتفاع (م)',slope_deg:'الميل (درجة)',rain_mm:'المطر (مم)',excluded:'مستبعد',score:'الدرجة (0-100)',suit_class:'الملاءمة',
name:'الاسم',type:'النوع',area_km2:'المساحة (كم²)',length_km:'الطول (كم)',highway:'نوع الطريق',road_class:'تصنيف الطريق',landuse:'استخدام الأرض',natural:'طبيعي',leisure:'ترفيه',other_tags:'وسوم OSM',
name_eng:'الاسم (EN)',desig_eng:'التصنيف',iucn_cat:'فئة IUCN',status:'الحالة',status_yr:'سنة الإعلان',site_name:'اسم الموقع',arabic_nam:'الاسم',class:'الفئة',
wellname_arabic:'اسم البئر',wellname_english:'اسم البئر (EN)',wateruse_arabic:'استخدام المياه',sitename_arabic:'اسم الموقع',type_arabic:'النوع',
landcovervalue_arabic:'الغطاء',soiltype_arabic:'نوع التربة',formationname_arabic:'التكوين',agriculturalvalue_arabic:'القيمة الزراعية',
landclassificationvalue_arabic:'التصنيف',colonyname_arabic:'الاسم',name_arb:'الاسم',category:'الفئة',roadname_arabic:'اسم الطريق',roadtype_arabic:'نوع الطريق',
population2012:'السكان 2012',colonyyearofestablishment:'سنة التأسيس',closure_ty:'نوع الإغلاق',gate_statu:'حالة البوابة',descrip:'الوصف',lon:'خط الطول',lat:'خط العرض'};
const VAL={dense_buildings_100m:'مبانٍ كثيفة ضمن 100 م','stream<200m':'وادٍ أقرب من 200 م','spring<500m':'ينبع أقرب من 500 م',gap_over_10km:'بعيدة أكثر من 10 كم',served_5km:'خدمة ضمن 5 كم',served_10km:'خدمة ضمن 10 كم',
high:'عالية',medium:'متوسطة',low:'منخفضة',excluded:'مستبعد',modern:'حديثة','stone (traditional)':'حجرية (تقليدية)','OSM point':'نقطة OSM',true:'نعم',false:'لا'};
VAL.Jenin='جنين';VAL.Tubas='طوباس';VAL.Nablus='نابلس';VAL.Buffer='منطقة محيطة';
const tv=v=>{if(v===true||v===false)return v?'نعم':'لا';const s=String(v);if(s in VAL)return VAL[s];if(s.includes(';'))return s.split(';').map(x=>VAL[x.trim()]||x.trim()).join('، ');return s};
const TITLEKEYS=['name_ar','communityname_arabic','name_arb','arabic_nam','sitename_arabic','wellname_arabic','colonyname_arabic','desig_eng','name','name_eng','culturalheritagesitename_arabic','roadname_arabic','landcovervalue_arabic','soiltype_arabic','formationname_arabic'];
const GROUP_ICON={'المعاصر والتحليل':'🫒','السكان والحدود':'🏘️','الزراعة والأرض':'🌱','المياه':'💧','البيئة والمحميات':'🌿','البنية التحتية':'🛣️','التراث والقيود':'🏛️'};
// styles
const CL={olive_mills:'#b8860b',mill_service_area:'#d97706',mill_env_screening:'#c0392b',community_mill_access:'#2e7d32',site_suitability:'#7cb342',aoi:'#37474f',communities:'#455a64',lgu_boundaries:'#8d6e63',built_up_2016:'#9e9e9e',areas_abc:'#ad1457',olive_groves:'#6a8a1f',agri_land_class:'#9ccc65',land_cover:'#a1887f',soil:'#c68642',geology:'#8d8d6e',rocks:'#757575',osm_agriculture:'#aed581',osm_forest_scrub:'#2e7d32',osm_landuse:'#ce93d8',osm_parks:'#66bb6a',wells:'#0277bd',osm_springs:'#29b6f6',osm_water_infra:'#0288d1',streams:'#1e88e5',osm_waterways:'#42a5f5',streams_dem:'#90caf9',protected_areas_wdpca:'#1b5e20',osm_protected_areas:'#388e3c',dumping_sites:'#6d4c41',construction_waste_sites:'#8d6e63',osm_waste_sites:'#5d4037',roads_pcbs:'#ef6c00',paved_roads:'#f57c00',osm_roads:'#ff9800',buildings:'#78909c',osm_buildings:'#90a4ae',health_facilities:'#d32f2f',schools:'#7b1fa2',facilities_osm:'#5c6bc0',osm_power_lines:'#fbc02d',industrial_areas:'#6a1b9a',industrial_cities:'#4a148c',archaeological_sites:'#a1887f',checkpoints:'#212121',osm_separation_barrier:'#000',military_bases:'#b71c1c',colonies:'#c62828'};
const CLS={suit_class:{high:'#1a7f37',medium:'#9acd32',low:'#f0ad4e',excluded:'#cfcfcf'},access_class:{gap_over_10km:'#d32f2f',served_10km:'#f9a825',served_5km:'#2e7d32'}};
const KMC={3:'#2e7d32',5:'#f9a825',10:'#d32f2f'};
function styleFor(id,kind,p){let c=CL[id]||'#666',o={color:c,weight:1,fillColor:c,fillOpacity:.3,radius:4};
 if(id==='site_suitability'){const k=CLS.suit_class[p.suit_class]||c;o={color:k,weight:.5,fillColor:k,fillOpacity:p.suit_class==='excluded'?.12:.55}}
 else if(id==='community_mill_access'){const k=CLS.access_class[p.access_class]||c;o={color:'#fff',weight:1,fillColor:k,fillOpacity:.9,radius:6}}
 else if(id==='mill_service_area'){const k=KMC[p.km]||c;o={color:k,weight:1.5,fillColor:k,fillOpacity:p.km==10?.05:p.km==5?.08:.12,dashArray:p.km==10?'5 4':null}}
 else if(id==='mill_env_screening'){const k=p.flag?'#e65100':'#2e7d32';o={color:'#fff',weight:2,fillColor:k,fillOpacity:.95,radius:9}}
 else if(kind==='line'){o={color:c,weight:id==='osm_separation_barrier'?3:1.4,opacity:.85}}
 else if(kind==='pt'){o={color:'#fff',weight:1,fillColor:c,fillOpacity:.9,radius:5}}
 return o}
const LEG={site_suitability:[['عالية','#1a7f37'],['متوسطة','#9acd32'],['منخفضة','#f0ad4e'],['مستبعد','#cfcfcf']],community_mill_access:[['بعيدة >10 كم','#d32f2f'],['خدمة ضمن 10 كم','#f9a825'],['خدمة ضمن 5 كم','#2e7d32']],mill_service_area:[['3 كم','#2e7d32'],['5 كم','#f9a825'],['10 كم','#d32f2f']],mill_env_screening:[['عليها ملاحظة','#e65100'],['بدون ملاحظات','#2e7d32']]};
// map
const map=L.map('map',{zoomControl:true,preferCanvas:true}).setView([32.35,35.28],9);
const BASE={osm:L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:'© OpenStreetMap',maxZoom:19}),
 sat:L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',{attribution:'Esri World Imagery',maxZoom:19}),
 topo:L.tileLayer('https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',{attribution:'© OpenTopoMap',maxZoom:17})};
let curBase=BASE.osm.addTo(map);
$('#base').onchange=e=>{map.removeLayer(curBase);curBase=BASE[e.target.value].addTo(map);curBase.bringToBack()};
map.createPane('pAnalysis').style.zIndex=450;
const cat={},state={};
function title(p,id){for(const k of TITLEKEYS)if(p[k])return p[k];return cat[id]?.name||''}
function popupHtml(id,p){let rows=Object.entries(p).filter(([k])=>k!==TITLEKEYS.find(x=>p[x])).map(([k,v])=>{let s=tv(v);if(s.length>160)s=s.slice(0,160)+'…';return`<tr><td>${esc(LBL[k]||k)}</td><td>${esc(s)}</td></tr>`}).join('');
 let h=`<h4>${esc(title(p,id))}</h4><div style="font-size:11px;color:#888;margin-bottom:4px">${esc(cat[id]?.name||'')}</div><table class="pt">${rows}</table>`;
 if(id==='olive_mills'&&p.gid)h+=`<button class="pbtn" onclick="openMill(${p.gid})">تفاصيل المعصرة والتحليل</button>`;
 if(id==='mill_env_screening'&&p.mill_gid)h+=`<button class="pbtn" onclick="openMill(${p.mill_gid})">تفاصيل المعصرة</button>`;
 return h}
function build(id,fc){const kind=cat[id].kind;
 return L.geoJSON(fc,{pane:['site_suitability','mill_service_area','community_mill_access','mill_env_screening','olive_mills'].includes(id)?'pAnalysis':undefined,
  pointToLayer:(f,ll)=>id==='olive_mills'?L.marker(ll,{icon:L.divIcon({className:'mill-ic',html:'🫒',iconSize:[24,24]}),zIndexOffset:1000}):L.circleMarker(ll,styleFor(id,kind,f.properties)),
  style:f=>styleFor(id,kind,f.properties),
  onEachFeature:(f,l)=>{l.bindPopup(()=>popupHtml(id,f.properties));const t=title(f.properties,id);if(t&&kind==='pt'&&id!=='olive_mills')l.bindTooltip(t,{direction:'top'})}})}
async function load(id){const s=state[id];if(!s||!s.on)return;const c=cat[id];let url='/api/layer/'+id;
 if(c.min_zoom){if(map.getZoom()<c.min_zoom){s.note=`قرّبي الخريطة (مستوى ${c.min_zoom}+) لعرض هذه الطبقة`;clearLayer(id);paint(id);return}
  const b=map.getBounds();url+=`?bbox=${b.getWest()},${b.getSouth()},${b.getEast()},${b.getNorth()}&z=${map.getZoom()}`}
 else url+='?z='+map.getZoom();
 s.note='جارٍ التحميل…';paint(id);
 try{const key=url;if(s.key===key)return;const fc=await (await fetch(url)).json();if(!s.on)return;
  clearLayer(id);s.key=key;s.layer=build(id,fc).addTo(map);setOp(id);s.note=fc.truncated?'عُرض جزء من العناصر؛ قرّبي لرؤية الباقي':`${fc.features.length} عنصر`}
 catch(e){s.note='تعذر التحميل'}paint(id);legend()}
function clearLayer(id){const s=state[id];if(s.layer){map.removeLayer(s.layer);s.layer=null;s.key=null}}
function setOp(id){const s=state[id];if(!s.layer)return;const o=s.op;s.layer.eachLayer(l=>{if(l.setStyle){const st=l.options;l.setStyle({opacity:o,fillOpacity:Math.min(1,(st._fo??(st._fo=st.fillOpacity??.3))*o)})}else if(l.setOpacity)l.setOpacity(o)})}
function paint(id){const e=$('#st_'+id);if(e)e.textContent=state[id].note||''}
function legend(){const L_=$('#legend');let h='';for(const id in state){const s=state[id];if(!s.on)continue;h+=`<b>${esc(cat[id].name)}</b>`;
 if(LEG[id])h+=LEG[id].map(([n,c])=>`<div><i style="background:${c}"></i>${n}</div>`).join('');else h+=`<div><i style="background:${CL[id]||'#666'}"></i>${cat[id].kind==='pt'?'نقاط':cat[id].kind==='line'?'خطوط':'مساحات'}</div>`}
 L_.innerHTML=h;L_.style.display=h?'block':'none'}
function toggleLayer(id,on){const s=state[id];s.on=on;if(on){load(id)}else{clearLayer(id);s.note='';paint(id)}legend()}
async function init(){
 const list=await (await fetch('/api/catalog')).json();list.forEach(c=>{cat[c.id]=c;state[c.id]={on:false,op:1,layer:null,note:''}});
 const groups={};list.forEach(c=>(groups[c.group]=groups[c.group]||[]).push(c));
 $('#groups').innerHTML=Object.entries(groups).map(([g,ls])=>`<details ${g==='المعاصر والتحليل'?'open':''}><summary>${GROUP_ICON[g]||''} ${g}</summary>${ls.map(c=>`<div class="ly" data-n="${esc(c.name)}"><input type="checkbox" id="c_${c.id}" data-id="${c.id}"><span class="sw" style="background:${CL[c.id]||'#666'}"></span><label for="c_${c.id}">${esc(c.name)}</label><span class="n">${c.count.toLocaleString('ar-EG')}</span><span class="st" id="st_${c.id}"></span></div>`).join('')}</details>`).join('');
 $$('#groups input[type=checkbox]').forEach(i=>i.onchange=()=>{toggleLayer(i.dataset.id,i.checked);const row=i.closest('.ly');let r=row.querySelector('input[type=range]');
  if(i.checked&&!r){r=document.createElement('input');r.type='range';r.min=.1;r.max=1;r.step=.1;r.value=1;r.oninput=()=>{state[i.dataset.id].op=+r.value;setOp(i.dataset.id)};row.appendChild(r)}else if(!i.checked&&r)r.remove()});
 $('#lsearch').oninput=e=>{const q=e.target.value.trim();$$('.ly').forEach(r=>r.style.display=!q||r.dataset.n.includes(q)?'':'none');if(q)$$('#groups details').forEach(d=>d.open=true)};
 ['olive_mills','aoi','olive_groves'].forEach(id=>{if(cat[id]){$('#c_'+id).checked=true;toggleLayer(id,true)}});
 map.on('moveend',()=>{for(const id in state)if(state[id].on&&cat[id].min_zoom)load(id)});
 fetch('/api/stats').then(r=>r.json()).then(s=>{$('#stats').innerHTML=[[s.mills,'معصرة في القاعدة'],[s.gap,'قرية بعيدة >10 كم'],[s.sites,'موقع مرشّح عالي'],[s.flagged,'معصرة عليها ملاحظة بيئية'],[s.groves_km2,'كم² بساتين']].map(([v,t])=>`<div class="stat"><b>${v}</b><span>${t}</span></div>`).join('')});
 loadMills();loadDocs()}
$('#toggle').onclick=()=>{$('#panel').classList.toggle('closed');setTimeout(()=>map.invalidateSize(),250)};
// mill drawer
window.openMill=async gid=>{map.closePopup();$('#drawer').classList.add('on');$('#dbody').innerHTML='جارٍ التحميل…';
 const d=await (await fetch('/api/mill/'+gid)).json();if(d.error){$('#dbody').textContent=d.error;return}
 const m=d.mill,e=d.env;let h=`<h3>${esc(m.name_ar||m.name_en||'معصرة')}</h3><div>${m.gov?`<span class="chip">${esc(m.gov)}</span>`:''}${m.mill_type?`<span class="chip">${esc(tv(m.mill_type))}</span>`:''}<span class="chip ${/low/.test(m.confidence||'')?'warn':''}">ثقة الموقع: ${esc(tv(m.confidence||'غير محددة'))}</span></div>`;
 h+=`<div class="card"><h4>بيانات المعصرة</h4><table class="pt">${Object.entries(m).filter(([k])=>!['name_ar','gid'].includes(k)).map(([k,v])=>`<tr><td>${esc(LBL[k]||k)}</td><td>${esc(tv(v))}</td></tr>`).join('')}</table></div>`;
 if(e)h+=`<div class="card"><h4>الفحص البيئي (الزيبار)</h4>${e.flag?e.flag.split(';').map(f=>`<span class="chip warn">${esc(tv(f.trim()))}</span>`).join(''):'<span class="chip">لا ملاحظات</span>'}<table class="pt" style="margin-top:6px">${['spring_m','waterway_m','dem_stream_m','protected_m','buildings_100m'].filter(k=>e[k]!=null).map(k=>`<tr><td>${LBL[k]}</td><td>${esc(e[k])}</td></tr>`).join('')}</table></div>`;
 if(d.service?.length)h+=`<div class="card"><h4>منطقة الخدمة</h4><table class="t"><tr><th>نصف القطر</th><th>التجمعات</th><th>السكان</th><th>بساتين كم²</th></tr>${d.service.map(s=>`<tr><td>${s.km} كم</td><td>${s.communities??''}</td><td>${s.population??''}</td><td>${s.grove_km2??''}</td></tr>`).join('')}</table></div>`;
 if(d.communities?.length)h+=`<div class="card"><h4>أقرب القرى لها (هذه أقرب معصرة لها)</h4><table class="t"><tr><th>التجمع</th><th>السكان</th><th>كم</th></tr>${d.communities.map(c=>`<tr><td>${esc(c.name_ar)}</td><td>${esc(c.pop??'')}</td><td>${esc(c.km)}</td></tr>`).join('')}</table></div>`;
 if(d.terrain)h+=`<div class="card"><h4>التضاريس</h4><pre style="white-space:pre-wrap;font:12px Cairo">${esc(typeof d.terrain==='string'?d.terrain:JSON.stringify(d.terrain,null,1))}</pre></div>`;
 $('#dbody').innerHTML=h};
$('#dx').onclick=()=>$('#drawer').classList.remove('on');
// pages
function go(p){$$('.page').forEach(x=>x.classList.toggle('on',x.id===p));$$('nav button').forEach(b=>b.classList.toggle('on',b.dataset.p===p));if(p==='mapPage')setTimeout(()=>map.invalidateSize(),50)}
$$('nav button').forEach(b=>b.onclick=()=>go(b.dataset.p));
// mills page
let MILLS=[];
async function loadMills(){MILLS=await (await fetch('/api/mills')).json();
 const fill=(sel,vals)=>vals.forEach(v=>{const o=document.createElement('option');o.value=v;o.textContent=tv(v);$(sel).appendChild(o)});
 fill('#mgov',[...new Set(MILLS.map(m=>m.gov).filter(Boolean))]);fill('#mconf',[...new Set(MILLS.map(m=>m.confidence).filter(Boolean))]);renderMills();
 ['#msearch','#mgov','#mconf','#mflag'].forEach(s=>$(s).oninput=renderMills)}
function renderMills(){const q=$('#msearch').value.trim(),g=$('#mgov').value,c=$('#mconf').value,f=$('#mflag').value;
 const ms=MILLS.filter(m=>(!q||(m.name_ar+' '+m.name_en).includes(q))&&(!g||m.gov===g)&&(!c||m.confidence===c)&&(!f||(f==='1')===!!m.flag));
 $('#mgrid').innerHTML=ms.map(m=>`<div class="mc" onclick="showMill(${m.gid})"><b>${esc(m.name_ar||m.name_en)}</b><div>${esc(m.gov||'')} ${m.mill_type?'· '+esc(tv(m.mill_type)):''}</div><div><span class="chip ${/low/.test(m.confidence||'')?'warn':''}">ثقة: ${esc(tv(m.confidence||'-'))}</span>${m.flag?'<span class="chip warn">ملاحظة بيئية</span>':''}</div></div>`).join('')||'لا نتائج'}
window.showMill=gid=>{const m=MILLS.find(x=>x.gid===gid);go('mapPage');if(!state.olive_mills.on){$('#c_olive_mills').checked=true;toggleLayer('olive_mills',true)}
 map.setView([m.lat,m.lon],14);openMill(gid)};
// docs
async function loadDocs(){const d=await (await fetch('/api/docs')).json();const tp={law:'قانون',regulation:'تعليمات/نظام',study:'دراسة',strategy:'استراتيجية',statistics:'إحصاء',gazette:'الوقائع'};
 $('#dlist').innerHTML=`<table class="t"><tr><th>الوثيقة</th><th>النوع</th><th>الجهة</th><th>السنة</th></tr>${d.map(x=>`<tr><td>${esc(x.title)}</td><td>${esc(tp[x.doc_type]||x.doc_type)}</td><td>${esc(x.issuer||'')}</td><td>${esc(x.doc_date||'')}</td></tr>`).join('')}</table>`}
function docsHtml(a){let h=`<b>درجة الثقة:</b> ${esc(a.confidence)}<br>`;h+=(a.sources||[]).slice(0,5).map(s=>`<div class="src"><b>[${s.n}] ${esc(s.citation)}</b>${s.superseded?' <span class="warn">(مُلغاة/مستبدلة)</span>':''}<br>${esc((s.text||'').slice(0,500))}…</div>`).join('');
 if(!(a.sources||[]).length)h+='لم أجد نصاً في المصادر المتوفرة يجيب عن هذا السؤال.';return h}
$('#dform').onsubmit=async e=>{e.preventDefault();const q=$('#dq').value.trim();if(!q)return;$('#dres').innerHTML='<div class="card">جارٍ البحث…</div>';
 const r=await (await fetch('/api/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({q:q+' قانون'})})).json();
 $('#dres').innerHTML=`<div class="card">${r.kind==='docs'?docsHtml(r.data):'لم أجد نصاً مناسباً.'}</div>`};
// chat
let lastCtx=null,pendingPoint=null,pickMode=false,pickMarker=null;
const log=$('#log');let ans=L.layerGroup().addTo(map);
L.DomEvent.disableScrollPropagation($('#chat'));L.DomEvent.disableClickPropagation($('#chat'));
const nearBottom=()=>log.scrollHeight-log.scrollTop-log.clientHeight<80;
function add(cls,html){const d=document.createElement('div');d.className='m '+cls;d.innerHTML=html;log.appendChild(d);log.scrollTop=log.scrollHeight;return d}
function table(rows){if(!rows||!rows.length)return'<i>لا نتائج.</i>';const ks=Object.keys(rows[0]).filter(k=>typeof rows[0][k]!=='object'&&!['gid','mill_gid','lon','lat'].includes(k));return`<table class="t"><tr>${ks.map(k=>`<th>${esc(LBL[k]||k)}</th>`).join('')}</tr>${rows.slice(0,25).map(r=>`<tr>${ks.map(k=>`<td>${esc(tv(r[k]))}</td>`).join('')}</tr>`).join('')}</table>`}
async function streamAsk(q){const resp=await fetch('/api/ask_stream',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({q,ctx:lastCtx,point:pendingPoint})});
 const rdr=resp.body.getReader(),dec=new TextDecoder();let buf='';
 async function next(){while(true){const i=buf.indexOf('\n');if(i>=0){const l=buf.slice(0,i);buf=buf.slice(i+1);if(l.trim())return JSON.parse(l);continue}
  const {value,done}=await rdr.read();if(done)return null;buf+=dec.decode(value,{stream:true})}}
 const first=await next();pendingPoint=null;if(first&&first.ctx)lastCtx=first.ctx;
 return {first,pump:async w=>{let box=null,txt='';while(true){const e=await next();if(!e||e.type==='done'){const wt0=w.querySelector('.wait');if(wt0)wt0.remove();if(box){cancelAnimationFrame(box._r);box._r=0;box.innerHTML='<b>🤖 شرح النموذج المحلي:</b><br>'+esc(txt)}break}
  if(e.type==='token'){if(!box){const wt1=w.querySelector('.wait');if(wt1)wt1.remove();box=document.createElement('div');box.className='src';box.style.whiteSpace='pre-wrap';box.style.color='#222';box.style.fontSize='14px';w.insertBefore(box,w.firstChild);box.innerHTML='<b>🤖 شرح النموذج المحلي:</b><br>'}txt+=e.t;if(!box._r){box._r=requestAnimationFrame(()=>{box._r=0;const st=nearBottom();box.innerHTML='<b>🤖 شرح النموذج المحلي:</b><br>'+esc(txt);if(st)log.scrollTop=log.scrollHeight})}}}}}}
async function ask(q){add('u',esc(q));const w=add('b','⏳ جارٍ البحث في البيانات… النتيجة بتظهر خلال ثواني');
 try{const rd=await streamAsk(q);const r=rd.first;ans.clearLayers();let h='';
  const draw=(fc,color)=>{const g=L.geoJSON(fc,{pointToLayer:(f,ll)=>L.circleMarker(ll,{radius:8,color:'#fff',weight:2,fillColor:color,fillOpacity:.95}),style:()=>({color:color,weight:2,fillOpacity:.3}),onEachFeature:(f,l)=>l.bindPopup(popupHtml('olive_mills',f.properties))}).addTo(ans);if(g.getBounds().isValid()){go('mapPage');map.fitBounds(g.getBounds().pad(.15))}};
  if(r.kind==='map'){const n=(r.data.features||[]).length;h=`وجدت <b>${n}</b> معصرة وعرضتها على الخريطة.`;if(n)draw(r.data,'#b8860b')}
  else if(r.kind==='table'){let d=r.data;if(d&&d.features){draw(d,'#c0392b');h=`عُرضت ${d.features.length} نتيجة على الخريطة.`;d=d.features.map(f=>f.properties)}else if(d&&!Array.isArray(d))d=[d];
   h+=(r.note?`<div class="warn">${esc(r.note)}</div>`:'')+table(d)}
  else if(r.kind==='info'){h=esc(r.data.text)+chips(r.data.suggest)}
  else if(r.kind==='siting'){const d=r.data,sm=d.summary;h=`<b>${esc(sm.scope)}</b><div style="margin:4px 0">${esc(sm.text)}</div>`;
   if(d.center){L.circle([d.center.lat,d.center.lon],{radius:d.radius_km*1000,color:'#b5562b',weight:2,fillOpacity:.04,dashArray:'6 4'}).addTo(ans)}
   d.mills.forEach(m=>L.marker([m.lat,m.lon],{icon:L.divIcon({className:'mill-ic',html:'🫒',iconSize:[24,24]})}).bindPopup(popupHtml('olive_mills',{gid:m.gid,name_ar:m.name_ar,mill_type:m.mill_type,gov:m.gov,confidence:m.confidence})).addTo(ans));
   d.underserved.slice(0,80).forEach(u=>L.circleMarker([u.lat,u.lon],{radius:6,color:'#fff',weight:1,fillColor:'#d32f2f',fillOpacity:.9}).bindPopup(`<h4>${esc(u.name_ar)}</h4>السكان: ${esc(u.pop??'-')}<br>أقرب معصرة: ${esc(u.km)} كم<br><small>تجمع غير مخدوم ضمن 5 كم</small>`).addTo(ans));
   const pts=[];sm.candidates.forEach(c=>{pts.push([c.lat,c.lon]);L.marker([c.lat,c.lon],{icon:L.divIcon({className:'cand-ic',html:c.rank,iconSize:[28,28]}),zIndexOffset:2000}).bindPopup(`<h4>موقع مقترح رقم ${c.rank}</h4><table class="pt"><tr><td>الدرجة</td><td>${c.score} (${esc(tv(c.suit))})</td></tr><tr><td>البعد عن أقرب معصرة</td><td>${c.d_mill_km} كم</td></tr><tr><td>قرى غير مخدومة ضمن 5 كم</td><td>${c.underserved_5km} (${c.underserved_pop} نسمة)</td></tr><tr><td>البعد عن بساتين زيتون</td><td>${c.d_grove_m} م</td></tr><tr><td>البعد عن طريق</td><td>${c.d_road_m} م</td></tr><tr><td>البعد عن ينبع / وادٍ</td><td>${c.d_spring_m} م / ${c.d_stream_m} م</td></tr><tr><td>الميل / الارتفاع</td><td>${c.slope_deg}° / ${c.elev_m} م</td></tr></table><small>مرشّح وليس مسحاً ميدانياً</small>`).addTo(ans)});
   if(d.center)pts.push([d.center.lat,d.center.lon]);d.mills.forEach(m=>pts.push([m.lat,m.lon]));if(pts.length){go('mapPage');map.fitBounds(L.latLngBounds(pts).pad(.2))}
   h+=sm.candidates.length?`<table class="t"><tr><th>#</th><th>الدرجة</th><th>أقرب معصرة</th><th>قرى غير مخدومة</th></tr>${sm.candidates.map(c=>`<tr><td>${c.rank}</td><td>${c.score}</td><td>${c.d_mill_km} كم</td><td>${c.underserved_5km} (${c.underserved_pop})</td></tr>`).join('')}</table>`:'';
   h+=`<div class="warn">🫒 معاصر قائمة · ⬤ أخضر مرقّم = موقع مقترح · 🔴 قرية غير مخدومة (أبعد من 5 كم)<br>${esc(sm.caveat)}</div>`}
  else if(r.kind==='llm'){h=esc(r.text||'').replace(/\n/g,'<br>');if(r.map&&r.map.features&&r.map.features.length){draw(r.map,'#b8860b');h+=`<div class="warn">عُرضت ${r.map.features.length} نتيجة على الخريطة.</div>`}
   if((r.sources||[]).length)h+=r.sources.slice(0,6).map(s=>`<div class="src">[${s.n}] ${esc(s.citation)}${s.superseded?' (مُلغاة/مستبدلة)':''}</div>`).join('');
   w.innerHTML=h+`<div class="src">النموذج المحلي: ${esc(r.model)} · الأدوات: ${esc((r.tools||[]).join('، ')||'—')}</div>`;log.scrollTop=log.scrollHeight;return}
  else if(r.kind==='docs')h=docsHtml(r.data);else h='خطأ: '+esc(r.error||'');
  if(r.fallback)h+=`<div class="warn">${esc(r.fallback)}</div>`;
  w.innerHTML=h+(r.kind==='info'?'':'<div class="wait">✍️ جارٍ كتابة الشرح… (قد يستغرق حتى 40 ثانية، والنتيجة أعلاه جاهزة)</div>')+(r.kind==='info'?'':chips(followUps(r)))+`<div class="src">الأداة: ${esc(r.tool||'')}</div>`;await rd.pump(w)}catch(e){w.innerHTML='تعذر الاتصال بالخادم'}}
$('#form').onsubmit=e=>{e.preventDefault();const i=$('#q');if(i.value.trim()){ask(i.value.trim());i.value=''}};
['أين معاصر جنين؟','أفضل مكان لبناء معصرة في طوباس','هل تكفي المعاصر الحالية في نابلس؟','القرى البعيدة عن أي معصرة','معاصر قريبة من الينابيع','ما شروط ترخيص معصرة الزيتون؟'].forEach(t=>{const s=document.createElement('span');s.textContent=t;s.onclick=()=>ask(t);$('#ex').appendChild(s)});
const setChat=on=>{$('#chat').classList.toggle('on',on);$('#fab').textContent=on?'×':'💬';try{localStorage.setItem('chatOpen',on?'1':'0')}catch(e){}};
$('#fab').onclick=()=>setChat(!$('#chat').classList.contains('on'));$('#cx').onclick=()=>setChat(false);
try{if(localStorage.getItem('chatOpen')==='1')setChat(true)}catch(e){}
let placeLayer=L.layerGroup().addTo(map),ptimer=null;
$('#pq').oninput=e=>{clearTimeout(ptimer);const q=e.target.value.trim();if(q.length<2){$('#pres').style.display='none';return}
 ptimer=setTimeout(async()=>{const r=await (await fetch('/api/places?q='+encodeURIComponent(q))).json();const b=$('#pres');
  b.innerHTML=r.length?'':'<div>لا نتائج</div>';b.style.display='block';
  r.forEach(p=>{const d=document.createElement('div');d.innerHTML=`${esc(p.name_ar)} <small>${esc(p.gov_ar||'')} ${p.name_en?'· '+esc(p.name_en):''}</small>`;d.onclick=()=>pickPlace(p);b.appendChild(d)})},250)};
function pickPlace(p){$('#pres').style.display='none';$('#pq').value=p.name_ar;placeLayer.clearLayers();
 map.setView([p.lat,p.lon],13);L.circle([p.lat,p.lon],{radius:5000,color:'#b5562b',weight:2,fillOpacity:.05,dashArray:'6 4'}).addTo(placeLayer);
 let h=`<h4>${esc(p.name_ar)}</h4><div style="font-size:11px;color:#888">${esc(p.gov_ar||'')}</div><table class="pt">`;
 if(p.pop!=null)h+=`<tr><td>السكان</td><td>${esc(p.pop)}</td></tr>`;
 if(p.nearest_mill)h+=`<tr><td>أقرب معصرة</td><td>${esc(p.nearest_mill)} (${esc(p.nearest_km)} كم)</td></tr><tr><td>معاصر ضمن 5 كم</td><td>${esc(p.mills_5km)}</td></tr><tr><td>معاصر ضمن 10 كم</td><td>${esc(p.mills_10km)}</td></tr><tr><td>حالة الخدمة</td><td>${esc(tv(p.access))}</td></tr>`;
 else h+='<tr><td colspan=2>لا تحليل وصول لهذا التجمع</td></tr>';
 h+=`</table><button class="pbtn" onclick="setChat(true);ask('المعاصر قرب قرية ${p.name_ar.replace(/'/g,'')}')">المعاصر القريبة (5 كم)</button> <small>الدائرة = 5 كم</small>`;
 L.marker([p.lat,p.lon]).addTo(placeLayer).bindPopup(h).openPopup()}

// ---- friendly guidance: suggestion chips, follow-ups, task cards, place picker
const chips=a=>a&&a.length?'<div class="fu">'+a.map(t=>`<span class="fc" data-q="${esc(t)}">${esc(t)}</span>`).join('')+'</div>':'';
function followUps(r){
 const c=r.ctx,nm=c&&c.name,pt=nm==='الموقع المحدد على الخريطة';
 if(c&&c.mode==='near')return ['غيّري المسافة إلى 2 كم','غيّري المسافة إلى 10 كم'].concat(pt?[]:['أفضل مكان لبناء معصرة قرب '+nm]);
 if(c&&c.mode==='site')return ['غيّري المسافة إلى 10 كم'].concat(pt?[]:['المعاصر قرب '+nm]);
 if(r.tool==='service_gaps')return ['أفضل مكان لبناء معصرة','معاصر قريبة من الينابيع'];
 if(r.tool==='best_new_mill_sites')return ['القرى البعيدة عن أي معصرة','معاصر قريبة من الينابيع'];
 if(r.kind==='docs')return ['أين معاصر جنين؟','أفضل مكان لبناء معصرة'];
 if(r.kind==='map'||r.tool==='mills_in_governorate'||r.tool==='map_layer')return ['القرى البعيدة عن أي معصرة','أفضل مكان لبناء معصرة'];
 if(r.tool==='mills_near_hazard')return ['أفضل مكان لبناء معصرة','القرى البعيدة عن أي معصرة'];
 return [];
}
const TASKS={
 near:{p:'اكتبي اسم القرية أو البلدة:',gov:false,q:(n,g)=>'المعاصر قرب '+n},
 enough:{p:'اختاري المحافظة، أو اكتبي اسم قرية:',gov:true,q:(n,g)=>g?'القرى البعيدة عن المعاصر في '+n:'أفضل مكان لبناء معصرة في '+n},
 build:{p:'اختاري المحافظة، أو اكتبي اسم قرية:',gov:true,q:(n,g)=>'أفضل مكان لبناء معصرة في '+n}};
function showWelcome(){
 log.innerHTML='';lastCtx=null;pendingPoint=null;
 add('b','<b>أهلاً 👋</b> أنا مساعد المعاصر. اختاري شو بدك تعرفي بضغطة، أو اكتبي سؤالك بالأسفل بصيغتك.<div class="tasks"><button data-t="near">🫒 معاصر قرب قريتي</button><button data-t="enough">⚖️ هل المعاصر كافية؟</button><button data-t="build">🏗️ أين أبني معصرة؟</button><button data-t="law">📜 شروط الترخيص</button><button data-t="map">📍 اختاري من الخريطة</button></div>');
}
function task(k){
 if(k==='law'){ask('ما شروط ترخيص معصرة الزيتون؟');return}
 if(k==='map'){$('#pick').click();add('b','اضغطي على أي نقطة بالخريطة وبحلل لك الموقع.');return}
 const T_=TASKS[k];
 const w=add('b',T_.p+'<div class="pp">'+(T_.gov?'<div class="tasks">'+['جنين','طوباس','نابلس'].map(g=>`<button data-g="${g}">${g}</button>`).join('')+'</div>':'')+'<input class="ppi" placeholder="اسم القرية…" autocomplete="off"><div class="ppr"></div></div>');
 const inp=w.querySelector('.ppi'),res=w.querySelector('.ppr');let tm=null;
 w.querySelectorAll('[data-g]').forEach(b=>b.onclick=()=>ask(T_.q(b.dataset.g,true)));
 inp.oninput=()=>{clearTimeout(tm);const v=inp.value.trim();if(v.length<2){res.innerHTML='';return}
  tm=setTimeout(async()=>{try{const r=await (await fetch('/api/places?q='+encodeURIComponent(v))).json();res.innerHTML='';
   if(!r.length){res.textContent='ما لقيت هالاسم، جرّبي كتابة ثانية';return}
   r.slice(0,6).forEach(p=>{const d=document.createElement('div');d.className='ppo';d.innerHTML=esc(p.name_ar)+' <small>'+esc(p.gov_ar||'')+'</small>';d.onclick=()=>ask(T_.q(p.name_ar,false));res.appendChild(d)})}catch(e){}},250)};
 inp.focus();
}
log.addEventListener('click',e=>{const q=e.target.closest('[data-q]');if(q){ask(q.dataset.q);return}const t=e.target.closest('[data-t]');if(t)task(t.dataset.t)});
$('#rs').onclick=showWelcome;showWelcome();
document.addEventListener('click',e=>{if(!e.target.closest('#psearch'))$('#pres').style.display='none'});
init();

$('#pick').onclick=()=>{pickMode=!pickMode;$('#pick').classList.toggle('on',pickMode);map.getContainer().style.cursor=pickMode?'crosshair':'';if(pickMode)go('mapPage')};
map.on('click',e=>{if(!pickMode)return;pickMode=false;$('#pick').classList.remove('on');map.getContainer().style.cursor='';
 if(pickMarker)map.removeLayer(pickMarker);pickMarker=L.marker(e.latlng).addTo(map);pendingPoint={lon:+e.latlng.lng.toFixed(6),lat:+e.latlng.lat.toFixed(6)};
 setChat(true);ask('حلل هذا الموقع: هل المعاصر كافية وأين أفضل مكان لبناء معصرة؟')});
