const fs=require('node:fs'), assert=require('node:assert/strict'),THREE=require('../vendor/three/build/three.min.js');
const source=f=>fs.readFileSync(__dirname+'/../src/'+f+'.js','utf8');
const {makeRoute,makeRace}=new Function('THREE',['tracks','routes5','physics6'].map(source).join('\n')+';return {makeRoute,makeRace}')(THREE);
const track=makeRoute(0),hz=120;
function setup(n,s=34,v=300,spec='concept',route=track){
 const race=makeRace(route,spec,1);
 race.cars.length=1;race.suspension=n;
 const p=race.player;Object.assign(p,{s,x:0,speed:v/3.6,fuel:1});
 function step(t,steer=0,drift=false,gas=true,nitro=false,brake=false){
   for(let i=0;i<Math.round(hz*t);i++)race.step(1/hz,{gas,steer,drift,nitro,brake});
   return {s:p.s,x:p.x,speed:p.speed,angle:p.angle,slip:p.slip,roll:p.body.roll,pitch:p.body.pitch,yaw:p.spin};
 }
 return {p,race,step};
}
const rolls=[],pitches=[],counters=[];
for(const mode of [0,1,2]){
 let {p,step}=setup(mode);
 const a=step(.355,1),b=step(.04,-1);
 let t=5;
 while(t<90&&p.spin>0){step(1/120,-1);t++}
 const c=step(.17,-1);
 assert(a.yaw>0&&b.yaw>0&&c.yaw<0);
 const h=setup(mode);const brake=h.step(.45,0,false,false,false,true);
 rolls.push(Math.abs(b.roll));pitches.push(Math.abs(brake.pitch));counters.push(t);
 console.log('suspension',mode,'time to counterturn',(t/120).toFixed(3),'roll°', (b.roll*57.3).toFixed(2),'brake pitch°',(brake.pitch*57.3).toFixed(2));
}
for(const series of [rolls,pitches,counters])assert(series[0]>series[1]&&series[1]>series[2]);
const flat={...track,length:10000,at:s=>({x:0,y:0,z:-s,yaw:0,pitch:0,curve:0})};
for(const [spec,base] of [['concept',300],['m4',290]]){
 const {race,p,step}=setup(1,0,0,spec,flat);
 while(race.time<100&&p.speed*3.6<base-.001)step(1/hz);
 console.log(spec,'flat launch',race.time.toFixed(2),'s',p.s.toFixed(1),'m', (p.speed*3.6).toFixed(2),'km/h');
 assert(Math.abs(p.speed*3.6-base)<.001);
 step(2.4,0,false,true,true);
 console.log(spec,'nitro', (p.speed*3.6).toFixed(2),'km/h');
 assert(Math.abs(p.speed*3.6-base-60)<.001);
 // A full second at each speed preset is separate from the 2.5 s boost ramp.
 for(const v of [base,base+60]){
   const rig=setup(1,34,v,spec);
   const pre=rig.p.s;
   rig.step(1,0,false,true,v>base);
   console.log(spec,'one second',v,(rig.p.s-pre).toFixed(4),'m');assert(Math.abs((rig.p.s-pre)-v/3.6)<.015);
 }
}
for(const steer of [0,1]){
 const {p,step}=setup(1,1235);
 const check=step(.95,steer);
 console.log('corner held',steer,check.x.toFixed(2),check.yaw);
 assert(Math.abs(check.x)>1);
}
for(const [spec,top] of [['concept',300],['m4',290],['retro',288]])for(const n of [0,1,2]){
 const {p,step}=setup(n,1203,top,spec);
 p.fuel=.32;
 step(.14,1,true);step(2.86,0,true);assert(p.drift&&!p.wall&&p.fuel===1);
 const before=p.slip;step(.04,-1);const after=p.slip;
 assert(after>0&&p.drift);
 step(.16,-1);step(.072,0,false,false);step(.14);
 console.log(spec,'after 3s drift',n,'slip',before.toFixed(2),'40ms later',after.toFixed(2),'boost',p.mini.toFixed(2)); assert(p.mini>0&&!p.drift);
}
for(const car of ['m4','retro','concept'])for(const n of [0,1,2]){
 const r=makeRace(track,car,1);r.cars.length=1;r.suspension=n;
 Object.assign(r.player,{x:0,s:45,speed:64});
 for(const dir of [-1,1]){
   function press(n,gas,steer,drift){for(let j=0;j<n;j++)r.step(1/hz,{steer,gas,drift})}
   press(23,true,dir,true);press(4,true,0,false);press(24,true,-dir,false);press(9,false,0,false);press(14,true,0,false)
 }
 console.log(car,n,'chain',r.player.chain);assert.equal(r.player.chain,2);
}
