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
const window={parent,addEventListener:(n,fn)=>listeners[n]=fn};
const context={document:doc,window,ResizeObserver:class{observe(){}},setInterval(){},setTimeout(){},clearTimeout(){},
 URL:{createObjectURL:()=> 'blob:test',revokeObjectURL(){}},Blob,console,Date,confirm:()=>true};
vm.createContext(context);vm.runInContext(html.match(/<script>([\s\S]*?)<\/script>/)[1],context,{filename:'frontend/index.html'});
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
