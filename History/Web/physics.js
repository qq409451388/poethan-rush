// Fixed-step arcade handling in distance / lateral coordinates on a closed road.
function makeRace(track,spec='m4',laps=5){
  const L=track.length,edge=track.half-1.18,end=L*laps;
  const {abs,min,max,sign,sin,sqrt,exp,atan2}=Math;
  const clip=(x,a,b)=>x<a?a:x>b?b:x;
  const damp=(a,b,k,dt)=>a+(b-a)*(1-exp(-k*dt));
  const wrap=d=>d-L*Math.round(d/L);
  const tune=({
    m4:     {top:54.0,launch:11.2,grip:1.01,turn:1.00},
    concept:{top:56.1,launch:10.5,grip: .98,turn: .98},
    retro:  {top:52.8,launch:11.9,grip:1.05,turn:1.05}
  })[spec]||{top:54,launch:11.2,grip:1,turn:1};
  // Interpolate the road profile instead of recalculating a spline for every
  // AI look-ahead sample. The slight smoothing avoids jolts at segment joins.
  const N=Math.ceil(L/2.5),ds=L/N,K=new Float32Array(N),raw=new Float32Array(N);
  for(let j=0;j<N;j++)raw[j]=clip(+track.at(j*ds).curve||0,-.12,.12);
  for(let j=0;j<N;j++)
    K[j]=(raw[(j+N-2)%N]+raw[(j+N-1)%N]*2+raw[j]*3+raw[(j+1)%N]*2+raw[(j+2)%N])/9;
  function curve(s) {
    const t=((s%L+L)%L)/ds,j=Math.min(N-1,Math.floor(t));
    return K[j]+(K[(j+1)%N]-K[j])*(t-j);
  }
  // The approach speed includes the braking distance to arcs up ahead.
  // k is signed radians per metre; comfortable lateral acceleration is in m/s².
  function limit(s,top,lat,brakes){
    let cap=top*top;
    for(let d=0;d<108;d+=9) {
      const bend=abs(curve(s+d));
      if(bend>.001)cap=min(cap,lat/bend+2*brakes*d);
      if(d*2*brakes>=cap)break;
    }
    return max(19,sqrt(cap));
  }
  const cars=[],lane=min(2.42,edge*.46);
  const start=[-34,-6,-6.65,-19,-19.65,-32.85];
  const speeds=[0,49.7,48.8,53.5,49.0,51.7];
  for(let id=0;id<6;id++){
    const x=(id%2?1:-1)*lane;
    cars.push({id,s:start[id],x,vx:0,speed:0,steer:0,angle:0,
      braking:false,drift:false,boost:0,nitro:0,mini:0,fuel:id?.05:.32,hit:0,
      rank:id||6,lap:1,finishTime:null,
      prev:start[id],wall:0,contact:0,goodSlide:0,slideDir:0,
      plan:0,goal:x,pace:speeds[id],cap:speeds[id],lapsDone:0});
  }
  const player=cars[0],events=[];
  const race={cars,player,laps,events,step,time:0,lap:1,rank:6,lapStart:0,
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
    if(d>0)return;
    c.x=side*edge;
    const force=c.vx*side;
    if(force<=0)return;
    if(!c.wall) {
      const loss=clip(.04+force*.009,.04,.17);
      if(c.speed>5){
        c.speed*=1-loss;
        c.goodSlide=0;
        contact(c,force+1);
      }
    }
    c.wall=side;
    // A glancing hit only costs speed once. Sustained guardrail contact
    // gradually scrubs speed while letting the driver steer free immediately.
    if(c.speed>15)c.speed=max(15,c.speed-(10+min(10,force))*dt);
    c.vx=0;
  }
  function gas(c,dt,throttle,brake,top,accel,cap,drag=0) {
    const v=c.speed,boost=c.nitro>0?1:c.mini>0?.43:0;
    top+=boost*14.1;
    const drive=accel*(1-.74*(v/top)**2)+boost*18;
    let a=brake?-24.5:throttle?max(1,drive):-2.2-v*.057;
    if(v>top)a=min(a,-min(14,3+(v-top)*1.6));
    const target=min(top,cap+boost*4.5);
    if(v>target)a=min(a,-min(19,(v-target)*2.5));
    else if(v>target-1&&a>0)a=min(a,(target-v)*8);
    c.speed=clip(v+(a-drag)*dt,0,86);
    c.braking=brake||a<-8.5;
  }
  function human(c,i,dt,k) {
    const turn=clip(+i.steer||0,-1,1),v=c.speed;
    const sliding=!!i.drift&&abs(turn)>.12&&v>13&&!i.brake;
    const dir=sign(turn),lat=k*v*v;
    const clean=sliding&&turn*k>0&&abs(k)>.00135&&c.hit<=0&&!c.wall;
    const quality=clean?clip((abs(lat)-2)/16,0,1):0;
    if(!i.nitro)nitroHeld=false;
    if(i.nitro&&!nitroHeld&&c.fuel>=1&&c.nitro<=0&&!i.brake) {
      nitroHeld=true;c.nitro=2.5;c.mini=0;c.fuel=0;
      notify('氮气加速','nitro');
    }
    if(c.drift&&(!sliding||dir!==c.slideDir)){
      if(c.goodSlide>.6&&!i.brake&&!c.wall&&!c.hit&&c.nitro<=0){
        c.mini=.37+min(c.goodSlide*.14,.37);
        notify('漂移小喷','drift');
      }
      c.goodSlide=0;
    }
    c.drift=sliding;c.slideDir=sliding?dir:0;
    if(quality>0) {
      c.goodSlide+=dt*(.35+.65*quality);
      if(c.fuel<1) {
        c.fuel=min(1,c.fuel+(.032+.101*quality)*dt);
        if(c.fuel===1)notify('氮气已满 · Ctrl','nitro');
      }
    } else c.goodSlide=max(0,c.goodSlide-dt*1.65);
    // Braking into very tight curves is assisted. An inward drift permits
    // a higher sustained speed. A slide across a straight only adds drag.
    const grip=tune.grip*(1+.19*quality);
    const cap=limit(c.s,tune.top+18,33*grip,20);
    gas(c,dt,!!i.gas,!!i.brake,tune.top,tune.launch,cap,sliding?(quality?.73:4.8):0);
    c.steer=damp(c.steer,turn,turn===0?15:sliding?9:11.5,dt);
    const maximum=min(c.speed*.36,3.2+c.speed*.167)*tune.turn;
    const push=clip(lat/(34*grip),-1.24,1.24);
    let drive=c.steer*(1+quality*.17)-push;
    // Ease into the inside of a bend when the key is held. Quick lane
    // changes on straights still use the full available steering range.
    if(c.steer*k>0&&drive*k>0){
      const inside=sign(k)*c.x/edge;
      const match=clip((abs(k)-.0013)/.004,0,1);
      const keep=clip(.57-.47*inside,.13,.98);
      drive*=1-match*(1-keep);
    }
    let target=clip(drive,-1.25,1.25)*maximum;
    if(abs(k)>.0034&&turn*k>0&&target*k>0)
      target=dir*min(abs(target),max(0,edge-.32-dir*c.x)*1.7);
    if(!turn&&abs(k)<.002&&v>6)target-=c.x*.14;
    c.vx=damp(c.vx,target,sliding?6.6:10.5,dt);
  }
  function plan(c,now) {
    const id=c.id,progress=c.s-player.s;
    const chasing=clip((-progress-6)/115,0,1),leading=clip((progress-22)/135,0,1);
    const pace=1+.086*chasing-.164*leading+.013*sin(now*.64+id*2);
    c.cap=limit(c.s,c.pace*pace,(25+1.93*(id%4))*pace,17);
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
    c.drift=abs(k)*v*v>18&&v>19&&!c.wall;
    if(c.drift)c.fuel=min(1,c.fuel+dt*.081);
    gas(c,dt,true,false,c.pace*1.16,9.3+.18*(c.id%4),cap);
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
        front.speed=min(83,front.speed+min(8.5,closing*.37));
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
      const slip=atan2(c.vx,max(c.speed,11));
      const turn=c.drift?(c===player?c.slideDir:sign(k))*.42:.069*c.steer;
      c.angle=damp(c.angle,clip(slip+turn+.049*clip(k*65,-1,1),-.65,.65)
        *min(1,c.speed*.12),c.drift?7:10,dt);
      // Tangential distance and a small inside-line advantage.
      const path=clip(1-k*c.x*.5,.935,1.065);
      c.s+=sqrt(max(0,c.speed*c.speed-c.vx*c.vx*.82))*dt/path;
    }
    for(let a=0;a<cars.length;a++)for(let b=a+1;b<cars.length;b++)collide(cars[a],cars[b]);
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
