// Garage ratings in km/h. The simulation uses metres and seconds throughout.
const carTuning={
  m4:     {kmh:300,launch:21.7,turn:1.00},
  concept:{kmh:300,launch:22.6,turn: .98},
  retro:  {kmh:288,launch:23.5,turn:1.05}
};
const nitroKmh=60, nitroSpeed=nitroKmh/3.6, maxSpeed=(300+nitroKmh)/3.6;
// Fixed-step arcade handling in longitudinal and lateral road coordinates.
function makeRace(track,spec='m4',laps=5){
  const L=track.length,edge=track.half-1.18,end=L*laps;
  const {abs,min,max,sign,sin,sqrt,exp,atan2}=Math;
  const clip=(x,a,b)=>x<a?a:x>b?b:x;
  const damp=(a,b,k,dt)=>a+(b-a)*(1-exp(-k*dt));
  const wrap=d=>track.open?d:d-L*Math.round(d/L);
  const tune=carTuning[spec]||carTuning.m4, topSpeed=tune.kmh/3.6;
  // Interpolate the road profile instead of recalculating a spline for every
  // AI look-ahead sample. The slight smoothing avoids jolts at segment joins.
  const N=Math.ceil(L/2.5),ds=L/N,K=new Float32Array(N),raw=new Float32Array(N);
  for(let j=0;j<N;j++)raw[j]=clip(+track.at(j*ds).curve||0,-.12,.12);
  for(let j=0;j<N;j++)
    K[j]=(raw[(j+N-2)%N]+raw[(j+N-1)%N]*2+raw[j]*3+raw[(j+1)%N]*2+raw[(j+2)%N])/9;
  function curve(s) {
    if(track.open&&(s<=0||s>=L-1))return 0;
    const t=((s%L+L)%L)/ds,j=Math.min(N-1,Math.floor(t));
    return K[j]+(K[(j+1)%N]-K[j])*(t-j);
  }
  // The approach speed includes the braking distance to arcs up ahead.
  // k is signed radians per metre; comfortable lateral acceleration is in m/s².
  function limit(s,top,lat,brakes){
    let cap=top*top;
    for(let d=0;d<225;d+=9) {
      const bend=abs(curve(s+d));
      if(bend>.001)cap=min(cap,lat/bend+2*brakes*d);
      if(d*2*brakes>=cap)break;
    }
    return max(19,sqrt(cap));
  }
  const cars=[],lane=min(2.42,edge*.46);
  const start=[-34,-6,-6.65,-19,-19.65,-32.85];
  const speeds=[0,76,74.5,80.5,75,78.5];
  for(let id=0;id<6;id++){
    const x=(id%2?1:-1)*lane;
    cars.push({id,s:start[id],x,vx:0,speed:0,steer:0,angle:0,
      braking:false,drift:false,boost:0,nitro:0,mini:0,fuel:id?.05:.32,hit:0,
      rank:id||6,lap:1,finishTime:null,
      prev:start[id],wall:0,contact:0,goodSlide:0,slideDir:0,
      plan:0,goal:x,pace:speeds[id],cap:speeds[id],lapsDone:0});
  }
  const player=cars[0],events=[];
  const race={cars,player,laps,events,step,time:0,lap:1,rank:6,lapStart:0,sensitivity:0,peakSpeed:0,
    lapTimes:[],finished:false};
  let nitroHeld=false,lastImpact=-2;
  function notify(text,kind){events.push({text,kind})}
  function contact(c,force) {
    if(c.contact<=0&&force>1.2) {
      c.hit=.32;c.contact=.46;
      if(c===player&&race.time-lastImpact>1.45){
        lastImpact=race.time;notify('发生碰撞','hit');
      }
    }
  }
  function wall(c,dt) {
    const side=sign(c.x),d=edge-abs(c.x);
    if(d>.17) {c.wall=0;return}
    if(c===player&&c.wall&&c.speed>17)c.speed=max(17,c.speed-27*dt);
    if(d>0)return;
    c.x=side*edge;
    const force=c.vx*side;
    if(force<=0)return;
    if(!c.wall) {
      const loss=clip(.07+force*.014,.07,.32);
      if(c.speed>5){
        c.speed*=1-loss;
        c.goodSlide=0;
        contact(c,force+1);
      }
    }
    if(c===player){
      c.heading=-side*(.02+min(.105,force*.005));c.spin*=.22;
      c.angle=c.heading;c.slip*=.12;
      if(c.drift)endSlide(c,false)
    }
    c.wall=side;
    // A glancing hit only costs speed once. Sustained guardrail contact
    // gradually scrubs speed while letting the driver steer free immediately.
    if(c.speed>15)c.speed=max(15,c.speed-(10+min(10,force))*dt);
    c.vx=0;
  }
  function gas(c,dt,throttle,brake,top,accel,cap,drag=0) {
    const v=c.speed,boost=c.nitro>0?1:c.mini>0?.43:0;
    top+=boost*nitroSpeed;
    const drive=accel*(1-.74*(v/top)**2)+boost*18;
    let a=brake?-(24.5+.14*v):throttle?max(1,drive):-2.2-v*.057;
    if(v>top)a=min(a,-min(14,3+(v-top)*1.6));
    const target=min(top,cap+boost*4.5);
    if(v>target)a=min(a,-min(29,(v-target)*2.5));
    else if(v>target-1&&a>0)a=min(a,(target-v)*8);
    c.speed=clip(v+(a-drag)*dt,0,maxSpeed);
    c.braking=brake||a<-8.5;
  }
  Object.assign(player,{heading:0,spin:0,slip:0,slideTime:0,returning:false,driftDown:false,gasDown:false,
    tap:0,throttleTap:0,tokens:0,window:0,chain:0,comboTime:0,entry:0,held:0,lastDir:0,catchTime:0,coastSlide:0});
  function endSlide(c,ok){
    if(ok&&c.goodSlide>.052&&c.slideTime>.093){
      c.tokens=min(c.tokens+1,2);c.window=.86;
      notify('收车成功 · 松开再按 ↑','ready')
    }
    c.drift=false;c.returning=false;c.goodSlide=0;c.slideDir=0;c.slideTime=0;c.coastSlide=0;
    c.catchTime=.19;c.held=0;c.spin*=.32;
  }
  function human(c,i,dt,k) {
    const turn=clip(+i.steer||0,-1,1),v=c.speed,throttle=!!i.gas;
    c.tap=i.drift&&!c.driftDown?.135:max(0,c.tap-dt);
    c.driftDown=!!i.drift;c.throttleTap=throttle&&!c.gasDown?.168:max(0,c.throttleTap-dt);
    c.gasDown=throttle;
    c.window=max(0,c.window-dt);c.comboTime=max(0,c.comboTime-dt);
    if(!c.comboTime)c.chain=0;if(!c.window)c.tokens=0;
    if(!i.nitro)nitroHeld=false;
    if(i.nitro&&!nitroHeld&&c.fuel>=1&&c.nitro<=0&&!i.brake) {
      nitroHeld=true;c.nitro=2.5;c.fuel=0;notify('氮气加速','nitro')
    }
    if(c.tap>0&&abs(turn)>.45&&v>9&&!i.brake&&!c.drift){
      c.tap=0;c.drift=true;c.slideDir=sign(turn);c.goodSlide=0;c.slideTime=0;
      c.returning=false;c.entry=c.heading;c.slip=c.slideDir*.094;c.coastSlide=0;
      c.speed*=.989
    }
    const slide=c.drift,dir=c.slideDir,profile=race.sensitivity;
    c.catchTime=max(0,c.catchTime-dt);
    c.held=turn&&turn===c.lastDir?c.held+dt:0;c.lastDir=turn;
    // A tap is a small correction. A longer press progressively builds lock.
    // The gain depends on speed so the same tap also works under nitro.
    const speedScale=min(1,v/6)*clip(49/max(29,v),.49,1.34);
    const ease=clip((c.held-.065)/.36,0,1);
    const ramp=ease*ease*(3-2*ease);
    const gain=[.39,.54,.72][profile]+ramp*[.41,.37,.31][profile];
    const rate=(1.29-.34*clip(v/52,0,1))*min(1,v/7)*tune.turn;
    c.steer=damp(c.steer,turn,turn===0?35:22,dt);
    const radius=clip(1-k*c.x,.69,1.34);
    const roadYaw=k*v*Math.cos(c.heading)/radius;
    const toward=turn*roadYaw>0;
    const gripRate=abs(roadYaw);
    let yawCommand=turn*gain*speedScale*tune.turn;
    // Additional lock for tight turns requires a sustained input into the bend.
    if(toward){
      const hold=clip(c.held/.19,0,1);
      const inward=clip(c.x*turn/edge,-1,1);
      const want=max(.18,gripRate+.115*(1-inward)+max(0,-c.heading*turn)*.95);
      const blend=clip(gripRate/.19,0,1)*hold;
      yawCommand=turn*(abs(yawCommand)*(1-blend)+min(want,1.24)*blend);
    }
    if(slide){
      c.slideTime+=dt;
      const opposite=turn*dir<-.1,inside=turn*dir>.1;
      if(opposite&&c.slideTime>.06)c.returning=true;
      const sustaining=throttle&&(i.drift||inside);
      c.coastSlide=sustaining?0:c.coastSlide+dt;
      if(c.returning){
        c.slip=damp(c.slip,0,opposite?19:13,dt);
        yawCommand=dir*(opposite?-.54:.04)*rate;
      }else{
        // Yaw builds quickly on entry. Once the rear is out, sustained throttle
        // holds the slip angle while steering controls how tightly the line bends.
        const blend=clip((c.slideTime-.112)/.21,0,1);
        const slideLock=blend*blend*(3-2*blend);
        const hold=inside?(i.drift?.68:.54):i.drift?.46:.35;
        const relax=clip((c.coastSlide-.98)/.68,0,1);
        c.slip=damp(c.slip,dir*hold*(1-.92*relax),inside?9:4.8,dt);
        const entry=dir*rate*(inside?(i.drift?1.29:1.02):.16);
        const arc=clip(roadYaw*dir,0,1.16);
        const line=clip(dir*c.x/edge,-1,1);
        const tighten=inside?(i.drift?.135:.092)*(1-line):0;
        const sustain=dir*((inside?1:i.drift?.90:.65)*arc+tighten);
        yawCommand=entry+(sustain-entry)*slideLock;
      }
      if(!c.wall&&abs(c.slip)>.135&&c.hit===0){
        const gain=min(1,abs(c.slip)/.4);
        c.goodSlide+=gain*dt;
        if(c.fuel<1){
          c.fuel=min(1,c.fuel+gain*dt*min(.64,v*.0123));
          if(c.fuel>=1)notify('氮气已满 · Ctrl','nitro')
        }
      }
      if(c.returning&&abs(c.slip)<.11)endSlide(c,true);
      else if(i.brake||v<7||(!c.returning&&c.coastSlide>=1.65))endSlide(c,false)
    }else c.slip=damp(c.slip,0,15,dt);
    if(c.tokens&&c.throttleTap>0&&!i.brake){
      c.throttleTap=0;c.tokens--;c.chain++;c.comboTime=1.68;
      c.mini=min(.96,c.mini+.48);
      c.speed=max(c.speed,min(topSpeed+nitroSpeed*(c.nitro>0?1:.43),c.speed+3.2));
      notify(c.chain>1?c.chain+' 连喷！':'小喷','drift');
    }
    c.spin=damp(c.spin,yawCommand,slide?22:!turn?42:30,dt);
    const decay=slide?(c.returning?4.8:1.75+2.9*clip((c.slideTime-.14)/.22,0,1)):
      (turn?[3.36,2.98,2.65][profile]:[5.7,4.9,4.15][profile])+
      (c.catchTime>0?2.4:0);
    // Damp heading error without steering the car back to the centre lane.
    const accel=c.spin-roadYaw;
    c.heading=clip(damp(c.heading,accel/decay,decay,dt),-.78,.78);
    if(!turn&&!slide&&abs(c.heading)<.0007&&abs(c.spin)<.002&&gripRate<.001)c.heading=0;
    const driftLoss=slide?abs(c.slip)*(5.5+v*.165)*(1-.40*clip((c.slideTime-.28)/.28,0,1)):0;
    // Hard cornering scrubs speed. A steady slide keeps the tyres from
    // fighting a tight line, giving the driver a reason to drift at speed.
    const lateralLoad=abs(c.spin)*v;
    const scrub=lateralLoad*.056+max(0,lateralLoad-23)*(slide?.12:.43);
    gas(c,dt,throttle,!!i.brake,topSpeed,tune.launch,Infinity,driftLoss+scrub);
    c.vx=sin(c.heading)*c.speed;
    c.angle=c.heading+c.slip+(slide?0:c.steer*.026*speedScale);
  }
  function plan(c,now) {
    const id=c.id,progress=c.s-player.s;
    const chasing=clip((-progress-6)/115,0,1),leading=clip((progress-22)/135,0,1);
    const pace=1+.068*chasing-.199*leading+.013*sin(now*.64+id*2);
    c.cap=limit(c.s,c.pace*pace,(47+2.7*(id%4))*pace,22);
    // Choose a line with room to pass. The shorter side of the next
    // corner is attractive, unless another driver already occupies it.
    const bend=curve(c.s+c.speed*.38),natural=edge*clip(bend*22,-.47,.47)
      +edge*(.20*sin(c.s*.014+id*1.26)+.11*(id%2?1:-1));
    const span=edge*.77;
    let best=Infinity,goal=0;
    for(let n=-3;n<=3;n++){
      const x=span*n/3;
      let cost=.47*abs(x-natural)+.15*abs(x-c.x)+.21*abs(x-c.goal);
      for(const other of cars) {
        if(other===c||other.finishTime!==null)continue;
        const d=wrap(other.s-c.s),closing=c.speed-other.speed;
        if(d< -9||d>max(19,18+closing*1.14))continue;
        const sep=abs(other.x+other.vx*.2-x);
        if(sep>3.05)continue;
        const threat=clip((24+max(0,closing)-d)/22,.13,1);
        cost+=(3.05-sep)*(d< -2.5?1.8:4.7)*threat;
      }
      if(cost<best){best=cost;goal=x}
    }
    c.goal=goal;
    if(c.fuel>=1&&c.nitro<=0&&abs(bend)<.004&&c.speed>25&&progress<0){
      c.fuel=0;c.nitro=1.25;
    }
  }
  function computer(c,dt,k) {
    c.plan-=dt;
    if(c.plan<=0) {
      plan(c,race.time);
      c.plan=.15+.024*c.id;
    }
    const v=c.speed;
    let cap=c.cap;
    for(const other of cars) {
      if(other===c||other.finishTime!==null)continue;
      const d=wrap(other.s-c.s);
      if(d<=0||d>16||abs(other.x-c.x)>2.08)continue;
      if(d<5.7&&abs(c.goal-other.x)<2.15)cap=min(cap,other.speed*.96);
      else if(d<9.6)cap=min(cap,other.speed+max(0,d-4.8)*2.25);
    }
    c.drift=abs(k)*v*v>37&&v>19&&!c.wall;
    if(c.drift)c.fuel=min(1,c.fuel+dt*.081);
    gas(c,dt,true,false,min(c.pace*1.08,300/3.6),20.4+.26*(c.id%4),cap);
    const lateral=min(c.speed*.37,3+c.speed*.15);
    const target=clip((c.goal-c.x)*1.95,-lateral,lateral);
    c.vx=damp(c.vx,target,6.8,dt);
    c.steer=damp(c.steer,clip(c.vx/max(1,lateral)+k*v*v/34,-1,1),8,dt);
  }
  function collide(a,b) {
    if(a.finishTime!==null||b.finishTime!==null)return;
    const dz=wrap(b.s-a.s),dx=b.x-a.x;
    const len=4.42,w=2.06+.31*(abs(a.angle)+abs(b.angle));
    if(abs(dz)>=len||abs(dx)>=w)return;
    const overlap=len-abs(dz),side=w-abs(dx),dir=sign(dx)||(a.id%2?1:-1);
    const front=dz>=0?b:a,rear=dz>=0?a:b;
    const closing=max(0,rear.speed-front.speed),cross=max(0,(a.vx-b.vx)*dir);
    if(overlap<side*.94&&abs(dz)>2.8){
      rear.s=max(rear.prev,rear.s-overlap*.72);
      front.s+=overlap*.28;
      if(closing>.1){
        rear.speed=max(0,rear.speed-closing*.73);
        front.speed=min(maxSpeed,front.speed+min(8.5,closing*.37));
      }
      const kick=min(2,.22+closing*.17);
      a.vx-=dir*kick;b.vx+=dir*kick;
    } else {
      // If the outside car is pinned against a rail, the other car must
      // absorb the displacement. This keeps both bodies within the course.
      const da=min(edge+dir*a.x,side*.5),db=min(edge-dir*b.x,side-da);
      a.x=clip(a.x-dir*(side-db),-edge,edge);
      b.x=clip(b.x+dir*db,-edge,edge);
      a.vx-=dir*cross*.69;b.vx+=dir*cross*.69;
      if(cross>2.4){a.speed*=.987;b.speed*=.987}
    }
    const force=max(cross,closing);
    contact(a,force);contact(b,force);
  }
  function step(dt,input={}) {
    if(race.finished||!(dt>0))return;
    const now=race.time;
    for(const c of cars) {
      c.prev=c.s;
      if(c.finishTime!==null) {
        c.speed=max(14,c.speed-6*dt);c.s+=c.speed*dt;continue;
      }
      c.hit=max(0,c.hit-dt);c.contact=max(0,c.contact-dt);
      c.nitro=max(0,c.nitro-dt);c.mini=max(0,c.mini-dt);
      const k=curve(c.s);
      if(c===player)human(c,input,dt,k);else computer(c,dt,k);
      c.boost=max(c.nitro,c.mini);
      c.x+=c.vx*dt;wall(c,dt);
      if(c===player){
        c.s+=max(0,c.speed*Math.cos(c.heading)*dt/clip(1-k*c.x,.69,1.34));continue
      }
      const slip=atan2(c.vx,max(c.speed,11));
      const turn=c.drift?(c===player?c.slideDir:sign(k))*.42:.069*c.steer;
      c.angle=damp(c.angle,clip(slip+turn+.049*clip(k*65,-1,1),-.65,.65)
        *min(1,c.speed*.12),c.drift?7:10,dt);
      // Tangential distance and a small inside-line advantage.
      const path=clip(1-k*c.x*.5,.935,1.065);
      c.s+=sqrt(max(0,c.speed*c.speed-c.vx*c.vx*.82))*dt/path;
    }
    for(let a=0;a<cars.length;a++)for(let b=a+1;b<cars.length;b++)collide(cars[a],cars[b]);
    race.peakSpeed=max(race.peakSpeed,player.speed);
    race.time=now+dt;
    for(const c of cars){
      if(c.finishTime!==null)continue;
      const next=(c.lapsDone+1)*L;
      if(c.s<next)continue;
      const split=now+dt*clip((next-c.prev)/max(.000001,c.s-c.prev),0,1);
      c.lapsDone++;c.lap=min(laps,c.lapsDone+1);
      if(c.s>=end) {
        c.finishTime=split;
        c.drift=false;c.mini=c.nitro=c.boost=0;
      }
      if(c===player){
        race.lapTimes.push(split-race.lapStart);
        race.lap=c.lap;
        if(c.finishTime!==null){
          c.s=end;race.finished=true;race.time=split;
        } else {
          race.lapStart=split;
          notify(c.lap===laps?'最后一圈':'第 '+c.lap+' 圈','lap');
        }
      }
    }
    for(const c of cars){
      c.rank=1;
      for(const other of cars) {
        if(other===c)continue;
        const ahead=other.finishTime!==null?
          (c.finishTime===null||other.finishTime<c.finishTime||
            other.finishTime===c.finishTime&&other.id<c.id):
          (c.finishTime===null&&(other.s>c.s||other.s===c.s&&other.id<c.id));
        if(ahead)c.rank++;
      }
    }
    race.rank=player.rank;
  }
  return race;
}
