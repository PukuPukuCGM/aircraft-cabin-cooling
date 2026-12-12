/* Browser-local motion. Python owns physics; this clock only draws the schematic.
   Payload arrival never resets phase. No CSS/SMIL duration changes are needed. */
(function(root){
 'use strict';
 const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
 // Shared geometry for the stationary cutaway guides, moving particles and
 // rotor pivots. Positive angles turn clockwise in SVG's downward-y plane.
 const ROTORS=[{id:'compressor',cx:200,cy:555,radius:50,direction:1},
               {id:'turbine',cx:827,cy:555,radius:50,direction:-1}];
 function rounded(points,radius=7){
  const result=[points[0]];
  for(let i=1;i<points.length-1;i++){
   const a=points[i-1],b=points[i],c=points[i+1];
   const ab=Math.hypot(a[0]-b[0],a[1]-b[1]),bc=Math.hypot(c[0]-b[0],c[1]-b[1]);
   const r=Math.min(radius,ab/2,bc/2),u=[b[0]+(a[0]-b[0])*r/ab,b[1]+(a[1]-b[1])*r/ab],v=[b[0]+(c[0]-b[0])*r/bc,b[1]+(c[1]-b[1])*r/bc];
   result.push(u);
   for(let j=1;j<=8;j++){const t=j/8,q=1-t;result.push([q*q*u[0]+2*q*t*b[0]+t*t*v[0],q*q*u[1]+2*q*t*b[1]+t*t*v[1]]);}
  }
  result.push(points.at(-1));return result;
 }
 function spiral(rotor,startAngle,endAngle,startRadius,endRadius){
  const points=[];
  for(let i=0;i<=160;i++){const f=i/160,a=startAngle+(endAngle-startAngle)*f,r=startRadius+(endRadius-startRadius)*f;points.push([rotor.cx+r*Math.cos(a),rotor.cy+r*Math.sin(a)]);}
  return points;
 }
 // Six equal supply branches are a drawing assumption for the one-zone cabin.
 // Their sum is the pack mass flow; the cabin energy balance uses that total once.
 const CABIN_OUTLETS=[220,345,470,595,720,845].map((x,i)=>({id:`cabin-outlet-${i+1}-path`,x,number:i+1}));
 function cabinDistribution(total){
  total=Number.isFinite(total)?Math.max(0,total):0;
  return {total,per_outlet:total/CABIN_OUTLETS.length,outlets:CABIN_OUTLETS.map(o=>({...o,mass_flow:total/CABIN_OUTLETS.length}))};
 }
 const [compressor,turbine]=ROTORS;
 const ROUTES={
  'return-path':[[180,265],[180,385],[20,385],[20,555],[150,555]],
  // Inlet -> impeller eye -> outward clockwise scroll -> discharge.
  'compressor-core-path':[[150,555],[188,555],[200,555],...spiral(compressor,-Math.PI/2,2*Math.PI,8,50),[274,555],[300,555]],
  'hot-path':[[300,555],[400,555]],
  // One continuous three-pass passage with distinct inlet/outlet headers.
  'exchanger-core-path':rounded([[400,555],[406,555],[406,523],[614,523],[614,555],[426,555],[426,588],[632,588],[632,555],[640,555]],5),
  'hx-path':[[640,555],[735,555]],
  // Scroll inlet -> inward counterclockwise expansion -> eye/exhaust sleeve.
  'turbine-core-path':[[735,555],[777,555],...spiral(turbine,Math.PI,-Math.PI,50,12),[827,555],[900,555]],
  'cold-path':[[900,555],[1020,555],[1020,102],[870,102]],
  'cabin-roof-path':[[870,102],[220,102]],
  'cabin-return-path':[[860,252],[180,252]],
  ...Object.fromEntries(CABIN_OUTLETS.map(o=>[o.id,[[o.x,102],[o.x,138]]])),
  'outside-path':[[310,751],[490,751]],
  'outside-core-path':[[490,751],[550,751]],
  'outside-hot-path':[[550,751],[750,751]],
  'door-in-path':[[100,146],[168,146]],
  'door-out-path':[[168,208],[100,208]]
 };
 const SPACING=36;
 const OFFSETS={};
 for(const ids of [
  ['return-path','compressor-core-path','hot-path','exchanger-core-path','hx-path','turbine-core-path','cold-path','cabin-roof-path'],
  ['outside-path','outside-core-path','outside-hot-path']
 ]){let offset=0;for(const id of ids){OFFSETS[id]=offset;offset+=length(ROUTES[id]);}}
 // Stagger the six branch phases; all have the same assumed mass-flow share.
 for(const o of CABIN_OUTLETS)OFFSETS[o.id]=(o.number-1)*SPACING/CABIN_OUTLETS.length;
 function routeD(points){return points.map((p,i)=>(i?'L':'M')+p.join(' ')).join(' ');}
 // A common spacing and accumulated route offset avoid duplicate particles at
 // connected ports. The off-path spare dot is hidden rather than wrapped early.
 function slots(id,distance){
  const n=length(ROUTES[id]),phase=((distance-(OFFSETS[id]||0))%SPACING+SPACING)%SPACING;
  return Array.from({length:Math.ceil(n/SPACING)+1},(_,i)=>({distance:phase+i*SPACING,visible:phase+i*SPACING<n}));
 }
 function routeTemperature(id,f,r){
  const ends={
   'compressor-core-path':[r.t1_c,r.t2_c],
   'exchanger-core-path':[r.t2_c,r.t3_c],
   'turbine-core-path':[r.t3_c,r.t4_c],
   'outside-core-path':[r.outside_c,r.outside_exit_c]
  };
  if(ends[id])return ends[id][0]+(ends[id][1]-ends[id][0])*clamp(f,0,1);
  if(id==='hot-path')return r.t2_c;if(id==='hx-path')return r.t3_c;
  if(id.startsWith('cabin-outlet-')||['cold-path','cabin-roof-path'].includes(id))return r.t4_c;
  if(id==='outside-path'||id==='door-in-path')return r.outside_c;
  if(id==='outside-hot-path')return r.outside_exit_c;
  return r.t1_c;
 }
 function length(points){return points.slice(1).reduce((s,p,i)=>s+Math.hypot(p[0]-points[i][0],p[1]-points[i][1]),0);}
 function pointAt(points,distance){
  const total=length(points);let d=((distance%total)+total)%total;
  for(let i=1;i<points.length;i++){
   const a=points[i-1],b=points[i],n=Math.hypot(b[0]-a[0],b[1]-a[1]);
   if(d<=n)return{x:a[0]+(b[0]-a[0])*d/n,y:a[1]+(b[1]-a[1])*d/n};d-=n;
  }
  return{x:points[0][0],y:points[0][1]};
 }
 class MotionClock{
  constructor(){this.last=null;this.channels={};this.active=false;}
  target(name,speed){
   const c=this.channels[name]||(this.channels[name]={position:0,speed:0,target:0});
   c.target=Number.isFinite(speed)?Math.max(0,speed):0;
   if(c.target===0)c.speed=0; // A tripped/isolated pack must not keep spinning.
  }
  setActive(value){value=!!value;if(this.active!==value)this.last=null;this.active=value;}
  reset(){this.last=null;for(const c of Object.values(this.channels)){c.position=0;c.speed=0;}}
  frame(timestamp){
   if(!Number.isFinite(timestamp))return;
   if(this.last===null){this.last=timestamp;return;}
   const elapsed=(timestamp-this.last)/1000;this.last=timestamp;
   // Background tabs and suspended iframes resume from the same position.
   if(!this.active||elapsed<=0||elapsed>.25)return;
   const dt=Math.min(elapsed,.05),blend=1-Math.exp(-dt/.24);
   for(const c of Object.values(this.channels)){
    const before=c.speed;c.speed+=(c.target-c.speed)*blend;
    c.position=c.position+(before+c.speed)*.5*dt;
   }
  }
  position(name){return this.channels[name]?.position||0;}
 }
 function missionVisual(s){
  const r=s.row,t=s.time_s,full=clamp(r.passengers/180,0,1),faults=['Compressor recovery','Blocked exchanger','Airflow recovery','Mystery fault'];
  let v={theme:'sandbox',phase:'GROUND LAB',title:'Free play',detail:'Change loads and inspect the response.',progress:full,meter:`${r.passengers.toFixed(0)} / 180 seats occupied`,bridge:false,direction:0,cart:false};
  if(s.scenario==='Boarding'||s.scenario==='Deplaning'){
   const boarding=s.scenario==='Boarding';v={...v,theme:boarding?'boarding':'deplaning',title:s.scenario,bridge:true,direction:r.door_open>.01&&t<600?(boarding?1:-1):0,
    phase:t<600?(boarding?'PASSENGERS ENTERING':'PASSENGERS EXITING'):'DOORS CLOSED · HOLD COMFORT',
    progress:boarding?full:1-full,meter:`${(180*(boarding?full:1-full)).toFixed(0)} / 180 ${boarding?'boarded':'deplaned'}`,
    detail:`Door ${(100*r.door_open).toFixed(0)}% open · passenger heat ${(r.passengers*.08).toFixed(1)} kW`};
  }else if(s.scenario==='Hot day')v={...v,theme:'hotday',title:'Hot day',phase:t<300?'HEAT BUILDUP APPROACHING':t<600?'OUTSIDE AIR WARMING':'40 °C ENVIRONMENT',progress:clamp((r.outside_c-30)/10,0,1),meter:`Outside air ${r.outside_c.toFixed(1)} °C / 40 °C`,detail:`Sun ${r.solar_wm2.toFixed(0)} W/m² · shades ${(r.shade*100).toFixed(0)}% closed`};
  else if(s.scenario==='Energy saver')v={...v,theme:'energy',title:'Energy saver',phase:'COMFORT WITHIN AN ENERGY BUDGET',progress:clamp(r.energy_kwh/7.5,0,1),meter:`${r.energy_kwh.toFixed(2)} / 7.50 kWh used`,detail:`${Math.max(0,7.5-r.energy_kwh).toFixed(2)} kWh remaining · maintain 22–25 °C`};
  else if(s.scenario==='Cabin cooldown')v={...v,theme:'cooldown',title:'Cabin cooldown',phase:r.cabin_c<=25?'TARGET REACHED · HOLD COMFORT':'HOT CABIN · PULL DOWN TO 25 °C',progress:clamp((32-r.cabin_c)/7,0,1),meter:`${r.cabin_c.toFixed(1)} °C → target 25 °C`,detail:`Reach 25 °C by 10:00 · ${(r.cooling_w/1000).toFixed(1)} kW cooling`};
  else if(faults.includes(s.scenario)){
   const theme={'Compressor recovery':'compressor','Blocked exchanger':'exchanger','Airflow recovery':'restriction','Mystery fault':'mystery'}[s.scenario];
   v={...v,theme,cart:true,title:s.scenario,phase:t<240?'BASELINE · MONITOR INSTRUMENTS':s.service_remaining>0?'GROUND SERVICE IN PROGRESS':s.fault_active?'DISTURBANCE · DIAGNOSE FROM READINGS':'RECOVERY · VERIFY COMFORT',
    progress:t<240?t/240:s.service_remaining>0?1-s.service_remaining/60:s.fault_active?0:1,
    meter:t<240?`Disturbance at 04:00 · ${(240-t).toFixed(0)} s to onset`:s.service_remaining>0?`${s.service_remaining.toFixed(0)} s service remaining`:`Measured / commanded ${r.actual_flow.toFixed(2)} / ${r.requested_flow.toFixed(2)} kg/s`,
    detail:theme==='compressor'?'Monitor compressor work and pack flow.':theme==='exchanger'?'Monitor exchanger temperature drop and heat rejection.':theme==='restriction'?'Compare measured flow with the command.':'Use temperatures, power and flow; the scene does not reveal the hidden fault.'};
  }
  if(s.stats.complete)v.phase='RUN COMPLETE · REVIEW DEBRIEF';
  return v;
 }
 const api={MotionClock,ROUTES,ROTORS,CABIN_OUTLETS,cabinDistribution,OFFSETS,SPACING,routeD,slots,routeTemperature,length,pointAt,missionVisual};
 if(typeof module!=='undefined'&&module.exports)module.exports=api;
 root.CoolingMotion=api;
})(typeof window!=='undefined'?window:globalThis);
