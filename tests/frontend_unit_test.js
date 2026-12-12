/* DOM-shim unit test, NOT a real-browser layout or Streamlit runtime test.
   Uses Node built-ins only. Run: node tests/frontend_unit_test.js */
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert');
const path=require('node:path');
const html=fs.readFileSync(path.join(__dirname,'../frontend/index.html'),'utf8');
const htmlOnly=html.split('<script>')[0].replace(/<style>[\s\S]*?<\/style>/g,'');
class Element{
 constructor(tag,attrs={}){this.tagName=tag;this.attrs=attrs;this.children=[];this._text='';this.parentNode=null;this._value=attrs.value;this.dataset={};for(const[k,v]of Object.entries(attrs))if(k.startsWith('data-'))this.dataset[k.slice(5)]=v;this.style={setProperty(k,v){this[k]=v}};this.disabled=false;this.hidden='hidden'in attrs;this.checked='checked'in attrs;this.classList={toggle:(name,on)=>{let a=new Set((this.attrs.class||'').split(' '));if(on===undefined)on=!a.has(name);on?a.add(name):a.delete(name);this.attrs.class=[...a].join(' ');return on;}};}
 setAttribute(k,v){this.attrs[k]=String(v);if(k.startsWith('data-'))this.dataset[k.slice(5)]=String(v);}
 getAttribute(k){return this.attrs[k]??null;}
 get id(){return this.attrs.id;}
 set className(v){this.attrs.class=v;}
 get className(){return this.attrs.class||'';}
 get value(){if(this._value!==undefined)return String(this._value);return this.tagName==='select'?(this.children[0]?.value??''):this.attrs.value??this.textContent;}
 set value(v){this._value=String(v);}
 get firstChild(){return this.children[0];}
 get textContent(){return this._text+this.children.map(x=>x.textContent||'').join('');}
 set textContent(v){this.children=[];this._text=String(v);}
 appendChild(x){x.parentNode=this;this.children.push(x);return x;}
 append(...xs){xs.forEach(x=>this.appendChild(x));}
 replaceChildren(...xs){this.children=[];this._text='';this.append(...xs);}
 getBoundingClientRect(){return{height:1700,width:1400};}
 pauseAnimations(){this.paused=true;}unpauseAnimations(){this.paused=false;}
 click(){if(this.onclick)this.onclick();}
}
const root=new Element('root'),stack=[root],voidTags=new Set(['meta','input','link','br','hr','img']);
for(const token of htmlOnly.matchAll(/<\/?([A-Za-z][\w:-]*)\b([^>]*)>|([^<]+)/g)){
 if(token[3]){stack.at(-1)._text+=token[3].trim();continue;}
 const whole=token[0],tag=token[1];if(whole.startsWith('</')){if(stack.length>1)stack.pop();continue;}
 const attrs={};for(const a of token[2].matchAll(/([^\s=\/]+)(?:="([^"]*)"|='([^']*)')?/g))attrs[a[1]]=a[2]??a[3]??'';
 const el=stack.at(-1).appendChild(new Element(tag,attrs));if(!voidTags.has(tag)&&!whole.endsWith('/>'))stack.push(el);
}
function descendants(el){return el.children.flatMap(c=>[c,...descendants(c)]);}
function matches(el,sel){if(typeof el.tagName!=='string')return false;if(sel.startsWith('#'))return el.id===sel.slice(1);if(sel.startsWith('.'))return el.className.split(' ').includes(sel.slice(1));if(sel==='[data-control]')return 'control'in el.dataset;return el.tagName===sel;}
const doc={body:descendants(root).find(e=>e.tagName==='body'),documentElement:descendants(root).find(e=>e.tagName==='html'),activeElement:null,
 getElementById:id=>descendants(root).find(e=>e.id===id),createElement:tag=>new Element(tag),createElementNS:(ns,tag)=>new Element(tag),
 createTextNode:text=>({textContent:String(text),children:[]}),querySelectorAll:selector=>{const parts=selector.split(' ');return descendants(root).filter(el=>matches(el,parts.at(-1))&&(parts.length===1||(()=>{let p=el.parentNode;while(p){if(matches(p,parts[0]))return true;p=p.parentNode;}return false;})()));}};
const messages=[],listeners={};const parent={postMessage:m=>messages.push(m)};
const animationFrames=[];
const window={parent,addEventListener:(n,fn)=>listeners[n]=fn,requestAnimationFrame:fn=>{animationFrames.push(fn);return animationFrames.length;}};
const context={document:doc,window,ResizeObserver:class{observe(){}},setInterval(){},setTimeout(){},clearTimeout(){},
 URL:{createObjectURL:()=> 'blob:test',revokeObjectURL(){}},Blob,console,Date,confirm:()=>true};
vm.createContext(context);vm.runInContext(fs.readFileSync(path.join(__dirname,'../frontend/animation.js'),'utf8'),context,{filename:'frontend/animation.js'});vm.runInContext(html.match(/<script>([\s\S]*?)<\/script>/)[1],context,{filename:'frontend/index.html'});
const fixture=JSON.parse(fs.readFileSync(path.join(__dirname,'../evidence/frontend_fixture.json'),'utf8'));
function render(payload){listeners.message({source:parent,data:{type:'streamlit:render',args:{payload}}});}
render(fixture);
// Optional static SVG review output; this does not render a browser or test layout.
let saveReviewSvg=null;
if(process.env.SVG_REVIEW_DIR){
 const out=process.env.SVG_REVIEW_DIR;fs.mkdirSync(out,{recursive:true});
 const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;');
 function xml(el){if(!el.tagName)return esc(el.textContent);const attrs={...el.attrs};const style=Object.entries(el.style).filter(([k,v])=>typeof v!=='function').map(([k,v])=>k.replace(/[A-Z]/g,c=>'-'+c.toLowerCase())+':'+v).join(';');if(style)attrs.style=(attrs.style?attrs.style+';':'')+style;return '<'+el.tagName+Object.entries(attrs).map(([k,v])=>' '+k+'="'+esc(v)+'"').join('')+'>'+esc(el._text||'')+el.children.map(xml).join('')+'</'+el.tagName+'>';}
 vm.runInContext('renderThermo()',context);
 saveReviewSvg=id=>{const el=doc.getElementById(id);if(!el)return;el.attrs.xmlns='http://www.w3.org/2000/svg';let result=xml(el).replace(/(<svg[^>]*>)/,'$1<style>'+html.match(/<style>([\s\S]*?)<\/style>/)[1]+'</style>');result=result.replace('var(--muted)','#9fb3c8').replace('var(--green)','#77e5b1');fs.writeFileSync(path.join(out,id+'.svg'),result);};
 for(const id of ['system','ts-chart','cop-gauge'])saveReviewSvg(id);
}
assert.equal(doc.getElementById('scenario-name').textContent,'Free play');
assert.equal(doc.getElementById('seat-grid').children.length,180);
assert.equal(doc.getElementById('mission-grid').children.length,10);
assert.equal(doc.getElementById('comfort-status').textContent,fixture.status);
doc.getElementById('mode-manual').click();assert.equal(messages.at(-1).value.action,'controls');assert.equal(messages.at(-1).value.data.changes.automatic,false);
doc.getElementById('diagnose').click();assert.equal(messages.at(-1).value.action,'diagnose');
doc.getElementById('step').click();assert.equal(messages.at(-1).value.data.seconds,5);
const flow=doc.getElementById('flow');flow.value='.5';flow.oninput();flow.onchange();assert.equal(messages.at(-1).value.data.changes.flow,.5);
const boarding=JSON.parse(JSON.stringify(fixture));boarding.scenario='Boarding';boarding.row.passengers=90;render(boarding);
assert.equal(doc.getElementById('passengers').disabled,true);
const comparable=JSON.parse(JSON.stringify(fixture));
function saved(label,energy){return{label,scenario:'Free play',seed:23,settings:{initial_c:28},history:[...fixture.history,{...fixture.history.at(-1),time_s:60,energy_kwh:energy}],stats:{...fixture.stats,energy_kwh:energy}};}
comparable.cases=[saved('Manual A',1),saved('Automatic B',.8)];render(comparable);
vm.runInContext("showPage('compare')",context);
assert.equal(doc.getElementById('compare-empty').hidden,true);
assert.ok(doc.getElementById('comparison-table').textContent.includes('0.800'));
assert.ok(doc.getElementById('compare-temp').children.length>0);
// New engineering displays and user actions use the real frontend code.
render(fixture);
assert.equal(doc.getElementById('cop-value').textContent,fixture.row.cop.toFixed(2));
assert.equal(doc.getElementById('sound-toggle').textContent,'Sound OFF');
doc.getElementById('inspect-compressor').click();
assert.equal(messages.at(-1).value.data.component,'compressor');
assert.equal(doc.getElementById('inspector').hidden,false);
assert.ok(doc.getElementById('inspector-data').textContent.includes('Ideal outlet 2s'));
doc.getElementById('point-2').click();
assert.equal(doc.getElementById('page-thermo').hidden,false);
assert.ok(doc.getElementById('thermo-states').textContent.includes('h (kJ/kg)'));
assert.ok(doc.getElementById('ts-chart').children.length>10);
assert.ok(doc.getElementById('state-focus').textContent.startsWith('State 2:'));
assert.ok(doc.getElementById('load-breakdown').textContent.includes('Sunlight'));
assert.ok(doc.getElementById('conservation-table').textContent.includes('Run COP'));
const shade=doc.getElementById('shade');shade.value='.8';shade.oninput();shade.onchange();
assert.equal(messages.at(-1).value.data.changes.shade,.8);
doc.getElementById('acknowledge').click();assert.equal(messages.at(-1).value.action,'acknowledge');
const cold=JSON.parse(JSON.stringify(fixture));cold.row.cabin_c=16;cold.row.passengers=100;render(cold);
const coldPaint=doc.getElementById('cabin-shell').style.fill;
const hot=JSON.parse(JSON.stringify(fixture));hot.row.cabin_c=31;render(hot);
assert.notEqual(doc.getElementById('cabin-shell').style.fill,coldPaint);
const off=JSON.parse(JSON.stringify(fixture));off.row.cop=null;off.controls.on=false;render(off);
assert.equal(doc.getElementById('cop-value').textContent,'—');
assert.ok(doc.getElementById('cop-detail').textContent.includes('Undefined'));
const progress=JSON.parse(JSON.stringify(fixture));progress.run_id='boarding-test';progress.scenario='Boarding';render(progress);
assert.equal(doc.getElementById('door_open').disabled,true);
assert.equal(doc.getElementById('solar_wm2').disabled,true);
assert.equal(doc.getElementById('shade').disabled,false);
assert.equal(doc.getElementById('mission-brief').open,true);
vm.runInContext("showPage('cockpit')",context);
const finished=JSON.parse(JSON.stringify(progress));finished.time_s=1200;finished.stats.complete=true;finished.stats.passed=true;finished.events=[{time_s:240,text:'Equipment disturbance',kind:'disturbance'}];render(finished);
assert.equal(doc.getElementById('page-debrief').hidden,false);
assert.equal(doc.getElementById('debrief-verdict').textContent,'MISSION PASSED');
assert.ok(doc.getElementById('debrief-temp').children.some(e=>e.attrs.class==='event-mark'));
assert.ok(doc.getElementById('debrief-events').textContent.includes('Equipment disturbance'));
assert.ok(doc.getElementById('debrief-metrics').textContent.includes('Run cooling COP'));
// V3 pages use real Python-generated optimization, workshop and race payloads.
const advanced=JSON.parse(fs.readFileSync(path.join(__dirname,'../evidence/features_fixture.json'),'utf8'));
render(advanced);
doc.getElementById('quick-optimize').click();
assert.equal(doc.getElementById('page-optimize').hidden,false);
assert.ok(doc.getElementById('optimizer-kpis').textContent.includes('Recommended airflow'));
assert.equal(doc.getElementById('optimizer-apply').disabled,false);
assert.ok(doc.getElementById('optimizer-chart').children.length>100);
assert.ok(doc.getElementById('optimizer-results').textContent.includes('Current heat load'));
doc.getElementById('optimizer-apply').click();assert.equal(messages.at(-1).value.action,'apply_optimum');
doc.getElementById('optimizer-search').click();assert.equal(messages.at(-1).value.action,'optimize');assert.equal(messages.at(-1).value.data.min_supply_c,0);
const stale=JSON.parse(JSON.stringify(advanced));stale.optimizer.stale=true;render(stale);
assert.equal(doc.getElementById('optimizer-apply').disabled,true);
assert.ok(doc.getElementById('optimizer-status').textContent.includes('expired'));
const applied=JSON.parse(JSON.stringify(advanced));applied.optimizer.applied=true;render(applied);
assert.equal(doc.getElementById('optimizer-apply').disabled,true);
assert.ok(doc.getElementById('optimizer-status').textContent.includes('applied'));
render(advanced);doc.getElementById('quick-race').click();
assert.equal(doc.getElementById('page-competition').hidden,false);
assert.equal(doc.getElementById('race-board').hidden,false);
assert.equal(doc.getElementById('race-scenario').children.length,5);
assert.ok(doc.getElementById('race-player-kpis').textContent.includes('Comfort score'));
assert.ok(doc.getElementById('race-auto-plane').children.length>30);
assert.ok(doc.getElementById('race-comparison').textContent.includes('Player'));
doc.getElementById('race-advance').click();assert.equal(messages.at(-1).value.action,'race_step');assert.equal(messages.at(-1).value.data.seconds,60);
const raceFlow=doc.getElementById('race-flow');raceFlow.value='.7';raceFlow.oninput();raceFlow.onchange();assert.equal(messages.at(-1).value.action,'race_controls');assert.equal(messages.at(-1).value.data.changes.flow,.7);
doc.getElementById('race-pack').click();assert.equal(messages.at(-1).value.data.changes.on,false);
doc.getElementById('race-start').click();assert.equal(messages.at(-1).value.action,'race_start');
doc.getElementById('pause-all').click();assert.equal(messages.at(-1).value.action,'pause_all');
doc.getElementById('race-export').click();assert.equal(messages.at(-1).value.action,'race_export');
render(advanced.workshop_fixture);doc.getElementById('quick-workshop').click();
assert.equal(doc.getElementById('page-workshop').hidden,false);
assert.equal(doc.getElementById('workshop-install').disabled,false);
assert.equal(doc.getElementById('workshop-compressor').children.length,3);
assert.ok(doc.getElementById('workshop-compressor-info').textContent.includes('0.88'));
assert.ok(doc.getElementById('workshop-reference').textContent.includes('Proposed'));
doc.getElementById('workshop-budget').value='1';doc.getElementById('workshop-budget').oninput();assert.equal(doc.getElementById('workshop-install').disabled,true);
doc.getElementById('workshop-budget').value='150';doc.getElementById('workshop-budget').oninput();
doc.getElementById('workshop-install').click();assert.equal(messages.at(-1).value.action,'install_hardware');assert.equal(messages.at(-1).value.data.choices.compressor,'efficient');
doc.getElementById('workshop-turbine').value='lightweight';doc.getElementById('workshop-turbine').onchange();assert.equal(messages.at(-1).value.action,'workshop_preview');
render(advanced);doc.getElementById('quick-flows').click();
assert.equal(doc.getElementById('page-flows').hidden,false);
assert.equal(doc.getElementById('energy-flow-buttons').children.length,7);
assert.ok(doc.getElementById('energy-flow-chart').children.length>10);
doc.getElementById('energy-flow-buttons').children[1].click();
assert.ok(doc.getElementById('energy-flow-title').textContent.includes('Cabin heat removed'));
assert.ok(doc.getElementById('energy-flow-equation').textContent.includes('cp'));
assert.ok(doc.getElementById('energy-flow-residual').textContent.includes('Boundary residual'));
if(saveReviewSvg)for(const id of ['energy-flow-chart','optimizer-chart','race-player-plane','race-auto-plane','race-temperature','race-energy'])saveReviewSvg(id);

// V4: drive the real RAF loop, with one scheduled callback at every frame.
function frameAt(t){assert.equal(animationFrames.length,1,'one animation loop');animationFrames.shift()(t);assert.equal(animationFrames.length,1,'no loop duplication');}
const live=JSON.parse(JSON.stringify(fixture));live.running=true;render(live);
frameAt(0);frameAt(16);frameAt(32);
const rotor=doc.getElementById('compressor-rotor'),startAngle=rotor.getAttribute('transform');
for(let i=3;i<65;i++){if(i%3===0)render(live);frameAt(i*16);}
assert.notEqual(rotor.getAttribute('transform'),startAngle,'payload updates do not freeze rotation');
const movingAngle=rotor.getAttribute('transform');live.running=false;render(live);frameAt(1056);frameAt(1072);
assert.equal(rotor.getAttribute('transform'),movingAngle,'pause freezes at current angle');
live.running=true;render(live);frameAt(1088);frameAt(1104);assert.notEqual(rotor.getAttribute('transform'),movingAngle);
const stopped=JSON.parse(JSON.stringify(live));stopped.row.actual_flow=0;render(stopped);
stopped.row.door_flow=.4;stopped.row.door_open=1;render(stopped);
assert.ok(vm.runInContext("motionClock.channels['door-in-path'].target>0",context),'door flow remains independent of pack');
const stoppedAngle=rotor.getAttribute('transform');frameAt(1120);frameAt(1136);assert.equal(rotor.getAttribute('transform'),stoppedAngle,'zero flow stops rotors');
assert.equal(doc.getElementById('particles').children.some(x=>x.children.length),false,'no SMIL particles');
for(const dot of doc.getElementById('particles').children){assert.ok(Number.isFinite(Number(dot.getAttribute('cx'))));assert.ok(Number.isFinite(Number(dot.getAttribute('cy'))));}
render(live);doc.hidden=true;frameAt(1152);const hiddenAngle=rotor.getAttribute('transform');frameAt(1168);assert.equal(rotor.getAttribute('transform'),hiddenAngle);doc.hidden=false;
frameAt(1184);frameAt(1200);assert.notEqual(rotor.getAttribute('transform'),hiddenAngle);
const themes=new Set();
for(const mission of fixture.scenarios){const scene=JSON.parse(JSON.stringify(fixture));scene.scenario=mission.name;render(scene);themes.add(doc.getElementById('mission-scene').getAttribute('data-theme'));if(saveReviewSvg){saveReviewSvg('system');fs.copyFileSync(path.join(process.env.SVG_REVIEW_DIR,'system.svg'),path.join(process.env.SVG_REVIEW_DIR,mission.name.replaceAll(' ','_')+'.svg'));}}
const reversed=JSON.parse(JSON.stringify(fixture));reversed.row.hx_w=-1000;render(reversed);assert.equal(doc.getElementById('heat-only-label').textContent,'HEAT ONLY ↑');
assert.equal(themes.size,10,'all ten missions have distinct scene identities');
const scene=JSON.parse(JSON.stringify(fixture));scene.scenario='Boarding';scene.time_s=300;scene.row.passengers=90;scene.row.door_open=1;render(scene);
assert.equal(doc.getElementById('mission-bridge').getAttribute('visibility'),'visible');
assert.equal(doc.getElementById('bridge-label').textContent,'BOARD →');assert.equal(doc.getElementById('scene-progress').style.width,'50%');
scene.scenario='Deplaning';render(scene);assert.equal(doc.getElementById('bridge-label').textContent,'← EXIT');
scene.time_s=600;scene.row.passengers=0;scene.row.door_open=0;render(scene);assert.equal(doc.getElementById('mission-travelers').getAttribute('visibility'),'hidden');
scene.scenario='Energy saver';scene.row.energy_kwh=3.75;render(scene);assert.equal(doc.getElementById('battery-charge').getAttribute('width'),'54');
scene.scenario='Mystery fault';scene.fault_active=true;scene.training=false;scene.identified=false;render(scene);
assert.equal(doc.getElementById('component-compressor').getAttribute('data-focus'),'false');assert.equal(doc.getElementById('component-heat_exchanger').getAttribute('data-focus'),'false');
assert.ok(doc.getElementById('scene-summary').textContent.includes('does not reveal'));
if(saveReviewSvg){const snapshots=JSON.parse(fs.readFileSync(path.join(__dirname,'../evidence/mission_scenes.json'),'utf8'));for(const [name,payload]of Object.entries(snapshots)){render(payload);frameAt(1300);saveReviewSvg('system');fs.copyFileSync(path.join(process.env.SVG_REVIEW_DIR,'system.svg'),path.join(process.env.SVG_REVIEW_DIR,name.replaceAll(' ','_')+'_active.svg'));}}
render(fixture);
// V4.2: every drawn supply branch is animated and the split preserves mass.
const supplyGeometry=require('../frontend/animation.js');
assert.equal(doc.getElementById('supply-branches').children.length,6);
const branchRun=JSON.parse(JSON.stringify(live));branchRun.row.actual_flow=1.2;branchRun.running=true;render(branchRun);frameAt(1600);frameAt(1616);
let branchTotal=0;
for(const outlet of supplyGeometry.CABIN_OUTLETS){
 const path=doc.getElementById(outlet.id);branchTotal+=Number(path.getAttribute('data-mass-flow'));
 assert.equal(path.getAttribute('d'),supplyGeometry.routeD(supplyGeometry.ROUTES[outlet.id]));
 const dots=doc.getElementById('particles').children.filter(d=>d.dataset.path===outlet.id);
 assert.ok(dots.some(d=>d.getAttribute('visibility')==='visible'&&d.style.opacity==='1'));
 assert.ok(vm.runInContext(`motionClock.channels['${outlet.id}'].target>0`,context));
}
assert.ok(Math.abs(branchTotal-1.2)<1e-12);
assert.ok(doc.getElementById('distribution-label').textContent.includes('0.200 kg/s per outlet'));
branchRun.row.actual_flow=.003;render(branchRun);for(const o of supplyGeometry.CABIN_OUTLETS)assert.ok(vm.runInContext(`motionClock.channels['${o.id}'].target>0`,context),'small positive pack flow reaches all outlets');
branchRun.row.actual_flow=0;render(branchRun);for(const o of supplyGeometry.CABIN_OUTLETS){assert.equal(vm.runInContext(`motionClock.channels['${o.id}'].target`,context),0);assert.ok(doc.getElementById('particles').children.filter(d=>d.dataset.path===o.id).every(d=>d.style.opacity==='0'));}
render(live);
console.log('PASS V4.2: six real SVG branches animate, outlet shares sum to total pack flow, labels use kg/s, small flow reaches all outlets and zero flow stops every branch.');
// Actual mounted SVG paths must be the same paths sampled by the particles.
const geometry=require('../frontend/animation.js');
for(const [id,points]of Object.entries(geometry.ROUTES))assert.equal(doc.getElementById(id).getAttribute('d'),geometry.routeD(points));
assert.equal(doc.getElementById('exchanger-passage-inner').getAttribute('d'),doc.getElementById('exchanger-core-path').getAttribute('d'));
for(const rotor of geometry.ROTORS){
 const ring=doc.getElementById(rotor.id+'-ring'),eye=doc.getElementById(rotor.id+'-eye');
 assert.equal(Number(ring.getAttribute('cx')),rotor.cx);assert.equal(Number(ring.getAttribute('cy')),rotor.cy);
 assert.equal(Number(eye.getAttribute('cx')),rotor.cx);assert.equal(Number(eye.getAttribute('cy')),rotor.cy);
 assert.ok(doc.getElementById(rotor.id+'-rotor').getAttribute('transform').endsWith(` ${rotor.cx} ${rotor.cy})`));
}
assert.equal(doc.getElementById('heat-plume').getAttribute('transform'),null,'heat marks stay attached to fins');
if(saveReviewSvg){render(live);for(let i=0;i<8;i++){frameAt(1640+i*32);saveReviewSvg('system');fs.copyFileSync(path.join(process.env.SVG_REVIEW_DIR,'system.svg'),path.join(process.env.SVG_REVIEW_DIR,'alignment_frame_'+i+'.svg'));}}
console.log('PASS V4.1: actual SVG guides match sampled routes, rotor hubs/rings/pivots agree, fin heat marks are fixed, plus V4 continuous-clock and mission-scene checks.');
console.log('PASS V4: one RAF loop, phase survives repeated payloads, pause/resume, zero-flow trip, hidden-tab hold, finite particles, ten distinct scenes, occupancy/direction/closed-door cues, live energy gauge and mystery-fault concealment.');

// Optional sound is exercised with a Web Audio double. No actual audio is emitted.
(async()=>{
 let tones=0;
 window.AudioContext=class{constructor(){this.currentTime=0;this.destination={};}async resume(){}createOscillator(){return{frequency:{value:0},connect(){},start(){tones++;},stop(){}};}createGain(){return{connect(){},gain:{setValueAtTime(){},exponentialRampToValueAtTime(){}}};}};
 assert.equal(tones,0);
 await doc.getElementById('sound-toggle').onclick();assert.equal(tones,1);
 const alarm=JSON.parse(JSON.stringify(fixture));alarm.run_id='audio-run';alarm.alerts=[{code:'TEST',label:'TEST CAUTION',level:'caution',active:true,acknowledged:false,occurrence:1}];render(alarm);assert.equal(tones,2);
 render(alarm);assert.equal(tones,2);
 alarm.alerts[0].acknowledged=true;alarm.alerts[0].occurrence=2;render(alarm);assert.equal(tones,2);
 await doc.getElementById('sound-toggle').onclick();alarm.alerts[0].occurrence=3;alarm.alerts[0].acknowledged=false;render(alarm);assert.equal(tones,2);
 console.log('PASS: original controls, 180 seats, 10 scenarios, saved comparisons, COP/null handling, component inspection, T–s selection, load/conservation tables, thermal colors, mission locks, briefing, debrief event graphs, acknowledge action and optional sound/repeat suppression; V3 optimizer/search/apply/staleness, split-screen race actions, workshop preview/budget/install and seven clickable energy flows.');
 console.log('LIMITATION: DOM and Web Audio doubles do not verify browser layout, audible sound, SVG timing, downloads or the real Streamlit bridge.');
})().catch(error=>{console.error(error);process.exitCode=1;});
