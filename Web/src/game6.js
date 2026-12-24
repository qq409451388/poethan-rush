const icons={
flag:'<path d="M5 22V3m0 1c5-4 10 4 16 0v11c-6 4-11-4-16 0"/>',
left:'<path d="m15 5-7 7 7 7"/>',right:'<path d="m9 5 7 7-7 7"/>',
arrows:'<path stroke-width="3.4" d="m3 5 7 7-7 7m10-14 7 7-7 7"/>',
car:'<path d="m3 11 3-6h12l3 6v7H3zm0 0h18M6 14h2m8 0h2M5 18v2m14-2v2"/>',
keyboard:'<rect x="1.5" y="5" width="21" height="14" rx="2"/><path d="M5 9h.2m3.2 0h.2m3.2 0h.2m3.2 0h.2m3.2 0h.2M5 12h.2m3.2 0h.2m3.2 0h.2m3.2 0h.2m3.2 0h.2M8 15.4h8"/>',
full:'<path d="M3 9V3h6M3 15v6h6m6 0h6v-6M15 3h6v6"/>',
vol:'<path d="M3 9h4l5-5v16l-5-5H3zm13-1a6 6 0 0 1 0 8m3-11a10 10 0 0 1 0 14"/>',
mute:'<path d="M3 9h4l5-5v16l-5-5H3zm13 0 6 6m-6 0 6-6"/>',
timer:'<circle cx="12" cy="14" r="8"/><path d="M10 2h4m4 6 2-2m-8 8 3-4"/>',
pause:'<path stroke-width="4" stroke-linecap="butt" d="M8 4v16m8-16v16"/>',
drag:'<path d="m4 9-3 3 3 3m16-6 3 3-3 3"/><rect x="7" y="3" width="10" height="18" rx="5"/><path d="M12 6v3"/>'
};
function icon(el,n){el.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.95" stroke-linecap="round" stroke-linejoin="round">'+icons[n]+'</svg>'}
document.querySelectorAll('[data-icon]').forEach(e=>icon(e,e.dataset.icon));
const garage=[{type:'m4',name:'BMW M4 Competition'},{type:'concept',name:'GT Concept'},{type:'retro',name:'R86 Classic'}];
const colors=['#f13a1f','#f5af12','#e2e7ef','#1e72da','#29c9a3','#272b37'];
const colorNames=['烈焰红','日光金','云母白','深海蓝','翡翠绿','石墨黑'],paints=[0,3,2];
const keys=new Set(),best={};
let mode='loading',dialog='',ti=0,ci=0,race,countdown=3,pausedFrom='run',acc=0,last=0,noticeTime=0,muted=false;
let soundCtx,volume,engine,rubber,skidVolume,airSound,airGain,dragX=null,frames=0;
let training=false,sensitivity=0,steadyTimer=0,firstTurn=0;
const levels=['稳健','标准','灵敏'];
const suspensionChoice=garage.map(v=>defaultSetup[v.type]);
function springInfo(){
  const s=suspensionChoice[ci];
  txt('springsBtn','悬挂 · '+setups[s].name+'  ›');
  txt('adjustSpring','悬挂 · '+setups[s].name+'　›');
}
function cycleSpring(){
  const index=suspensionChoice[ci]=(suspensionChoice[ci]+1)%setups.length;
  if(race)race.suspension=index;
  if(training)txt('jumpKeys','PgUp / PgDn 换路段　X 悬挂 · '+setups[index].name+(ti===0?'　G 天安门':''));
  try{localStorage.setItem('rush_suspension_v5',JSON.stringify(suspensionChoice))}catch{}
  springInfo();
  if(mode==='run'||mode==='countdown'){
    steadyTimer=1.4;txt('guide','悬挂 · '+setups[index].name)
  }
}
const heldKeys=new Set(),keyLog=[];
function sensitivityAt(n){
  sensitivity=n;
  if(race)race.sensitivity=n;
  try{localStorage.setItem('rush_turn_v6',String(n))}catch{}
  const label='转向 · '+levels[n];
  txt('steeringBtn',label);txt('adjust',label+'　›');
  if(mode==='run'||mode==='countdown'){
    steadyTimer=1.22;txt('guide',label)
  }
}
function clearInput(){keys.clear();heldKeys.clear();keyLog.length=0}
const show=(id,on)=>dom(id).hidden=!on,txt=(id,t)=>{if(dom(id).textContent!==String(t))dom(id).textContent=t};
const bytes=data=>{let s=atob(data),b=new Uint8Array(s.length);for(let i=0;i<s.length;i++)b[i]=s.charCodeAt(i);return b.buffer};
const recordKey='rush_v6_sprint';
function loadRecord(){try{Object.assign(best,JSON.parse(localStorage.getItem(recordKey)||'{}'))}catch{}}
function recordLap(t){if(t>0&&(!best[ti]||t<best[ti])){best[ti]=t;try{localStorage.setItem(recordKey,JSON.stringify(best))}catch{}}}
function fmt(t){
  if(!Number.isFinite(t))return '--:--.---';
  let ms=Math.round(t*1000);return [Math.floor(ms/60000),Math.floor(ms/1000)%60].map(n=>('0'+n).slice(-2)).join(':')+'.'+String(ms%1000).padStart(3,'0')
}
function modal(id=''){
  dialog=id;show('modal',!!id);for(let p of ['help','credits','paused','result'])show(p,p===id);
  document.activeElement?.blur();clearInput();
}
function setMenu(){
  if(track.runway){clearCars();createWorld(ti)}
  mode='menu';training=false;modal();show('hud',false);show('menu',true);boostFX=0;drawBoost();showroom();info();updateEngine();dom('screen').style.cursor='grab'
}
function info(){
  springInfo();txt('trackno','0'+(ti+1)+' / 03');txt('carno','0'+(ci+1)+' / 03');
  dom('place').innerHTML=track.region+'<em>·</em>'+track.name;
  dom('place').classList.toggle('long',ti===1);
  txt('length',(track.length/1000).toFixed(2)+' km');txt('mood',track.tag);txt('laps','单程');
  txt('model',garage[ci].name);txt('pb',fmt(best[ti]));
  const base=carTuning[garage[ci].type].kmh;
  txt('baseKmh',base);txt('nitroKmh',base+nitroKmh);
  [...dom('destinations').children].forEach((b,i)=>b.classList.toggle('active',i===ti));
  [...dom('paint').children].forEach((b,i)=>b.classList.toggle('active',i===paints[ci]));mapTrack('course')
}
function changeTrack(index){
  if(mode!=='menu'||dialog||ti===(index+3)%3)return;
  ti=(index+3)%3;clearCars();createWorld(ti);showroom();info()
}
function changeCar(index,paint=-1){
  if(mode!=='menu'||dialog)return;
  ci=(index+garage.length)%garage.length;
  if(paint>=0)paints[ci]=paint;
  const a=previewAngle;showroom();previewAngle=a;info()
}
async function soundInit(){
  if(muted)return;
  if(soundCtx){soundCtx.resume().catch(()=>{});return}
  try{
    soundCtx=new AudioContext();let buffer=await soundCtx.decodeAudioData(bytes(ASSETS.audio));
    engine=soundCtx.createBufferSource();engine.buffer=buffer;engine.loop=true;
    volume=soundCtx.createGain();volume.gain.value=0;
    engine.connect(volume).connect(soundCtx.destination);engine.start();
    if(ASSETS.air){
      const buf=await soundCtx.decodeAudioData(bytes(ASSETS.air));
      airSound=soundCtx.createBufferSource();airSound.buffer=buf;airSound.loop=true;
      airGain=soundCtx.createGain();airGain.gain.value=0;
      airSound.connect(airGain).connect(soundCtx.destination);airSound.start()
    }
    if(ASSETS.skid){
      let skid=await soundCtx.decodeAudioData(bytes(ASSETS.skid));
      rubber=soundCtx.createBufferSource();rubber.buffer=skid;rubber.loop=true;
      skidVolume=soundCtx.createGain();skidVolume.gain.value=0;
      rubber.connect(skidVolume).connect(soundCtx.destination);rubber.start()
    }
  }catch{muted=true;icon(dom('sound'),'mute')}
}
function updateEngine(){
  if(!volume||!engine)return;
  let p=race?.player,run=mode==='run'||mode==='countdown',sp=p?.speed||0;
  const gas=keys.has('KeyW')||keys.has('ArrowUp');
  const rpm=.354+(p?.rpm||900)*.000136+(gas?.05:0)+(p?.boost>0?.038:0);
  const t=soundCtx.currentTime;
  engine.playbackRate.setTargetAtTime(clamp(rpm,.43,1.43),t,.052);
  volume.gain.setTargetAtTime(muted||!run?0:(.094+(gas?.083:0)+(p?.boost>0?.04:0))*(p?.shiftTime>0?.57:1),t,.038);
  if(airGain){
    const fast=clamp(sp/90,0,1.1);
    airSound.playbackRate.setTargetAtTime(.57+fast*.69,t,.15);
    airGain.gain.setTargetAtTime(muted||!run?0:.31*fast**2.08+.041*fast,t,.089);
  }
  if(skidVolume){
    const side=run?clamp(Math.abs(p.slip)*1.75,0,1):0;
    rubber.playbackRate.setTargetAtTime(.86+sp*.0047,t,.1);
    skidVolume.gain.setTargetAtTime(muted||!run?0:.18*side*clamp(sp/27,0,1),t,.037);
  }
}
function toggleSound(){
  muted=!muted;icon(dom('sound'),muted?'mute':'vol');dom('sound').ariaLabel=muted?'开启声音':'静音';if(!muted)soundInit();updateEngine()
}
function resetPractice(station=0){
  const r=makeRace(track,garage[ci].type,1);
  r.cars.splice(1);r.sensitivity=sensitivity;r.suspension=suspensionChoice[ci];r.rank=1;
  const s=track.runway?0:Math.max(34,station);
  Object.assign(r.player,{x:track.runway?-track.half/4:0,s,prev:s,speed:track.runway?0:33,rank:1,fuel:1});
  race=r;countdown=0;acc=0;noticeTime=0;steadyTimer=0;
  tilt=0;camYaw=0;boostFX=0;viewpointS=Infinity;
  clearTrail();
  if(skids){
    skids.destroy();skids=makeSkids(scene,track);
  }
  txt('count','');txt('notice','');txt('guide','');
}
function start(practice=false){
  if(!track)return;
  if(practice==='test'&&!track.runway){clearCars();createWorld(1,true)}
  if(track.runway)practice=true;
  training=practice===true;steadyTimer=0;
  soundInit();modal();show('menu',false);show('hud',true);mode='countdown';dom('screen').style.cursor='default';
  if(training){
    firstTurn=45;while(!track.runway&&firstTurn<1800&&Math.abs(track.at(firstTurn).curve)<.0016)firstTurn+=2;
    resetPractice();mode='run'
  }else{
    race=makeRace(track,garage[ci].type,track.laps);race.sensitivity=sensitivity;race.suspension=suspensionChoice[ci];countdown=3
  }
  noticeTime=0;acc=0;frames=0;
  show('rankpanel',!training);show('training',training&&!track.runway);show('telemetry',!!track.runway);show('mini',!track.runway);
  if(track.runway)txt('topLabel','0 – '+race.test.targets[2]);
  txt('jumpKeys','PgUp / PgDn 换路段　X 悬挂 · '+setups[suspensionChoice[ci]].name+(ti===0?'　G 天安门':''));
  txt('pauseHead',training?'练习暂停':'比赛暂停');txt('resume',training?'继续练习':'继续比赛');
  txt('raceplace',track.region+' · '+track.name);txt('total','%');
  txt('count','3');txt('guide','');txt('notice','');show('hint',true);
  startingGrid();hud(0);renderFrame();last=performance.now()
}
function pause(){
  if(!['countdown','run'].includes(mode))return;
  pausedFrom=mode;mode='pause';modal('paused');updateEngine()
}
function resume(){
  if(mode!=='pause')return;
  if(training&&race.finished){start(true);return}
  mode=pausedFrom;modal();last=performance.now();soundInit()
}
function finish(){
  if(race.test){
    mode='done';updateEngine();modal('result');
    txt('raceInfo','三亚极速测试场　/　4.00 km');txt('resultRank','直线成绩');
    dom('times').innerHTML=race.test.targets.map((k,j)=>{
      const q=race.test.times[j];
      return '<div>0 – '+k+' km/h<b>'+(q?(q.assisted?'喷射　':'')+q.time.toFixed(2)+' s':'未达到')+'</b></div>'
    }).join('')+'<div>最高时速<b>'+Math.round(race.peakSpeed*3.6)+' km/h</b></div>';
    txt('retry','重新测试');return
  }
  txt('retry','再跑一场');
  if(training){pause();txt('pauseHead','练习完成');txt('resume','再练一次');return}
  mode='done';updateEngine();modal('result');
  txt('raceInfo',track.region+' · '+track.name+'    /    '+(track.length/1000).toFixed(2)+' km');
  txt('resultRank',race.rank===1?'冠军！':'第 '+race.rank+' 名');
  dom('times').innerHTML='<div>完赛用时<b>'+fmt(race.time)+'</b></div><div>赛道最佳<b>'+fmt(best[ti])+'</b></div><div>平均时速<b>'+Math.round(track.length*3.6/race.time)+' km/h</b></div><div>最高时速<b>'+Math.round(race.peakSpeed*3.6)+' km/h</b></div>'
}
function hud(dt){
  let p=race.player,km=Math.round(p.speed*3.6);
  txt('gear',String(p.gear+1));
  dom('revs').style.clipPath='inset(0 '+(100-100*clamp(p.rpm/7200,0,1)).toFixed(1)+'% 0 0)';
  txt('rank',race.rank);txt('lap',Math.floor(100*clamp(p.s/track.length,0,1)));txt('time',fmt(race.time));txt('fast','距终点  '+(Math.max(0,track.length-p.s)/1000).toFixed(2)+' km');txt('km',km);
  txt('nitrotxt',p.nitro>0?'氮气加速':p.fuel>=1?'氮气就绪':p.drift&&p.goodSlide>0?'漂移集气':'N₂O');
  dom('fuel').style.transform='scaleX('+clamp(p.nitro>0?p.nitro/2.5:p.fuel,0,1)+')';
  dom('gauge').classList.toggle('activeBoost',p.nitro>0);
  dom('gauge').classList.toggle('charged',p.nitro<=0&&p.fuel>=1);
  if(!training&&(race.events.length||race.finished))for(let l of race.lapTimes)recordLap(l);
  if(race.events.length){
    const e=race.events[race.events.length-1];race.events.length=0;noticeTime=e.kind==='lap'?1.64:1.07;
    txt('notice',e.text);dom('notice').style.color=e.kind==='hit'?'#ffae67':e.kind==='nitro'?'#76f1ff':'var(--lime)'
  }
  noticeTime-=dt;if(noticeTime<0)txt('notice','');
  steadyTimer=Math.max(0,steadyTimer-dt);
  if(frames%3===0){
    if(!race.test)mapTrack('mini');
    let advice='';
    if(p.speed>8)for(let s=16;s<Math.min(245,p.speed*2.85);s+=8){
      let k=track.at(p.s+s).curve;
      if(Math.abs(k)>.0021){
        const ahead=track.at(p.s+s+36).curve;
        const tight=Math.max(Math.abs(k),k*ahead>0?Math.abs(ahead):0)*p.speed*p.speed>64;
        advice=(k>0?'右弯  ❯❯':'❮❮  左弯')+(tight?'  ·  减速':'');break
      }
    }
    if(!steadyTimer)txt('guide',track.length-p.s<205?'冲刺  ·  '+Math.max(0,Math.round(track.length-p.s))+' m':advice)
  }
  if(p.tokens>0)txt('notice','松开再按 ↑  ·  小喷');
  else if(p.drift&&p.goodSlide>.052)txt('notice',p.slideDir>0?'拖漂中  ·  ← 反打收车':'拖漂中  ·  → 反打收车');
  const sector=race.test?'极速测试场':sections[ti][sectionNo(ti,p.s)][1];
  const inSquare=!race.test&&ti===0&&p.s>7730&&p.s<8210;
  dom('hud').classList.toggle('square',inSquare);
  txt('raceplace',training?'练习  /  '+sector:track.region+' · '+sector);
  if(race.test){
    const q=race.test;
    txt('raceplace','三亚  /  极速测试场');
    txt('testDist',Math.floor(p.s)+' m');
    for(let i=0;i<3;i++){
      const t=q.times[i];
      txt('split'+i,t?(t.assisted?'喷射 ':'')+t.time.toFixed(2)+' s':'—');
      dom('split'+i).classList.toggle('completed',!!t);
    }
    txt('testNote',!q.started?'按住 ↑ 起跑，自动开始计时':q.assisted?'已用喷射　·　R 重新测试':'未用喷射　·　R 重新测试');
    if(!steadyTimer&&p.s<track.length-205)txt('guide',!q.started?'↑  起步':q.times[2]&&p.fuel===1?'Ctrl  氮气冲刺':'');
  }else if(training){
    const distance=Math.max(0,Math.round(firstTurn-p.s));
    const top=carTuning[garage[ci].type].kmh;
    const straight=p.fuel===1?(km<top?'按住 ↑ 提速，轻点方向微调，Ctrl 冲刺':'现在按 Ctrl，可冲到 '+(top+nitroKmh)+' km/h'):p.nitro>0?'保持 ↑ 加速，轻点方向键微调':'轻点方向键微调，按 R 回到直道';
    txt('lesson',p.drift?'保持 ↑ + Shift 拖漂，反打收车':distance>200?straight:distance>0?'右弯还有 '+distance+' 米，入弯时点 → + Shift':'点按方向微调，长按转弯。按 R 回到直道');
  }
  txt('count',training?'':countdown>0?Math.ceil(countdown):race.time<.77?'GO!':'');show('hint',!training&&(race.time<4.5||p.speed<2.5));drawBoost()
}
function advance(dt,now){
  if(mode==='countdown'){
    countdown-=dt;
    if(countdown<=0){mode='run';countdown=0;keyLog.length=0;for(let k of keys)heldKeys.add(k)}
  }else if(mode==='run'){
    const down=(...codes)=>codes.some(k=>heldKeys.has(k));
    acc+=dt;
    while(acc>=1/120){
      const end=now-1000*(acc-1/120);
      while(keyLog.length&&keyLog[0].t<=end){
        const {code,held}=keyLog.shift();
        if(held)heldKeys.add(code);else heldKeys.delete(code)
      }
      const input={gas:down('KeyW','ArrowUp'),brake:down('KeyS','ArrowDown'),steer:Number(down('KeyD','ArrowRight'))-Number(down('KeyA','ArrowLeft')),drift:down('ShiftLeft','ShiftRight'),nitro:down('KeyC','ControlLeft','ControlRight')};
      race.step(1/120,input);acc-=1/120
    }
  }
  updateCars(dt);hud(dt);updateEngine();if(race.finished)finish()
}
function loop(now){
  const dt=clamp((now-last)/1000,0,.15);last=now;clock3+=dt;frames++;
  if(mode==='menu'){previewCam();renderFrame()}
  else if(mode==='run'||mode==='countdown'){advance(dt,now);renderFrame()}
  requestAnimationFrame(loop)
}
function fullscreen(){
  if(document.fullscreenElement)document.exitFullscreen().catch(()=>{});else document.documentElement.requestFullscreen().catch(()=>{})
}
let gatePhoto;
function paintGateImage(img){
  if(!world?.gateMap)return;
  const map=world.gateMap,c=map.image.getContext('2d'),W=c.canvas.width,H=c.canvas.height;
  const factor=Math.max((W-12)/img.width,(H-12)/img.height);
  c.save();c.fillStyle='#d7ab6a';c.fillRect(0,0,W,H);
  c.beginPath();c.rect(6,6,W-12,H-12);c.clip();
  c.drawImage(img,(W-img.width*factor)/2,(H-img.height*factor)/2,img.width*factor,img.height*factor);
  c.restore();map.needsUpdate=true;
}
function controls(){
  const bind=(id,action)=>dom(id).onclick=()=>{document.activeElement?.blur();action()};
  bind('facade',()=>dom('portraitFile').click());
  dom('portraitFile').onchange=async e=>{
    const file=e.target.files[0];if(!file)return;
    try{
      const img=await createImageBitmap(file);
      gatePhoto?.close();gatePhoto=img;paintGateImage(img);
      txt('facade','挂画已替换 · 仅本次游戏有效');
      if(mode==='pause')renderFrame();
    }catch{txt('facade','无法读取图片，请重选 JPG 或 PNG')}
    e.target.value='';
  };
  bind('prevT',()=>changeTrack(ti-1));bind('nextT',()=>changeTrack(ti+1));bind('prevC',()=>changeCar(ci-1));bind('nextC',()=>changeCar(ci+1));
  [...dom('destinations').children].forEach((b,i)=>b.onclick=()=>{b.blur();changeTrack(i)});
  colors.forEach((hex,i)=>{
    const el=document.createElement('button');el.setAttribute('aria-label',colorNames[i]);el.title=colorNames[i];el.style.setProperty('--sw',hex);
    el.onclick=()=>{el.blur();changeCar(ci,i)};dom('paint').append(el)
  });
  bind('start',start);bind('again',()=>start(training));bind('retry',start);bind('sound',toggleSound);bind('full',fullscreen);
  bind('springsBtn',cycleSpring);bind('adjustSpring',cycleSpring);
  bind('testBtn',()=>start('test'));
  bind('practiceBtn',()=>start(true));bind('steeringBtn',()=>sensitivityAt((sensitivity+1)%3));bind('adjust',()=>sensitivityAt((sensitivity+1)%3));
  bind('helpBtn',()=>modal('help'));bind('raceHelp',()=>modal('help'));bind('about',()=>modal('credits'));bind('backHelp',()=>modal('help'));
  bind('ok',()=>modal(mode==='pause'?'paused':''));bind('pauseBtn',pause);bind('resume',resume);bind('leave',setMenu);bind('home',setMenu);
  bind('quality',()=>{quality=!quality;renderer.shadowMap.enabled=quality;txt('quality',quality?'高清':'流畅');resize()});
  addEventListener('keydown',e=>{
    if(mode==='loading')return;
    const code=e.code;
    if(['Tab'].includes(code)||e.target.tagName==='BUTTON'&&(code==='Enter'||code==='Space'))return;
    if(code.startsWith('Arrow')||['Enter','Space','Escape','ControlLeft','ControlRight','KeyW','KeyA','KeyS','KeyD'].includes(code))e.preventDefault();
    if(e.repeat)return;
    keys.add(code);
    if(mode==='run')keyLog.push({t:e.timeStamp,code,held:true});
    if(mode==='run'&&training&&!track.runway&&code==='KeyG'&&ti===0){
      resetPractice(7790);last=performance.now();return
    }
    if(code==='KeyX'&&(!dialog||dialog==='paused')){cycleSpring();return}
    if(/^Digit[123]$/.test(code)&&(!dialog||dialog==='paused')){sensitivityAt(Number(code.slice(-1))-1);return}
    if(code==='KeyM'){toggleSound();return}
    if(code==='KeyB'&&!dialog&&mode!=='menu'){
      speedBlur=!speedBlur;steadyTimer=1.2;txt('guide','动态模糊 · '+(speedBlur?'开':'关'));return
    }
    if(code==='KeyF'){fullscreen();return}
    if(dialog){
      if(code==='Escape'||code==='Enter'){
        if(dialog==='credits')modal('help');
        else if(dialog==='help')modal(mode==='pause'?'paused':'');
        else if(dialog==='paused')resume();
        else if(dialog==='result')code==='Enter'?start():setMenu()
      }
      return
    }
    if(mode==='menu'){
      if(code==='Enter')start();
      if(code==='KeyT')start(true);
      if(code==='KeyY')start('test');
      if(code==='KeyH')modal('help');
      if(code==='ArrowLeft')changeTrack(ti-1);if(code==='ArrowRight')changeTrack(ti+1);
      if(code==='ArrowUp'||code==='KeyQ')changeCar(ci-1);if(code==='ArrowDown'||code==='KeyE')changeCar(ci+1)
    }else if(mode==='run'||mode==='countdown'){
      if(training&&!track.runway&&(code==='PageUp'||code==='PageDown')){
        e.preventDefault();
        const spots=sections[ti],idx=sectionNo(ti,race.player.s),next=(idx+(code==='PageUp'?-1:1)+spots.length)%spots.length;
        resetPractice(spots[next][0]);last=performance.now();return
      }
      if(code==='KeyR'&&training&&!e.ctrlKey&&!e.metaKey){resetPractice();last=performance.now();return}
      if(code==='Escape'||code==='KeyP')pause();
      if(code==='KeyV')cameraMode=1-cameraMode
    }
  });
  addEventListener('keyup',e=>{keys.delete(e.code);if(mode==='run')keyLog.push({t:e.timeStamp,code:e.code,held:false})});
  addEventListener('blur',()=>{clearInput();dragX=null;pause()});
  document.addEventListener('visibilitychange',()=>{if(document.hidden)pause()});
  const view=dom('screen');
  view.onpointerdown=e=>{if(mode==='menu'&&!dialog){dragX=e.clientX;view.setPointerCapture(e.pointerId);view.style.cursor='grabbing'}};
  view.onpointermove=e=>{if(dragX!==null){previewAngle-=(e.clientX-dragX)*.007;dragX=e.clientX}};
  view.onlostpointercapture=()=>{dragX=null;if(mode==='menu')view.style.cursor='grab'}
}
async function boot(){
  loadRecord();newRenderer();tracks=locations.map((_,i)=>makeRoute(i));
  const loader=new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  await Promise.all(['trees','beijing','sanya','road','pass','m4','concept'].map(async key=>{
    if(key==='m4'||key==='concept'){
      const gltf=await loader.parseAsync(bytes(ASSETS[key]),'');models[key]=gltf.scene;
    }else{
      const im=new Image();im.src=ASSETS[key];await im.decode();images[key]=im
    }
  }));
  let preference=0;try{preference=Number(localStorage.getItem('rush_turn_v6'))}catch{}
  try{
    const saved=JSON.parse(localStorage.getItem('rush_suspension_v5'));
    suspensionChoice.forEach((s,i)=>{if([0,1,2].includes(saved?.[i]))suspensionChoice[i]=saved[i]})
  }catch{}
  sensitivityAt([0,1,2].includes(preference)?preference:0);
  controls();createWorld(0);setMenu();renderFrame();show('loading',false);last=performance.now();requestAnimationFrame(loop)
}
boot().catch(e=>{console.error(e.stack||e);txt('status','加载失败，请用支持 WebGL 的新版 Chrome 或 Edge 打开。 '+e.message)})
