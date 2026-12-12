/* Deterministic animation regression; no browser or external npm packages. */
const assert=require('node:assert/strict');
const {MotionClock,ROUTES,ROTORS,CABIN_OUTLETS,cabinDistribution,OFFSETS,SPACING,routeD,slots,routeTemperature,length,pointAt,missionVisual}=require('../frontend/animation.js');
let checks=0;function check(fn){fn();checks++;}
check(()=>{const m=new MotionClock();m.target('air',100);m.setActive(true);m.frame(0);for(let i=1;i<=600;i++){m.target('air',100);const before=m.position('air');m.frame(i*1000/60);assert.ok(m.position('air')>=before);assert.ok(m.position('air')-before<=100/60+.0001);}assert.ok(m.position('air')>970);});
check(()=>{const m=new MotionClock();m.target('rotor',250);m.setActive(true);for(let t=0;t<=1000;t+=10)m.frame(t);const x=m.position('rotor');for(let i=0;i<200;i++)m.target('rotor',350);assert.equal(m.position('rotor'),x);m.frame(1010);assert.ok(m.position('rotor')>x);assert.ok(m.position('rotor')-x<3.5);});
check(()=>{const m=new MotionClock();m.target('air',90);m.setActive(true);m.frame(0);m.frame(50);const x=m.position('air');m.setActive(false);m.frame(60);m.frame(60000);assert.equal(m.position('air'),x);m.setActive(true);m.frame(120000);assert.equal(m.position('air'),x);m.frame(120016);assert.ok(m.position('air')>x);});
check(()=>{const m=new MotionClock();m.target('fan',100);m.setActive(true);m.frame(0);m.frame(50);m.target('fan',0);const x=m.position('fan');for(let t=60;t<=1000;t+=10)m.frame(t);assert.equal(m.position('fan'),x);});
check(()=>{const m=new MotionClock();m.target('air',100);m.setActive(true);m.frame(0);m.frame(50);const x=m.position('air');m.frame(500000);assert.equal(m.position('air'),x);m.frame(500016);assert.ok(m.position('air')-x<1.6);});
check(()=>{for(const points of Object.values(ROUTES)){const n=length(points);assert.ok(n>0);for(let d=-n;d<=n*3;d+=.73){const p=pointAt(points,d);assert.ok(Number.isFinite(p.x)&&Number.isFinite(p.y));const q=pointAt(points,d+n);assert.ok(Math.abs(p.x-q.x)<1e-8&&Math.abs(p.y-q.y)<1e-8);}}});
check(()=>{const m=new MotionClock();m.target('a',NaN);m.target('b',-10);m.target('c',Infinity);m.setActive(true);m.frame(0);m.frame(16);assert.deepEqual(Object.values(m.channels).map(c=>c.position),[0,0,0]);});
check(()=>{const m=new MotionClock();m.target('x',60);m.setActive(true);m.frame(0);m.frame(16);m.reset();assert.equal(m.position('x'),0);assert.equal(m.last,null);});
// Each state-card rectangle stays outside every physical machine envelope and
// every visible cabin-loop duct. Routes and SVG drawing share one source.
check(()=>{
 const fs=require('node:fs'),path=require('node:path'),html=fs.readFileSync(path.join(__dirname,'../frontend/index.html'),'utf8');
 const cards=[...html.matchAll(/<g id="point-\d"[\s\S]*?<rect[^>]*x="(\d+)" y="(\d+)" width="(\d+)" height="(\d+)"/g)].map(m=>m.slice(1).map(Number));assert.equal(cards.length,4);
 const envelopes=[[104,478,200,154],[390,489,256,130],[735,479,181,156]];
 const overlap=(a,b)=>a[0]<b[0]+b[2]&&a[0]+a[2]>b[0]&&a[1]<b[1]+b[3]&&a[1]+a[3]>b[1];
 for(const card of cards){for(const body of envelopes)assert.ok(!overlap(card,body));for(const points of Object.values(ROUTES)){const n=length(points);for(let d=0;d<n;d+=2){const p=pointAt(points,d);assert.ok(!overlap(card,[p.x-5,p.y-5,10,10]));}}}
 assert.ok(!html.includes('animateMotion'));assert.ok(!html.includes("firstChild.setAttribute('dur'"));
});
check(()=>{const fs=require('node:fs'),s=JSON.parse(fs.readFileSync(require('node:path').join(__dirname,'../evidence/frontend_fixture.json')));s.scenario='Mystery fault';s.time_s=300;s.fault_active=true;s.training=false;s.identified=false;const a=JSON.stringify(missionVisual(s));s.fault_label='Compressor trip';const b=JSON.stringify(missionVisual(s));s.fault_label='Heat-exchanger blockage';assert.equal(a,b);assert.equal(a,JSON.stringify(missionVisual(s)));});

// V4.1 regressions for the reported alignment and duplicate-junction defects.
check(()=>{
 for(const rotor of ROTORS){
  const points=ROUTES[rotor.id+'-core-path'].filter(p=>{const r=Math.hypot(p[0]-rotor.cx,p[1]-rotor.cy);return r>=12.1&&r<=49.9;});
  let signed=0,previous=null;
  for(const p of points){const a=Math.atan2(p[1]-rotor.cy,p[0]-rotor.cx);if(previous!==null){let d=a-previous;while(d>Math.PI)d-=2*Math.PI;while(d<-Math.PI)d+=2*Math.PI;if(Math.abs(d)<.1)signed+=d;}previous=a;}
  assert.ok(signed*rotor.direction>Math.PI,'air winds in the rotor direction around its actual center');
  const route=ROUTES[rotor.id+'-core-path'];assert.ok(route.some(p=>Math.hypot(p[0]-rotor.cx,p[1]-rotor.cy)<.001),'route uses rotor eye');
 }
});
check(()=>{
 const ids=['outside-path','outside-core-path','outside-hot-path'];
 for(let distance=0;distance<180;distance+=.47){
  const locations=ids.flatMap(id=>slots(id,distance).filter(s=>s.visible).map(s=>OFFSETS[id]+s.distance)).sort((a,b)=>a-b);
  for(let i=1;i<locations.length;i++)assert.ok(Math.abs(locations[i]-locations[i-1]-SPACING)<1e-8,'consistent spacing across intake/core/exhaust');
 }
 for(let i=1;i<ids.length;i++)assert.deepEqual(ROUTES[ids[i-1]].at(-1),ROUTES[ids[i]][0]);
});
check(()=>{
 const ids=['return-path','compressor-core-path','hot-path','exchanger-core-path','hx-path','turbine-core-path','cold-path','cabin-roof-path'];
 for(let i=1;i<ids.length;i++)assert.deepEqual(ROUTES[ids[i-1]].at(-1),ROUTES[ids[i]][0],'connected component ports');
 const p=ROUTES['exchanger-core-path'];assert.deepEqual(p[0],[400,555]);assert.deepEqual(p.at(-1),[640,555]);
 assert.ok(p.some(p=>p[1]===523)&&p.some(p=>p[1]===588),'particles use all serpentine passes');
});
check(()=>{
 const r={t1_c:25,t2_c:110,t3_c:45,t4_c:0,outside_c:30,outside_exit_c:48};
 assert.equal(routeTemperature('outside-path',1,r),30);
 assert.equal(routeTemperature('outside-core-path',0,r),30);assert.equal(routeTemperature('outside-core-path',1,r),48);
 assert.equal(routeTemperature('outside-hot-path',0,r),48);
 assert.equal(routeTemperature('exchanger-core-path',0,r),110);assert.equal(routeTemperature('exchanger-core-path',1,r),45);
 assert.equal(routeTemperature('compressor-core-path',0,r),25);assert.equal(routeTemperature('turbine-core-path',1,r),0);
 for(const id of Object.keys(ROUTES))for(const s of slots(id,123.4))assert.ok(Number.isFinite(s.distance)&&typeof s.visible==='boolean');
});

check(()=>{
 assert.equal(CABIN_OUTLETS.length,6);
 assert.equal(new Set(CABIN_OUTLETS.map(o=>o.x)).size,6);
 for(const total of [0,.0005,.003,.05,.5,1,3,4]){
  const d=cabinDistribution(total);assert.equal(d.outlets.length,6);
  assert.ok(Math.abs(d.outlets.reduce((sum,o)=>sum+o.mass_flow,0)-total)<1e-12,'outlet flows sum to pack flow once');
  for(const o of d.outlets){assert.equal(o.mass_flow,total/6);assert.deepEqual(ROUTES[o.id],[[o.x,102],[o.x,138]]);}
 }
 assert.equal(ROUTES['cabin-roof-path'].at(-1)[0],Math.min(...CABIN_OUTLETS.map(o=>o.x)),'header particles end at last outlet');
});
check(()=>{
 const phases=new Set(CABIN_OUTLETS.map(o=>slots(o.id,0).filter(s=>s.visible)[0].distance));assert.equal(phases.size,6);
 for(let d=0;d<150;d+=.7)for(const outlet of CABIN_OUTLETS){
  const visible=slots(outlet.id,d).filter(s=>s.visible);assert.ok(visible.length>=1,'every vent has particles at every phase');
  for(const slot of visible){const p=pointAt(ROUTES[outlet.id],slot.distance);assert.ok(Math.abs(p.x-outlet.x)<1e-8);assert.ok(p.y>=102&&p.y<138);}
 }
 const r={t4_c:-3};for(const o of CABIN_OUTLETS)assert.equal(routeTemperature(o.id,.5,r),-3);
});
console.log(`PASS: ${checks} V4.2 motion/layout groups, including all six cabin outlets, conserved equal mass-flow split, staggered active particles and common supply temperature.`);
