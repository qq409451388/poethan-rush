// SI units. The BMW rows follow the January 2024 BMW M4 Competition Coupé
// RWD sheet, pp. 3–4, with M Driver's Package. Efficiency, rotating mass,
// tyre radius under load and the shape beyond the torque plateau are estimates.
// https://www.press.bmwgroup.com/united-kingdom/article/attachment/T0439398EN_GB/611178
const mGears=[5,3.2,2.143,1.72,1.313,1,.823,.64];
const carTuning={
  m4:     {kmh:290,launch:7.91,turn:1,   mass:1800,power:375000,torque:650,cdA:.34*2.29,axle:3.154,radius:.335,base:2.857,gears:mGears},
  concept:{kmh:300,launch:9.15,turn:.98, mass:1670,power:465000,torque:732,cdA:.695,axle:3.24,radius:.342,base:2.76,gears:mGears},
  retro:  {kmh:288,launch:7.46,turn:1.05,mass:1310,power:280000,torque:486,cdA:.70,axle:3.46,radius:.315,base:2.52,gears:[3.86,2.32,1.61,1.21,.95,.77,.66]}
};
// Computer drivers share the same rolling resistance, drag, shifting and
// wheel-force model. Give them different cars and starts.
const fieldTunes=[null,carTuning.m4,carTuning.retro,carTuning.concept,carTuning.m4,carTuning.concept];
const setups=[
  {name:'舒适',omega:10.3,damping:.59,roll:.059,pitch:.041,grip:.93,response:7.1},
  {name:'运动',omega:13.8,damping:.70,roll:.041,pitch:.031,grip:1,response:8.8},
  {name:'赛道',omega:18.5,damping:.79,roll:.022,pitch:.019,grip:1.035,response:10.8}
];
const defaultSetup={m4:1,concept:2,retro:0};
const nitroKmh=60, nitroSpeed=nitroKmh/3.6, maxSpeed=(300+nitroKmh)/3.6;
// Fixed-step arcade handling in longitudinal and lateral road coordinates.
function makeRace(track,spec='m4',laps=5){
  const L=track.length,edge=track.half-1.18,end=L*laps;
  const {abs,min,max,sign,sin,cos,sqrt,exp,atan2}=Math;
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
      rank:id||6,lap:1,finishTime:null,gear:0,rpm:900,shiftTime:0,gearSet:false,
      prev:start[id],wall:0,contact:0,goodSlide:0,slideDir:0,
      plan:0,goal:x,pace:speeds[id],cap:speeds[id],lapsDone:0});
  }
  const player=cars[0],events=[];
  const race={cars,player,laps,events,step,time:0,lap:1,rank:6,lapStart:0,sensitivity:0,peakSpeed:0,suspension:defaultSetup[spec]??1,
    lapTimes:[],finished:false};
  if(track.runway)race.test={targets:[100,200,tune.kmh],times:[],assisted:false,started:false};
  // Four damped springs support the body. Unsprung wheel hubs follow
  // each patch of road separately, while weight transfers across both axles.
  for(const c of cars){
    c.springs=Array.from({length:4},()=>({height:0,vel:0,road:0}));
    c.body={pitch:0,roll:0,y:0,accel:0,lat:0};
    c.odo=0;
  }
  function ride(c,dt,oldV,k){
    const conf=setups[c===player?race.suspension:c.id%3],b=c.body;
    const a=clip((c.speed-oldV)/dt,-42,29),lat=(c===player?c.spin:k*c.speed)*c.speed;
    b.accel=damp(b.accel,a,14,dt);b.lat=damp(b.lat,lat,15,dt);
    const lean=Math.tanh(b.lat/33)*conf.roll, squat=Math.tanh(b.accel/18)*conf.pitch;
    const q=c.springs, load=clip(c.speed/77,0,1.2);
    for(let j=0;j<4;j++){
      const side=j%2?1:-1,front=j<2?1:-1;
      const pos=c.s+1.37*front*cos(c.angle)-side*.82*sin(c.angle);
      const lateral=c.x+side*.82*cos(c.angle)+front*1.37*sin(c.angle);
      const joint=sin(pos*.23+.06*lateral)*sin(pos*.091);
      const kerb=clip((abs(lateral)-edge+.04)*1.4,0,1);
      const road=load*(.008*joint+.003*sin(pos*.871+.24*lateral)+kerb*.022*sin(pos*1.4));
      const w=q[j],target=road+side*.83*lean+front*1.36*squat-.006*load;
      const omega=conf.omega;
      w.vel+=(omega*omega*(target-w.height)-2*omega*conf.damping*w.vel)*dt;
      w.height=clip(w.height+w.vel*dt,-.09,.091);w.road=road;
    }
    const [fl,fr,rl,rr]=q.map(w=>w.height);
    b.y=.25*(fl+fr+rl+rr);
    b.roll=(fr+rr-fl-rl)/3.32;b.pitch=(fl+fr-rl-rr)/5.44;
    c.odo+=c.speed*dt;
  }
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
      c.heading=-side*(.014+min(.074,force*.0035));c.spin*=.22;
      c.angle=c.heading;c.slip*=.12;c.tyreAngle=0;
      if(c.drift)endSlide(c,false)
    }
    c.wall=side;
    // A glancing hit only costs speed once. Sustained guardrail contact
    // gradually scrubs speed while letting the driver steer free immediately.
    if(c.speed>15)c.speed=max(15,c.speed-(10+min(10,force))*dt);
    c.vx=0;
  }
  function gas(c,dt,throttle,brake,top,cap,drag=0) {
    const spec=c.id?fieldTunes[c.id]:tune;
    const {mass,gears,axle,radius,cdA,power,torque}=spec;
    const v=c.speed,boost=c.nitro>0?1:c.mini>0?.43:0;
    top+=boost*nitroSpeed;
    const revs=v*axle*30/(Math.PI*radius),before=c.gear;
    c.shiftTime=max(0,c.shiftTime-dt);
    if(c.shiftTime===0){
      while(c.gear<gears.length-1&&revs*gears[c.gear]>7070)c.gear++;
      while(c.gear>0&&revs*gears[c.gear-1]<6080)c.gear--;
      if(c.gearSet&&before!==c.gear)c.shiftTime=c.gear>before?.097:.064;
      c.gearSet=true;
    }
    const ratio=gears[c.gear],rpm=clip(revs*ratio,throttle?2720:890,7250);
    c.rpm=damp(c.rpm,rpm,22,dt);
    const torqueNm=min(torque,power*30/(Math.PI*rpm))*(1-.048*clip((rpm-6250)/820,0,1));
    const thrust=torqueNm*ratio*axle*.895/radius;
    const shift=c.shiftTime>0?.23:1,launch=spec.launch*(c.id?.91+.015*c.id:1);
    const drive=min(launch,thrust/(mass*1.028))*shift;
    const aero=.5*1.225*cdA*v*v/mass,rolling=.013*9.81;
    const slope=track.index===2?9.81*sin(track.at(c.s).pitch):0;
    const resist=aero+rolling+slope;
    let a=(brake?-16.5:throttle?drive+boost*10.6:-1.1-.016*v)-resist;
    const target=min(top,cap+boost*4.5);
    if(v>target)a=min(a,-min(17,(v-target)*1.28+1.45));
    c.speed=clip(v+(a-drag)*dt,0,min(maxSpeed,max(top,v)));
    c.braking=brake||a<-8.5;
  }
  Object.assign(player,{heading:0,spin:0,slip:0,slideTime:0,returning:false,driftDown:false,gasDown:false,
    tap:0,throttleTap:0,tokens:0,window:0,chain:0,comboTime:0,entry:0,held:0,lastDir:0,catchTime:0,coastSlide:0,
    tyreAngle:0,rack:0});
  function endSlide(c,ok){
    if(ok&&c.goodSlide>.052&&c.slideTime>.093){
      c.tokens=min(c.tokens+1,2);c.window=.86;
      notify('收车成功 · 松开再按 ↑','ready')
    }
    c.drift=false;c.returning=false;c.goodSlide=0;c.slideDir=0;c.slideTime=0;c.coastSlide=0;
    c.catchTime=.22;c.held=0;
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
      c.returning=false;c.entry=c.heading;c.coastSlide=0;
      c.speed*=.989
    }
    const slide=c.drift,dir=c.slideDir,profile=race.sensitivity;
    c.catchTime=max(0,c.catchTime-dt);
    c.held=turn&&turn===c.lastDir?c.held+dt:0;c.lastDir=turn;
    // On grip a short key press requests a small lateral acceleration.
    // Sustained lock feeds in progressively. Only Shift uses the drift rack.
    const suspension=setups[race.suspension];
    const pace=clip((v-23)/60,0,1);
    const ease=clip((c.held-.105)/(.38+.105*pace),0,1),ramp=ease*ease*(3-2*ease);
    const rate=min(1,v/8)*tune.turn*suspension.grip;
    const light=[11.8,15.6,20][profile]*rate/max(32,v);
    const full=rate*[1,1.095,1.175][profile]*min(1.09,66/max(1,v));
    const command=turn*(light+(full-light)*ramp);
    const reversing=turn*c.rack<0;
    c.rack=damp(c.rack,command,!turn?26:reversing?18:14-.9*pace,dt);
    // Keep actual front-wheel lock consistent with the turning radius. At
    // 80 m/s only a fraction of a degree is needed for a small correction.
    const lockAngle=Math.atan(tune.base*c.rack/max(7,v));
    c.steer=damp(c.steer,slide?turn:clip(lockAngle/.297,-1,1),slide?9:26,dt);
    const radius=clip(1-k*c.x,.69,1.34);
    const roadYaw=k*v*cos(c.heading)/radius;
    let yawCommand=c.rack;
    if(slide){
      c.slideTime+=dt;
      const opposite=turn*dir<-.1,inside=turn*dir>.1;
      if(opposite&&c.slideTime>.06)c.returning=true;
      const sustaining=throttle&&(i.drift||inside);
      c.coastSlide=sustaining?0:c.coastSlide+dt;
      if(c.returning){
        c.slip=damp(c.slip,0,opposite?10.5:7.9,dt);
        yawCommand=rate*(.26*c.steer-dir*.09);
      }else{
        const relax=clip((c.coastSlide-.98)/.68,0,1);
        const lock=clip(dir*c.steer,0,1);
        const hold=(i.drift?.41:.31)+lock*.22;
        c.slip=damp(c.slip,dir*hold*(1-.92*relax),inside?6.3:4.5,dt);
        // Neutral throttle drift holds a shallow arc. Its radius depends on
        // speed, grip, and the driver's lock, never on the road's curvature.
        const free=i.drift?.207:.137;
        const tight=.70+.29*clip(c.slideTime/.6,0,1);
        yawCommand=dir*rate*(free+lock*tight)*(1-.78*relax);
      }
      if(!c.wall&&abs(c.slip)>.135&&c.hit===0){
        const gain=min(1,abs(c.slip)/.4);
        c.goodSlide+=gain*dt;
        if(c.fuel<1){
          c.fuel=min(1,c.fuel+gain*dt*min(.64,v*.0123));
          if(c.fuel>=1)notify('氮气已满 · Ctrl','nitro')
        }
      }
      if(c.returning&&abs(c.slip)<.122)endSlide(c,true);
      else if(i.brake||v<7||(!c.returning&&c.coastSlide>=1.65))endSlide(c,false)
    }else c.slip=damp(c.slip,0,15,dt);
    if(c.tokens&&c.throttleTap>0&&!i.brake){
      c.throttleTap=0;c.tokens--;c.chain++;c.comboTime=1.68;
      c.mini=min(.96,c.mini+.48);
      c.speed=max(c.speed,min(topSpeed+nitroSpeed*(c.nitro>0?1:.43),c.speed+3.2));
      notify(c.chain>1?c.chain+' 连喷！':'小喷','drift');
    }
    const response=suspension.response*(slide?.79:!turn?2.17:1.26);
    const yawStep=damp(c.spin,yawCommand,response,dt)-c.spin;
    const limitRate=(slide?4.4:!turn?7.4:4.9)*suspension.grip*dt;
    c.spin+=clip(yawStep,-limitRate,limitRate);
    // Unwind lateral motion swiftly on release without centring the player's
    // lane. Road yaw is solely the coordinate transform for route progress.
    const straight=1-clip(abs(k)*920,0,1);
    const settling=turn===0||turn*c.heading<0;
    const decay=(slide?(c.returning?3.85:1.62):
      2.75+straight*(settling?4.65+pace*1.3:1.22+pace*.67))+(c.catchTime>0?1.48:0);
    c.heading=clip(damp(c.heading,(c.spin-roadYaw)/decay,decay,dt),-.89,.89);
    if(!turn&&!slide&&abs(c.heading)<.00038&&abs(c.spin)<.001&&abs(k)<.00002)c.heading=0;
    const driftLoss=slide?abs(c.slip)*(5.5+v*.165)*(1-.40*clip((c.slideTime-.28)/.28,0,1)):0;
    // Hard cornering scrubs speed. A steady slide keeps the tyres from
    // fighting a tight line, giving the driver a reason to drift at speed.
    const lateralLoad=abs(c.spin)*v;
    const scrub=lateralLoad*.045+max(0,lateralLoad-24)*(slide?.097:.30);
    gas(c,dt,throttle,!!i.brake,topSpeed,Infinity,driftLoss+scrub);
    c.vx=sin(c.heading)*c.speed;
    // Tyre deformation builds under sustained side force. No artificial
    // nose kick from steering on a gripped straight.
    const tyreLoad=Math.tanh(c.spin*v/43);
    c.tyreAngle=damp(c.tyreAngle,slide?0:tyreLoad*.0105,turn?12:20,dt);
    c.angle=c.heading+c.slip+c.tyreAngle;
  }
  function plan(c,now) {
    const id=c.id,progress=c.s-player.s;
    const chasing=clip((-progress-6)/115,0,1),leading=clip((progress-22)/135,0,1);
    const pace=1+.05*chasing-.284*leading+.017*sin(now*.64+id*2);
    const skill=[0,.94,.89,1,.865,.97][id];
    c.cap=limit(c.s,c.pace*skill*pace,(21+2.5*(id%4))*pace*skill,13.8);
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
    gas(c,dt,true,false,min(c.pace*1.08,fieldTunes[c.id].kmh/3.6),cap);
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
    if(race.test&&!race.test.started){
      if(!input.gas)return;
      race.test.started=true;
    }
    const now=race.time;
    for(const c of cars) {
      c.prev=c.s;
      if(c.finishTime!==null) {
        c.speed=max(14,c.speed-6*dt);c.s+=c.speed*dt;continue;
      }
      c.hit=max(0,c.hit-dt);c.contact=max(0,c.contact-dt);
      c.nitro=max(0,c.nitro-dt);c.mini=max(0,c.mini-dt);
      const k=curve(c.s),oldV=c.speed;
      if(c===player)human(c,input,dt,k);else computer(c,dt,k);
      c.boost=max(c.nitro,c.mini);
      c.x+=c.vx*dt;wall(c,dt);ride(c,dt,oldV,k);
      if(c===player){
        if(race.test){
          const log=race.test;
          if(c.boost>0)log.assisted=true;
          const target=log.targets[log.times.length]/3.6;
          if(c.speed>=target-1e-6&&c.speed>oldV){
            log.times.push({time:now+dt*clip((target-oldV)/(c.speed-oldV),0,1),assisted:log.assisted});
          }
        }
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
