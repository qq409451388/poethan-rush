const fs=require('node:fs'), assert=require('node:assert/strict'),THREE=require('../vendor/three/build/three.min.js');
const source=f=>fs.readFileSync(__dirname+'/../src/'+f+'.js','utf8');
const {makeRoute,makeRace}=new Function('THREE',['tracks','routes5','physics5'].map(source).join('\n')+';return {makeRoute,makeRace}')(THREE);
const track=makeRoute(0),hz=120;
function setup(n,s=34,v=300){
 const race=makeRace(track,'m4',1);
 race.cars.length=1;race.suspension=n;
 const p=race.player;Object.assign(p,{s,x:0,speed:v/3.6,fuel:1});
 function step(t,steer=0,drift=false,gas=true,nitro=false,brake=false){
   for(let i=0;i<Math.round(hz*t);i++)race.step(1/hz,{gas,steer,drift,nitro,brake});
   return {s:p.s,x:p.x,speed:p.speed,angle:p.angle,slip:p.slip,roll:p.body.roll,pitch:p.body.pitch,yaw:p.spin};
 }
 return {p,race,step};
}
for(const mode of [0,1,2]){
 let {p,step}=setup(mode);
 const a=step(.355,1),b=step(.04,-1);
 let t=5;
 while(t<90&&p.spin>0){step(1/120,-1);t++}
 const c=step(.17,-1);
 assert(a.yaw>0&&b.yaw>0&&c.yaw<0);
 const h=setup(mode);const brake=h.step(.45,0,false,false,false,true);
 console.log('suspension',mode,'time to counterturn',(t/120).toFixed(3),'roll°', (b.roll*57.3).toFixed(2),'brake pitch°',(brake.pitch*57.3).toFixed(2));
}
for(const v of [300,360]){
 const {p,step}=setup(1);
 step(1.3,0,false,true,v===360);const pre=p.s;step(1);
 console.log('one second',v,(p.s-pre).toFixed(4),'m');assert(Math.abs((p.s-pre)-v/3.6)<.015);
}
for(const steer of [0,1]){
 const {p,step}=setup(1,1235);
 const check=step(.95,steer);
 console.log('corner held',steer,check.x.toFixed(2),check.yaw);
 assert(Math.abs(check.x)>1);
}
for(const n of [0,1,2]){
 const {p,step}=setup(n,1203);
 step(.14,1,true);step(2.86,0,true);assert(p.drift);
 const before=p.slip;step(.04,-1);const after=p.slip;
 assert(after>0&&p.drift);
 step(.16,-1);step(.072,0,false,false);step(.14);
 console.log('after 3s drift',n,'slip',before.toFixed(2),'40ms later',after.toFixed(2),'boost',p.mini.toFixed(2)); assert(p.mini>0);
}
for(const car of ['m4','retro','concept']){
 const r=makeRace(track,car,1);r.cars.length=1;
 Object.assign(r.player,{x:0,s:45,speed:64});
 for(const dir of [-1,1]){
   function press(n,gas,steer,drift){for(let j=0;j<n;j++)r.step(1/hz,{steer,gas,drift})}
   press(23,true,dir,true);press(4,true,0,false);press(24,true,-dir,false);press(9,false,0,false);press(14,true,0,false)
 }
 console.log(car,'chain',r.player.chain);assert.equal(r.player.chain,2);
}
