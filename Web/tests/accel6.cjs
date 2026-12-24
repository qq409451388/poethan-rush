const fs=require('node:fs'),assert=require('node:assert/strict');
for(const id of [5,6]){
const {makeRace,carTuning}=new Function(fs.readFileSync(__dirname+'/../src/physics'+id+'.js','utf8')+';return {makeRace,carTuning}')();
for (const car of ['m4','concept','retro']){
  const track={length:4000,index:1,open:true,half:7.5,at:()=>({curve:0,pitch:0})};
  const r=makeRace(track,car,1);r.cars.length=1;
  let p=r.player;Object.assign(p,{x:0,s:0,fuel:1});
  const top=carTuning[car].kmh;
  const ticks=[100,160,200,250,270,280,top,top+60],stats={};
  let t=0,boosted=false;
  while(!r.finished&&ticks.length){
    r.step(1/120,{gas:true,nitro:boosted});
    const v=p.speed*3.6;
    if(v>=ticks[0]-.00001){
      const k=ticks.shift();
      stats[k]=r.time.toFixed(2)+'s/'+p.s.toFixed(0)+'m';
      if(k===top){boosted=true;t=r.time;}
    }
  }
  console.log(id,car,stats,'reach max nitro in',+(r.time-t).toFixed(3));
  if(id===6){
    assert(ticks.length===0);
    assert(r.time-t<2.5);
    assert(t>17);
  }
}
}
