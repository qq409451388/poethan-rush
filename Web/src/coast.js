// Beachfront scenery. Local coordinates use +X inland and -Z along the course.
function buildCoast(api) {
  const T=THREE, {sin,cos,PI,max,min,sqrt,floor}=Math, tau=2*PI, L=api.length, h=api.half;
  let seed=409819;
  function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0; return seed/4294967296}
  const pick=a=>a[floor(rand()*a.length)], range=(a,b)=>a+rand()*(b-a);
  const group=()=>new T.Group(), mats=new Map(), unit=new T.BoxGeometry(1,1,1);
  function mat(color){
    if(color.isMaterial)return color;
    if(!mats.has(color))mats.set(color,new T.MeshLambertMaterial({color}));
    return mats.get(color);
  }
  function paint(w,h,draw,alpha=false){
    const cv=document.createElement('canvas'); cv.width=w;cv.height=h;
    draw(cv.getContext('2d'),w,h);
    const map=new T.CanvasTexture(cv);map.colorSpace=T.SRGBColorSpace;
    map.wrapS=map.wrapT=T.RepeatWrapping;map.anisotropy=4;
    return new T.MeshLambertMaterial({map,alphaTest:alpha?.45:0,side:alpha?T.DoubleSide:T.FrontSide});
  }
  function mesh(g,geo,color,x=0,y=0,z=0) {
    const o=new T.Mesh(geo,mat(color));o.position.set(x,y,z);g.add(o);return o
  }
  function block(g,c,x,y,z,w,a,d){
    const o=mesh(g,unit,c,x,y,z);o.scale.set(w,a,d);return o;
  }
  function beam(g,c,p,q,w,d=w){
    const v=new T.Vector3(q[0]-p[0],q[1]-p[1],q[2]-p[2]);
    const o=block(g,c,(p[0]+q[0])*.5,(p[1]+q[1])*.5,(p[2]+q[2])*.5,w,v.length(),d);
    o.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),v.normalize());return o
  }
  function surface(g,c,p,uv,id,smooth=true){
    const geo=new T.BufferGeometry();
    geo.setAttribute('position',new T.Float32BufferAttribute(p,3));
    geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
    geo.setIndex(id);geo.computeVertexNormals();
    if(!smooth){const flat=geo.toNonIndexed();flat.computeVertexNormals();return mesh(g,flat,c)}
    return mesh(g,geo,c);
  }
  function triangle(g,c,a,b,d){
    surface(g,c,[...a,...b,...d],[0,0,1,0,1,1],[0,1,2,0,2,1],false);
  }
  const put=(m,s,x,yaw=0,y=0)=>api.place(m,s,x,yaw,y);
  const chalk=0xf7f3e6, sand=0xe6d7bc, ivory=0xfff9df, metal=0x67838a, teak=0x92613c, pale=0xcbdde0;
  // Distances follow the surveyed straights of the single 22.5 km Sanya stage.
  const spans=[[3346,4192],[10038,11318],[19438,20502]];
  const headlands=[[1012,1794],[5148,6638],[8980,9920],[12512,14480],[16420,17956],[20564,21280]];
  const wharves=[[317,954],[4252,5078],[7890,8880],[11367,12414],[17998,19314]];
  const contains=(areas,s,pad=0)=>areas.some(([a,b])=>s>a-pad&&s<b+pad);
  const bridge=s=>contains(spans,s,14),rocky=s=>contains(headlands,s),port=s=>contains(wharves,s);
  const gallery=[[1287,1476],[5782,6080],[9233,9395],[12842,13110],[13935,14087],[17089,17342],[20801,21010]];
  const sheltered=s=>contains(gallery,s,13);
  // Eight storeys per tile with a different arrangement of drapes in each bay.
  const windows=paint(1024,1024,c=>{
    for(let j=0;j<8;j++)for(let i=0;i<8;i++){
      c.save();c.translate(i*128,j*128);
      c.fillStyle='#ece7d5';c.fillRect(0,0,128,128);
      c.fillStyle='#776d5f';c.fillRect(2,6,124,113);
      const dark=c.createLinearGradient(0,8,0,111);
      dark.addColorStop(0,'#152432');dark.addColorStop(.51,pick(['#294957','#234752','#35545a','#2f535d']));dark.addColorStop(1,'#81b3b8');
      c.fillStyle=dark;c.fillRect(8,10,112,100);
      for(let k=0;k<2;k++){
        const span=pick([8,12,15,44,58]),x=k?120-span:8;
        c.fillStyle=pick(['#a6b4ae','#939d99','#849694','#d0cbb7']);c.fillRect(x,10,span,92);
        c.fillStyle='rgba(38,51,58,.22)';for(let z=0;z<span;z+=6)c.fillRect(x+z,10,2,92);
      }
      c.fillStyle='#43575d';c.fillRect(62,8,4,103);
      const shade=c.createLinearGradient(0,6,0,71);
      shade.addColorStop(0,'rgba(6,28,39,.85)');shade.addColorStop(1,'rgba(15,26,29,0)');
      c.fillStyle=shade;c.fillRect(0,6,128,65);
      c.fillStyle='rgba(68,139,153,.64)';c.fillRect(0,77,128,36);
      c.fillStyle='#c2dcd7';c.fillRect(0,74,128,3);c.fillRect(0,77,3,35);c.fillRect(64,77,2,35);
      c.fillStyle='#f1eedf';c.fillRect(0,111,128,17);
      c.fillStyle='#bec1b9';c.fillRect(0,124,128,4);c.restore();
    }
  });
  // Continuous blue curtain wall wrapped around the curved hotel towers.
  const glass=paint(1024,1024,c=>{
    const sheen=c.createLinearGradient(0,0,1024,0);
    for(const [stop,col] of [[0,'#246689'],[.1,'#5395b2'],[.23,'#a4d5e0'],[.3,'#88bcd0'],[.48,'#327a9e'],[.72,'#195976'],[.87,'#357d98'],[1,'#246689']])sheen.addColorStop(stop,col);
    c.fillStyle=sheen;c.fillRect(0,0,1024,1024);
    for(let j=0;j<8;j++){
      const y=j*128;
      for(let i=0;i<16;i++){
        c.fillStyle=rand()<.4?'rgba(21,53,69,.12)':'rgba(248,244,236,.07)';
        c.fillRect(i*64,y,64,128);
        c.fillStyle='rgba(11,34,57,.5)';c.fillRect(i*64,y,3,128);
      }
      c.fillStyle='#e5eee9';c.fillRect(0,y,1024,11);
      c.fillStyle='#adc7cc';c.fillRect(0,y+11,1024,4);
      c.fillStyle='rgba(4,27,42,.36)';c.fillRect(0,y+15,1024,12);
      c.fillStyle='rgba(14,56,70,.48)';c.fillRect(0,y+91,1024,32);
      c.fillStyle='rgba(240,248,255,.65)';c.fillRect(0,y+88,1024,3);
    }
  });
  function facade(g,m,w,n,d,x=0,y=0,z=0) {
    const H=3.28*n, box=new T.BoxGeometry(w,H,d),uv=box.attributes.uv;
    for(let i=0;i<uv.count;i++){
      const bays=Math.round((i<8?d:w)/3.6);
      uv.setXY(i,uv.getX(i)*bays/8,uv.getY(i)*n/8);
    }
    mesh(g,box,m,x,y+H*.5,z);
    block(g,chalk,x,y+H+.2,z,w+.65,.55,d+.65);
    return y+H
  }
  function hotel(n,w,balconies){
    const g=group(),d=15;
    const podium=facade(g,windows,w+5,2,d+6);
    const top=facade(g,windows,w,n,d,0,podium);
    // Protruding white sun shades and recessed galleries.
    for(let k=0;k<=n;k+=balconies?1:3)block(g,ivory,0,podium+3.28*k+.08,0,w+1.2,.26,d+2.6);
    for(let x of [-1,1]){
      block(g,sand,x*(w*.5-.95),top*.5,0,1.95,top+.5,d+1.8);
      block(g,teak,x*(w*.5-.95),top*.54,d*.5+.94,.58,top*.92,.12);
    }
    for(let x of [-.32,.32])block(g,chalk,x*w,top*.5,0,.52,top,d+1.75);
    block(g,sand,0,top+1.34,-.48,w*.28,2.58,d*.67);
    block(g,ivory,0,top+2.71,-.48,w*.28+2,.34,d*.67+1.8);
    if(!balconies){
      block(g,teak,0,top+1.01,0,w+2,.4,d+2);
      for(let x=-w*.4;x<=w*.4;x+=3)block(g,teak,x,top+1.5,0,.24,.43,d+3.2);
    }
    for(const x of [-6.5,-2.8,2.8,6.5])block(g,pale,x,2.45,14,.45,4.9,.55);
    block(g,sand,0,4.9,12,15.6,.62,6.9);block(g,chalk,0,5.31,12,16.2,.26,7);
    return g
  }
  function sailTower(H,R,D,lean){
    const g=group(), N=28, M=18, p=[], uv=[], idx=[];
    function ring(t,a,extra=0) {
      const bulge=.79+.25*sin(PI*(t+.11))-.085*t;
      const dx=lean*(t*t-.16);
      return [dx+(R*bulge+extra)*cos(a),6+H*t-4.3*cos(a)*t*t*t,(D*bulge+extra)*sin(a)];
    }
    for(let j=0;j<=M;j++)for(let i=0;i<=N;i++){
      const t=j/M,a=tau*i/N;
      p.push(...ring(t,a));uv.push(i/N*3,t*Math.round(H/3.4)/8);
      if(i&&j){const a=j*(N+1)+i;idx.push(a-N-2,a-1,a,a-N-2,a,a-N-1)}
    }
    surface(g,glass,p,uv,idx);
    const crown=[], cuv=[], ci=[];
    for(let i=0;i<=N;i++){
      const a=tau*i/N,b=ring(1,a,.3);
      crown.push(...b,b[0],b[1]+1.72,b[2],.84*lean,H+7.72,0);
      cuv.push(0,0,0,1,1,1);
      if(i){const k=i*3;ci.push(k-3,k-2,k+1,k-3,k+1,k,k+1,k-2,k+2)}
    }
    surface(g,chalk,crown,cuv,ci,false);
    // White ribs following the sail's vertical profile.
    for(const a of [0,PI,.54*PI,1.46*PI]){
      const r=[],v=[],k=[];
      for(let i=0;i<=M;i++){
        let t=i/M,width=.038+.056*t*t;
        for(let s of [-1,1]){r.push(...ring(t,a+s*width,.23));v.push((s+1)*.5,t)}
        if(i){const x=2*i;k.push(x-2,x,x+1,x-2,x+1,x-1)}
      }
      surface(g,ivory,r,v,k);
    }
    facade(g,windows,R*1.95,2,D*2.45);
    block(g,sand,0,4.4,0,2*R+6,.62,2*D+4);
    return g;
  }
  const hotels=[hotel(5,34,false),hotel(9,39,true),hotel(6,46,true),hotel(11,38,false)];
  const sails=[sailTower(69,17,12,9),sailTower(85,18,13,11),sailTower(54,15,11,7)];
  const occupied=[];
  function resort(m,s,x,yaw,r) {
    const a=api.at(s,x);
    if(!api.clear(s,x,r+14)||occupied.some(b=>(a.x-b.x)**2+(a.z-b.z)**2<(b.r+r+2)**2))return false;
    occupied.push({x:a.x,z:a.z,r});put(m,s,x,yaw);return true;
  }
  // Stagger the skyline so the first straight looks towards the bay.
  resort(sails[1],210,65,-.78,28);
  resort(sails[2],140,80,-.95,25);
  resort(sails[0],276,45,-.77,24);
  resort(hotels[0],52,44,-1.23,25);
  for(let s=334;s<L-46;s+=range(65,104)){
    if(contains(headlands,s,36)||contains(spans,s,56)||port(s))continue;
    if(rand()<.62)resort(pick(hotels),s,range(48,67),-1.34+range(-.38,.38),29);
    else resort(pick(sails),s,range(55,89),range(-1.15,-.42),29);
  }
  // The canopy planes intersect at the trunk. Keep their shadows on the road.
  function plant(species,w,H){
    const g=group();
    for(const a of [0,PI/2]){
      const m=treePlane(species,w,H);m.rotation.y=a;g.add(m);
    }
    return g;
  }
  const palms=[[8.6,11.7],[9.7,13.6],[8.4,10.4],[9.3,12.5],[7.3,9.3]].map(a=>plant('palm',...a));
  const trees=[[8,7],[12,10.3],[9.5,8.8],[14,11.5],[6.5,5]].map(a=>plant('tree',...a));
  const grove=(m,s,x,dy=0)=>put(m,s,x,range(-.68,.68),dy);
  for(let s=7;s<L;s+=range(11.3,16.5)){
    if(bridge(s)||sheltered(s))continue;
    if(!rocky(s)&&(!port(s)||rand()<.4))grove(pick(palms),s,h+range(3.9,6.2));
    if(!rocky(s)&&!port(s)&&(s<230||sin(s*.019)>.14||rand()<.25)){
      grove(pick(palms),s+range(-3,3),-h-range(4.6,6.8),-.04);
    }
    if(s>75&&!rocky(s)&&!port(s)&&sin(s*.025)>.54&&rand()<.68)grove(pick(palms),s+3,-h-range(7.7,9),-.04);
  }
  for(let s=0;s<L;s+=range(5.8,8.1)){
    if(bridge(s)||rocky(s)||port(s))continue;
    const near=range(19.8,25);
    if((s>226||rand()<.52)&&api.clear(s,near,15))grove(pick(trees),s,near);
    if(s>236&&rand()<.7){
      const x=range(27,37);
      if(api.clear(s,x,18))grove(pick(trees),s,x);
    }
  }
  // Bougainvillea planted in long beds between the hotel lawns and the road.
  const shrubbery=paint(1024,256,(c,w,h)=>{
    c.fillStyle='#154b2c';c.fillRect(0,76,w,h);
    for(let i=0;i<3900;i++){
      const x=rand()*w,y=range(30,260)+12*sin(x*.036);
      c.fillStyle=pick(y<81?['#6b9f32','#387a2f','#89ab42','#639727']:['#407c2e','#4b8f23','#255d20','#588620','#296b30','#164b2b']);
      c.beginPath();c.ellipse(x,y,range(5,14),range(3,8),rand()*PI,0,tau);c.fill();
    }
    for(let i=0;i<26;i++){
      const x=rand()*w,y=range(48,145);
      for(let j=0;j<15;j++){
        c.fillStyle=pick(['#e54472','#fd5c80','#c6295d','#b92a49','#ec5275']);
        c.beginPath();c.ellipse(x+range(-25,25),y+range(-16,16),range(4,9),range(3,7),rand()*PI,0,tau);c.fill();
      }
    }
  },true);
  shrubbery.map.wrapT=T.ClampToEdgeWrapping;
  const bed=group();
  block(bed,sand,0,.18,0,1.22,.36,8.2);
  for(const x of [-.48,0,.47]){
    const b=mesh(bed,new T.PlaneGeometry(8.3,1.64),shrubbery,x,1.03-Math.abs(x)*.5,0);
    b.rotation.order='YXZ';b.rotation.y=-PI/2;b.rotation.x=-x*.22;
  }
  for(let j of [-1,1])mesh(bed,new T.PlaneGeometry(1.12,1.37),shrubbery,0,.89,j*4.08);
  for(let s=3;s<L-4;s+=8.16)if(!rocky(s)&&!bridge(s)&&!port(s)&&sin(s*.037)>-.25)put(bed,s,h+2.85);
  // Low-profile street lamps on the inland side leave the beach skyline open.
  const lamp=group();
  mesh(lamp,new T.CylinderGeometry(.15,.24,.86,7),metal,0,.43,0);
  mesh(lamp,new T.CylinderGeometry(.07,.13,7.45,7,1,true),pale,0,4.36,0);
  beam(lamp,pale,[0,7.92,0],[-1.1,8.68,0],.135,.15);
  beam(lamp,pale,[-1.1,8.68,0],[-2.94,9.08,0],.135,.16);
  block(lamp,metal,-3.25,9.09,0,1.32,.15,.48).rotation.z=-.085;
  block(lamp,chalk,-3.29,8.995,0,1.04,.09,.42).rotation.z=-.085;
  for(let s=22;s<L-10;s+=41)if(!bridge(s)&&!sheltered(s))put(lamp,s,h+1.72);
  function beachSet(col){
    const g=group(),H=3.38,r=1.99;
    mesh(g,new T.CylinderGeometry(.04,.05,H,6,1,true),teak,0,H/2,0);
    for(let i=0;i<10;i++){
      const a=tau*i/10,b=tau*(i+1)/10,clr=i%2?ivory:col;
      const A=[r*cos(a),H-.91,r*sin(a)],B=[r*cos(b),H-.91,r*sin(b)];
      triangle(g,clr,[0,H,0],A,B);
      triangle(g,clr,A,B,[(A[0]+B[0])/2,H-1.18,(A[2]+B[2])/2]);
    }
    for(const d of [-1,1]){
      block(g,teak,-.72,.33,d*.79,1.82,.09,.74);
      block(g,ivory,-1.02,.438,d*.79,1.23,.12,.69);
      block(g,ivory,-.11,.59,d*.79,.71,.12,.69).rotation.z=.47;
      for(let x of [-1.38,-.12])block(g,teak,x,.17,d*.79,.1,.34,.68);
    }
    return g
  }
  const beach=[0xf86040,0x0ea5b1,0xf5a616,0x1d75b5].map(beachSet);
  for(let s=23;s<L-18;s+=range(75,118)){
    if(contains(headlands,s,29)||contains(spans,s,31)||contains(wharves,s,30))continue;
    const count=floor(range(2,5)),m=pick(beach);
    for(let j=0;j<count;j++)put(m,s+6.3*j,-range(18.7,21),range(-.21,.21),-.04);
  }
  // Sailing dinghies with a double-sided jib and coloured mainsail.
  function yacht(c,k) {
    const g=group(),H=12.5*k,D=9*k;
    const hull=new T.CylinderGeometry(1,.72,.98*k,10);
    mesh(g,hull,ivory,0,.34*k,0).scale.set(D*.58,1,1.55*k);
    mesh(g,new T.CylinderGeometry(1,.96,.18*k,10),c,0,.62*k,0).scale.set(D*.59,1,1.58*k);
    block(g,metal,0,H/2,0,.11*k,H,.11*k);
    block(g,chalk,.21*k,1.1*k,0,D*.37,.63*k,1.96*k);
    block(g,0x2b5b73,.21*k,1.45*k,0,D*.32,.32*k,1.85*k);
    const tip=[-.14*k,H,0],lo=[-.14*k,1.98*k,0],corner=[-D*.46,1.98*k,0];
    triangle(g,ivory,tip,lo,corner);
    triangle(g,c,[.15*k,H*.9,0],[.15*k,1.22*k,0],[D*.5,1.22*k,0]);
    for(const z of [-.036,.036])triangle(g,c,[lo[0],H*.68,z],[lo[0],H*.58,z],[-D*.2,H*.58,z]);
    return g
  }
  const boats=[yacht(0xf04432,1.12),yacht(0xf6b416,1.25),yacht(0x197aa3,.93),yacht(0x3baab7,1.42)];
  put(boats[0],99,-42,-.52,-.8);put(boats[2],169,-71,.51,-.8);
  for(let s=232;s<L-15;s+=range(71,141)){
    const x=-range(44,112);
    if(!port(s)&&api.clear(s,x,37))put(pick(boats),s,x,range(-1.18,.98),-.8);
  }
  const deep=0x164765,aqua=0x0099aa,red=0xdc422c,slate=0x435967,gold=0xfdb03b;
  const both=[-1,1];
  // The sea is continuous under the ground mesh. Sink only sand and grass
  // strips between abutments, retaining the exact road shoulder and guardrail.
  if(typeof ground!=='undefined'&&ground){
    const beachColors=[0xf3d8b0,0x5b803d,0xf8ddaf,0x507c3f];
    for(const o of ground.children){
      if(!beachColors.includes(o.material?.color?.getHex()))continue;
      const {position:p,uv}=o.geometry.attributes;
      let touched=false;
      for(let i=0;i<p.count;i++){
        const s=uv.getY(i)*4;
        if(contains(spans,s)){p.setY(i,-2.35);touched=true}
      }
      if(touched){p.needsUpdate=true;o.geometry.computeVertexNormals();o.geometry.computeBoundingSphere()}
    }
  }
  // The first crossing has paired coral portal towers. At the far bay,
  // a white harp of diagonal stays hangs from a single needle mast.
  function pylon(k){
    const g=group(),C=k===0?red:chalk,H=k===0?37:49;
    for(const t of both){
      const base=t*(h+2.63),top=t*(k===0?9.7:1.36);
      block(g,0xbab6ac,base,.11,0,3.75,4.34,5.5);
      block(g,slate,base,2.3,0,3.37,.38,4.74);
      beam(g,C,[base,1.4,0],[top,H,0],1.85,2.81);
      beam(g,k===0?0xffb99a:0x6a98ab,[base,2.46,1.43],[top,H,1.43],.29,.06);
      for(const sign of both)for(let j=1;j<=12;j++){
        const d=sign*(11.4*j+5),y=H-2-(12-j)*1.48;
        const x=base+(top-base)*(y-1.4)/(H-1.4);
        beam(g,k===0?ivory:0x9ebfca,[x,y,0],[t*(h+1.39),1.26,d],.106);
        block(g,k===0?red:aqua,t*(h+1.39),1.08,d,.5,1.3,.9);
      }
      if(k===0){
        for(let j=0;j<2;j++){
          const y=11.2+j*11.24;
          beam(g,C,[t*9.6,y+10.8,0],[-t*9.6,y,0],.86,.96);
        }
        beam(g,ivory,[base,7.9,0],[t*6.7,11.1,0],.65,.93);
      }
    }
    if(k===0)for(let y of [11,22.3,33.6]){
      block(g,C,0,y,0,20.9,1.42,2.47);
      block(g,0xff8865,0,y+.68,0,21.6,.24,2.66)
    }else{
      block(g,ivory,0,H-.76,0,4.67,1.51,2.84);
      block(g,aqua,0,15,0,16.88,1.28,1.92);
      beam(g,slate,[0,H,0],[0,H+6,0],.18,.18);
      block(g,red,0,H+6.21,0,.45,.55,.45);
    }
    return g;
  }
  function rib(){
    const g=group();
    for(const t of both){
      const p=t*(h+2.47);
      block(g,0xbcbdb2,p,.07,0,3,3.56,4.37);
      beam(g,deep,[p,1.1,0],[p,9.55,0],1.09,1.38);
      beam(g,aqua,[p,9.41,0],[t*5.6,13.84,0],1.16,1.73);
      beam(g,chalk,[p,6.5,0],[t*4.6,13.78,0],.45,.92);
      beam(g,deep,[p,8.96,0],[p,1,-18],.54,.56);
      beam(g,aqua,[p,1,0],[p,8.96,-18],.49,.51);
      for(const y of [1.05,9.18])block(g,deep,p,y,-9,.93,.86,18);
      block(g,ivory,t*5.55,13.81,-9,.47,.61,18);
      beam(g,chalk,[p,.66,.78],[p,9.5,.78],.18,.09);
    }
    block(g,deep,0,13.77,0,11.8,1.12,1.75);
    block(g,ivory,0,13.27,0,12.1,.3,1.87);
    return g;
  }
  for(let i=0;i<spans.length;i++){
    const [a,b]=spans[i],mid=(a+b)/2;
    for(const side of both){
      const g=group();
      block(g,slate,side*(h+1.14),-.55,0,2.84,1,26);
      block(g,i===0?red:i===1?chalk:deep,side*(h+1.32),.61,0,.53,1.3,26);
      block(g,ivory,side*(h+1.32),1.34,0,.67,.17,26);
      for(let j=-10;j<12;j+=6.5)block(g,gold,side*(h+.999),.88,j,.13,.24,.76);
      for(let s=a+12;s<b+12;s+=26)put(g,s,0);
    }
    if(i!==2){
      const g=pylon(i),n=i?4:3;
      for(let j=0;j<n;j++)put(g,mid+(j-(n-1)/2)*(i?307:274),0);
    }else{
      const g=rib();
      for(let j=0;j<4;j++)for(let t=0;t<9;t++)put(g,a+58+j*251+18*t,0);
    }
  }
  // Granite walls are swept along the road normal. Jagged variations on
  // the crest never extend onto the racing surface.
  const stone=paint(512,512,(ctx,w,d)=>{
    ctx.fillStyle='#706554';ctx.fillRect(0,0,w,d);
    for(let i=0;i<4600;i++){
      const x=rand()*w,y=rand()*d;
      ctx.fillStyle=pick(['#c2b09248','#9f958065','#433d3552','#302d2a4f','#2b312848','#eedcb01d']);
      ctx.fillRect(x,y,range(2,60),range(1,13));
    }
    for(let i=0;i<32000;i++){
      ctx.fillStyle=rand()<.5?'#fffaeb22':'#0b0d0b31';
      ctx.fillRect(rand()*w,rand()*d,range(1,6),range(.3,2.4));
    }
  });stone.side=T.DoubleSide;
  const basalt=new T.DodecahedronGeometry(1,0);
  function rocks(k){
    const g=group();
    for(let i=0;i<k;i++){
      const ob=mesh(g,basalt,pick([0x787067,0x675d54,0x807569,0x696862]),
        range(-3,3),range(-.4,1.4),range(-4,4));
      ob.scale.set(range(1.8,4),range(1.2,3.51),range(2,4.7));
      ob.rotation.set(rand(),rand(),rand());
    }
    return g;
  }
  const boulders=[rocks(3),rocks(4),rocks(5)];
  function local(s){
    const o=api.at(s),c=cos(o.yaw),r=sin(o.yaw);
    return (u,x,y)=>{
      const p=api.at(u,x),dx=p.x-o.x,dz=p.z-o.z;
      return [dx*c-dz*r,y,dz*c+dx*r];
    }
  }
  for(const [a,b] of headlands){
    const phase=range(0,30);
    function height(s){
      return (27+11*sin(s*.016+phase)+6*cos(s*.052)+3*cos(s*.107))*min(1,max(.13,(s-a)/98),max(.13,(b-s)/98));
    }
    for(let start=a;start<b;start+=141){
      const end=min(start+141,b),g=group(),xyz=local(start);
      const p=[],uv=[],ix=[],tints=[];
      for(let j=0;j<=24;j++){
        const s=start+(end-start)*j/24, H=height(s),t=sin(s*.101)+cos(.18*s);
        const section=[[h+3.15,-.45,.56],[h+4.4+t*.45,H*.21,.79],[h+5.8+t,H*.5,1.21],[h+8.4+t*.5,H*.7,1.05],[h+10.1+t*1.86,H,1.54],[h+29,H*.874,1.04],[h+57,-1.2,1.1]];
        for(let i=0;i<7;i++){
          const [x,y,m]=section[i],k=j*7+i;
          p.push(...xyz(s,x,y));uv.push(s/13+x*.053,y/19+s*.018);
          if(i>=4)tints.push(.284*m,.631*m,.208*m);else tints.push(m,m*.985,m*.933);
          if(i&&j)ix.push(k-8,k-1,k,k-8,k,k-7);
        }
      }
      const obj=surface(g,stone,p,uv,ix);
      obj.geometry.setAttribute('color',new T.Float32BufferAttribute(tints,3));
      put(g,start,0);
    }
    for(let s=a+2;s<b;s+=range(6,9)){
      const H=height(s);
      grove(pick(trees),s,h+range(12,18),H-1.48);
      if(rand()<.52)grove(pick(trees),s,h+6.46,H*.36);
      if(rand()<.43)grove(pick(trees),s,h+4.44,-.47);
      if(rand()<.55)put(pick(boulders),s,-range(18.6,27),rand(),-.73);
    }
    for(let s=a+26;s<b-75;s+=range(66,103)){
      const peak=group();
      for(let i=0;i<3;i++){
        const ob=mesh(peak,basalt,pick([0x3d672d,0x557338,0x4d7139,0x2d5738]),range(-7,16),-8,range(-21,17));
        ob.scale.set(range(27,45),range(50,106),range(28,51));
      }
      if(api.clear(s,94,86))put(peak,s,94);
    }
  }
  // Alternating open colonnades and solid roofs frame glimpses of the sea.
  for(let n=0;n<gallery.length;n++){
    const [start,end]=gallery[n],light=n%2===1;
    for(let s=start;s<end;s+=9){
      const g=group(),xyz=local(s),width=h+1.98;
      for(const side of both){
        const x=side*width;
        block(g,light?chalk:0xb0aa99,x,3.65,0,.94,7.4,1.12);
        block(g,slate,x,.56,0,1.16,1.17,1.42);
        beam(g,light?chalk:sand,[x,4.61,0],[x*.741,7.46,0],.78,.91);
        beam(g,light?aqua:0x90887a,[x,7.4,0],xyz(s+9,x,7.4),.95,1.16);
      }
      const count=light?3:1;
      for(let j=0;j<count;j++){
        const u=s+9*j/count;
        beam(g,light?chalk:0xbab6aa,xyz(u,-width-.7,7.86),xyz(u,width+2.65,7.86),.79,light?1.4:1.02);
      }
      if(!light){
        const xy=[xyz(s-.23,-width-.9,8.29),xyz(s-.23,width+5.2,8.29),xyz(s+9.26,width+5.2,8.29),xyz(s+9.26,-width-.9,8.29)];
        surface(g,0x898275,xy.flat(),[0,0,1,0,1,1,0,1],[0,1,2,2,3,0,2,1,0,0,3,2]);
        block(g,0xffefd0,0,7.39,0,4,.19,.47);
        if(rand()<.66)grove(pick(trees),s,h+3.3,8.17);
      }
      put(g,s,0);
    }
  }
  // Five harbours: nautical flags, striped awnings, timber finger piers,
  // breakwaters and alternating lantern colours visible on the approach.
  function lighthouse(accent){
    const g=group();
    const cyl=(a,b,y,H,c)=>mesh(g,new T.CylinderGeometry(a,b,H,20),c,0,y,0);
    cyl(8,10,1.08,3.6,0x858074);
    cyl(5.53,6.02,3.86,2.06,slate);
    for(let i=0;i<6;i++){
      cyl(5.3-.47*(i+1),5.3-.47*i,7.62+5.48*i,5.48,i%2?accent:ivory);
      block(g,deep,0,7.6+i*5.48,5.08-.47*i,.92,1.83,.39);
    }
    cyl(3.66,2.52,38.32,1.19,slate);
    cyl(3.77,3.77,39.03,.23,ivory);
    cyl(2.28,2.28,40.96,3.74,0xffdca0);
    cyl(3.08,3.08,42.98,.46,deep);
    cyl(.52,3.25,44.52,2.69,accent);
    cyl(.081,.126,47.26,3.54,slate);
    for(let i=0;i<10;i++){
      const a=i*tau/10;
      block(g,slate,2.25*cos(a),41,2.25*sin(a),.152,3.82,.152);
      beam(g,slate,[3.5*cos(a),40.15,3.5*sin(a)],[3.5*cos(a+tau/10),40.15,3.5*sin(a+tau/10)],.093);
      block(g,slate,3.5*cos(a),39.64,3.5*sin(a),.079,1.1,.079);
    }
    block(g,ivory,9,4.45,0,10.32,5.8,7.56);
    for(let x of [6,9,12])block(g,deep,x,5.19,3.79,1.42,2.02,.08);
    for(const t of both)block(g,accent,9,7.56,t*2.13,11,.45,4.56).rotation.x=t*.27;
    return g;
  }
  const terracotta=lighthouse(red),lagoon=lighthouse(aqua);
  const jetty=group();
  block(jetty,0xae8762,0,.59,0,54,.36,3.73);
  block(jetty,0x6b513f,-23,.61,0,8.2,.38,23.5);
  for(let i=-26;i<=26;i+=6.4)for(const t of both){
    block(jetty,0x715035,i,.1,t*1.65,.35,3.55,.36);
    block(jetty,ivory,i,1.69,t*1.65,.43,.38,.46);
    if(i<22)block(jetty,0xbda58b,i+3.2,1.44,t*1.65,6.42,.109,.119);
  }
  function cutter(){
    const g=group(),C=0x1c4b69;
    const cyl=(len,w,y,d,c)=>{
      const o=mesh(g,new T.CylinderGeometry(1,.906,d,24),c,0,y,0);
      o.scale.set(len,1,w);
    };
    cyl(53,10.5,2,5,C);cyl(52.5,10.6,4.73,.57,red);
    cyl(52.4,10.8,5.76,1.53,chalk);
    for(let j=0;j<6;j++){
      cyl(46-j*2,9.6-j*.42,7.46+j*2.61,1.91,j%2?0x45839b:0x31566b);
      cyl(47-j*2,9.9-j*.42,8.67+j*2.61,.74,ivory);
    }
    for(let i=-30;i<=30;i+=4.2)for(const t of both){
      block(g,ivory,i,13.78,t*8.53,.44,12.4,.39);
      if(i<22)block(g,0xff7f23,i+2,7.82,t*10.3,3.95,1.35,1.46)
    }
    block(g,deep,-9,23.92,0,7.65,6.85,5.35).rotation.z=.26;
    block(g,red,-9,24.39,0,8,3.2,5.62).rotation.z=.26;
    for(let x of [-25,21])mesh(g,new T.SphereGeometry(2.19,10,7),ivory,x,23.9,0);
    beam(g,metal,[11,21,0],[11,31,0],.24);
    return g;
  }
  const liner=cutter();
  const flags=[red,aqua,gold,deep].map(c=>{
    const g=group();
    block(g,metal,0,3.15,0,.098,6.3,.098);
    block(g,c,1.21,5.62,0,2.47,1.29,.058);
    block(g,ivory,.64,5.62,.036,.32,1.29,.019);
    return g;
  });
  function bungalow(color){
    const g=group();
    block(g,chalk,0,2.41,0,12.5,4.86,11.96);
    block(g,0x376079,0,2.18,6,11.1,3.9,.23);
    for(let i=-5;i<=5;i+=2)block(g,teak,i,2.18,6.14,.165,4.24,.158);
    for(let i=0;i<13;i++){
      const c=i%2?color:ivory;
      block(g,c,i-6,4.17,7.59,1,.19,3.22).rotation.x=.271;
      block(g,c,i-6,3.56,9.12,1,.47,.125);
    }
    for(const t of both){
      block(g,teak,t*6,1.8,9,.19,3.64,.19);
      block(g,0xa96849,0,6.13,t*3.34,13.88,.41,7.24).rotation.x=t*.34;
    }
    return g;
  }
  const stalls=[bungalow(red),bungalow(aqua),bungalow(gold)];
  for(let j=0;j<wharves.length;j++){
    const [a,b]=wharves[j],bc=a+169;
    put(j%2?lagoon:terracotta,bc,-43,.55,-.77);
    for(let s=bc-16;s<=bc+18;s+=5.64)put(pick(boulders),s,-43+range(-6,6),rand(),-.49);
    for(let s=a+4;s<b-7;s+=18){
      put(pick(flags),s,-h-2.01,-2.52);put(pick(flags),s+6,h+2.14,-.56);
    }
    for(let s=a+11;s<b-12;s+=range(17.6,24.8)){
      if(rand()<.78)put(pick(stalls),s,23.41,-PI/2+range(-.12,.12));
      else grove(pick(palms),s,22);
      grove(pick(trees),s,33.4);
      if(rand()<.72)grove(pick(palms),s+3.1,39.8);
    }
    for(let s=a+55;s<b-20;s+=range(81,132)){
      if(Math.abs(s-bc)<43)continue;
      put(jetty,s,-48,0,-.2);
      for(const side of both)for(let d=0;d<3;d++)put(pick(boats),s+side*range(15,21),-37-11.6*d,range(-.6,.8),-.81);
    }
    const pos=b-192;
    if(api.clear(pos,-112,78))put(liner,pos,-112,-1.03,-.84);
    for(let s=a+72;s<b-38;s+=range(92,136))resort(pick(hotels),s,range(63,92),-.86,29);
  }
  function wheel(){
    const g=group(),R=34,H=38,N=32;
    const pt=(j,z=0,r=R)=>[r*cos(j*tau/N),H+r*sin(j*tau/N),z];
    for(const t of both){
      for(const i of both)beam(g,chalk,[i*19,.45,t*6],[0,H,t*2.26],1.23,1.31);
      for(let i=0;i<N;i++){
        beam(g,chalk,pt(i,t*1.87),pt(i+1,t*1.87),.53);
        beam(g,aqua,pt(i,t*1.87,R-2.06),pt(i+1,t*1.87,R-2.06),.37);
        beam(g,chalk,pt(i,t*1.87),pt(i+1,t*1.87,R-2.06),.274);
        if(i%2===0)beam(g,0xd0e2e2,pt(i,t*1.87),[0,H,t*1.4],.167);
      }
    }
    for(let i=0;i<N;i++){
      const [x,y]=pt(i),c=[red,aqua,gold,deep][i%4];
      block(g,c,x,y,0,2.97,2.55,4.64);
      block(g,0x23506c,x,y+.18,0,3.03,1.41,4.72);
      block(g,chalk,x,y+1.43,0,3.21,.27,4.88);
    }
    mesh(g,new T.CylinderGeometry(3.82,3.82,7.44,18),red,0,H,0).rotation.x=PI/2;
    block(g,ivory,0,1.3,0,42,2.76,16.63);
    return g;
  }
  const fair=wheel();
  for(let s of [2060,7284,15355,21692]){
    if(api.clear(s,-52,49))put(fair,s,-52,.58,-.86);
    for(let d=-39;d<=39;d+=8.9)put(pick(boulders),s+d,-52,.67,-.86);
  }
  for(let s of [2489,6758,7604,14840,15708,21520,22012]){
    const pair=group();
    for(const t of both){
      facade(pair,glass,14,14,23,t*19.6);
      for(let side of both)block(pair,chalk,t*19.6+side*6.7,23.91,0,1.15,47.85,24);
      block(pair,ivory,t*19.6,48,0,17.6,1.39,25.84);
    }
    block(pair,slate,0,8.47,0,27,.86,7.3);
    block(pair,0x42869a,0,10.6,0,26.52,3.71,6.9);
    for(let j=-12;j<=12;j+=2.4)block(pair,chalk,j,10.56,3.57,.197,3.52,.28);
    block(pair,ivory,0,12.49,0,26.73,.71,7.57);
    put(pair,s,0);
  }
  for(let s=21368;s<L-25;s+=14.2){
    put(pick(flags),s,-h-2.3,-2.61);put(pick(flags),s,h+2.3,-.63);
  }
}
