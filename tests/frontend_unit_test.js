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
function matches(el,sel){if(sel.startsWith('#'))return el.id===sel.slice(1);if(sel.startsWith('.'))return el.className.split(' ').includes(sel.slice(1));if(sel==='[data-control]')return 'control'in el.dataset;return el.tagName===sel;}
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
console.log('PASS: frontend initializes, builds 180 seats and 10 missions, renders model data, sends control/diagnosis/step actions, locks mission inputs and renders comparison.');
console.log('LIMITATION: a DOM shim does not verify layout, SVG animation timing, or actual Streamlit integration.');
