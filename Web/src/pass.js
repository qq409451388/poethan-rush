// Kirimine Pass, a fictional Japanese mountain road at dusk.
function buildPass(api){
  const T=THREE,L=api.length,R=api.half,{cos,sin,PI,sqrt,abs,min,max,floor}=Math;
  const tau=2*PI,at=api.at, put=(m,s,x=0,r=0,y=0)=>api.place(m,(s+L)%L,x,r,y);
  let seed=24908;
  function random(){return (seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296}
  const range=(lo,hi)=>lo+(hi-lo)*random(), pick=a=>a[floor(random()*a.length)];
  const G=()=>new T.Group(),boxGeo=new T.BoxGeometry(1,1,1),flatGeo=new T.PlaneGeometry(1,1),cache=new Map();
  function mat(c,lit=true) {
    if(c.isMaterial)return c;
    const key=lit?c:-c-1;
    if(!cache.has(key))cache.set(key,lit?new T.MeshLambertMaterial({color:c}):new T.MeshBasicMaterial({color:c}));
    return cache.get(key);
  }
  function add(g,geo,c,x=0,y=0,z=0){
    const m=new T.Mesh(geo,mat(c));m.position.set(x,y,z);g.add(m);return m;
  }
  function box(g,c,x,y,z,w,h,d){const m=add(g,boxGeo,c,x,y,z);m.scale.set(w,h,d);return m}
  function quad(g,c,x,y,z,w,h,a=0){const m=add(g,flatGeo,c,x,y,z);m.scale.set(w,h,1);m.rotation.y=a;return m}
  function tube(g,c,x,y,z,rt,rb,h,n=7,open=false){return add(g,new T.CylinderGeometry(rt,rb,h,n,1,open),c,x,y,z)}
  function beam(g,c,a,b,w,d=w){
    const v=new T.Vector3(b[0]-a[0],b[1]-a[1],b[2]-a[2]);
    const m=box(g,c,(a[0]+b[0])/2,(a[1]+b[1])/2,(a[2]+b[2])/2,w,v.length(),d);
    m.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),v.normalize());return m
  }
  function texture(w,h,draw,lit=true,wrap=true){
    const canvas=document.createElement('canvas');canvas.width=w;canvas.height=h;
    draw(canvas.getContext('2d'),w,h);
    const map=new T.CanvasTexture(canvas);map.colorSpace=T.SRGBColorSpace;map.anisotropy=4;
    if(wrap)map.wrapS=map.wrapT=T.RepeatWrapping;
    return lit?new T.MeshLambertMaterial({map,side:T.DoubleSide}):new T.MeshBasicMaterial({map,side:T.DoubleSide});
  }
  function buffer(g,c,p,uv,indices){
    const b=new T.BufferGeometry();
    b.setAttribute('position',new T.Float32BufferAttribute(p,3));
    b.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
    b.setIndex(indices);b.computeVertexNormals();return add(g,b,c);
  }
  function frame(s,x=0){
    const a=at(s,x),C=cos(a.yaw),S=sin(a.yaw);
    return (u,off,dy=0)=>{
      const p=at(u,off),X=p.x-a.x,Z=p.z-a.z;
      return [C*X-S*Z,p.y+dy-a.y,S*X+C*Z]
    }
  }
  const steel=0x81949d,poleGrey=0x7b7770,shadow=0x363a41,alum=0xc0c9cc;
  const lampWhite=mat(0xffefc4,false), lampAmber=mat(0xffb159,false);
  const pale=0xd2c7b8,slate=0x444754,roof=0x222c3b,orange=0xf77e20;
  // Sight lines alternate between enclosed rock, open air and inhabited ledges.
  // A gallery has a glazed opening on the indicated side, a bore is enclosed.
  const covers=[
    [650,1120,0,'紅葉隧道'],[3550,3900,-1,'白糸沢'],[4440,4780,0,'双岩隧道'],
    [7080,7490,1,'八雲坂'],[9350,9880,0,'月影隧道'],[12340,12720,-1,'風見沢'],
    [15490,16030,0,'赤松隧道'],[18320,18740,1,'雲海坂'],[19650,20040,0,'夕凪隧道']
  ];
  const bridges=[[2310,2800],[5670,6210],[8550,8980],[11380,12030],[14100,14670],[16890,17310],[20540,21010]];
  const villages=[[1540,2050],[2875,3280],[4880,5330],[7810,8260],[10140,10850],[13080,13630],
    [14750,15120],[16270,16610],[19040,19470],[21060,21340]];
  const autumn=[[228,606],[1100,2320],[3930,4430],[6360,7060],[9900,11400],[12730,14100],[15190,15490],[17400,18290],[20050,20520]];
  const inside=(zones,s,pad=0)=>zones.some(([a,b])=>s>=a-pad&&s<=b+pad);
  const special=(s,pad=0)=>inside(covers,s,pad)||inside(bridges,s,pad)||inside(villages,s,pad);
  function grain(c,w,h,strength){
    const img=c.getImageData(0,0,w,h),pixels=img.data;
    for(let i=0;i<pixels.length;i+=4){
      const d=range(-strength,strength);
      pixels[i]+=d;pixels[i+1]+=d;pixels[i+2]+=d;
    }
    c.putImageData(img,0,0)
  }
  // Cut stone, drainage holes and rain stains along the uphill side.
  const masonry=texture(1024,512,(c,w,h)=>{
    c.fillStyle='#292e32';c.fillRect(0,0,w,h);
    for(let j=0;j<8;j++)for(let i=-1;i<8;i++){
      const x=i*128+64*(j%2),y=j*64;
      const shade=floor(range(90,140)),r=shade+5;
      c.fillStyle='rgb('+r+','+r+','+shade+')';c.fillRect(x+2,y+2,124,60);
      c.fillStyle='rgba(235,235,210,.45)';c.fillRect(x+2,y+2,124,3);
      c.fillRect(x+2,y+3,2,57);c.fillStyle='rgba(4,13,22,.34)';c.fillRect(x+2,y+58,124,4);
      if(i%3===0&&j%3===2){
        c.fillStyle='#333739';c.beginPath();c.arc(x+55,y+32,7,0,tau);c.fill();
      }
    }
    for(let i=0;i<210;i++){
      let x=random()*w,y=random()*h,b=range(60,250);
      const grad=c.createLinearGradient(0,y,0,y+b);
      grad.addColorStop(0,'rgba(24,34,26,.26)');grad.addColorStop(1,'rgba(22,28,25,0)');
      c.fillStyle=grad;c.fillRect(x,y,range(3,26),b);
    }
    grain(c,w,h,23)
  });
  const hillside=texture(512,512,(c,w,h)=>{
    c.fillStyle='#3e483a';c.fillRect(0,0,w,h);
    for(let i=0;i<3800;i++){
      c.fillStyle=pick(['#66614d','#51594b','#364638','#393e35','#293836','#575539','#4a4d32']);
      c.beginPath();c.ellipse(random()*w,random()*h,range(3,17),range(3,10),range(0,PI),0,tau);c.fill();
    }
    grain(c,w,h,24);
  });
  const cap=mat(0xaaa79e);
  const cuts=[
    [1,18,164,3.1],[-1,217,316,3.8],[1,355,531,4.7],[-1,681,768,3.3],
    [1,867,1002,4.8],[1,1144,1327,5.2],[-1,1403,1510,2.7],
    [-1,1773,1969,4.3],[1,2092,2280,4.8],[1,2340,2450,3.4],
    [-1,2585,2733,4.3],[1,2816,2865,2.7],[-1,3010,3165,4.6],[1,3284,3456,3.6]
  ];
  function wall(s,side){
    if(inside(bridges,s,12)||inside(villages,s,6))return 0;
    for(const [a,b,open] of covers)if(s>=a-12&&s<=b+12)return side===open?0:4.8;
    if(s>3480)return Math.max(0,Math.sin(s/161+side*1.5)-.42)*9;
    for(const [i,a,b,h] of cuts)if(i===side&&a<=s&&b>=s){
      return min(1,(s-a)/11,(b-s)/11)*(h+.29*cos(s*.049));
    }
    return 0
  }
  function profile(s,side){
    const H=wall(s,side),x0=R+3.35;
    const top=H-.35,back=x0+.23*H,edge=R+7.85;
    // End the outer flank well below the lowest stretch of tarmac.
    return [
      [x0,-.83],[back,top],[back+.43,top+.04],[edge,max(-1.6,top-.92)],
      [R+10.9,-4.6+.49*H],[R+13.3,-15],[R+13.3,-118]
    ]
  }
  function floorAt(s,x){
    const d=abs(x),pr=profile(s,Math.sign(x));
    for(let i=1;i<pr.length;i++){
      const [a,y]=pr[i-1],[b,z]=pr[i];
      if(a<=d&&d<b)return y+(z-y)*(d-a)/(b-a);
    }
    return -.28*max(0,d-R-2)
  }
  const segments=Math.ceil(L/3.4);
  for(const side of [-1,1])for(let start=0;start<segments;start+=10){
    const stop=min(start+10,segments),s=L*(start+stop)/segments*.5;
    const g=G(),local=frame(s),lines=[];
    for(let j=start;j<=stop;j++){
      const u=j*L/segments,pr=profile(u,side);
      const xa=at(u,0);
      // Keep the hillside within the local radius on the inside of a hairpin.
      const radius=side*xa.curve>0? .89/(side*xa.curve):100;
      const maxX=max(R+7.85,min(R+13.3,radius));
      const row=pr.map(([off,y])=>local(u,side*min(maxX,off),y));
      lines.push({u,row,pr});
    }
    for(const [a,b,material] of [[0,1,masonry],[1,2,cap],[2,6,hillside]]){
      const p=[],uv=[],idx=[],stride=b-a+1;
      lines.forEach(({u,row,pr},i)=>{
        for(let k=a;k<=b;k++){
          p.push(...row[k]);
          uv.push(u/(a===0?7.6:5.5),a===0?(pr[k][1]+.83)/3.8:(pr[k][0]-pr[k][1])/5.5);
          if(i&&k>a){
            const q=i*stride+k-a;
            if(side>0)idx.push(q-stride-1,q-stride,q,q-stride-1,q,q-1);
            else idx.push(q-stride-1,q,q-stride,q-stride-1,q-1,q);
          }
        }
      });
      buffer(g,material,p,uv,idx);
    }
    put(g,s)
  }
  // Forest belts break at the valley overlooks and the two buildings.
  const overlooks=[[-1,0,180],[-1,364,611],[1,690,838],[1,1024,1127],[-1,1160,1380],
    [-1,1509,1780],[1,1808,1972],[-1,2010,2370],[-1,2462,2550],[-1,2740,2885],
    [1,3010,3160],[-1,3280,L]];
  function empty(s,side) {
    if(s>3480)return Math.sin(s/155+side*1.9)<-.31;
    return (side===1&&abs(s-1695)<28)||(side===-1&&abs(s-2942)<28)||
      overlooks.some(([i,a,b])=>i===side&&s>=a&&s<=b);
  }
  function vegetation(type,w,h){
    const g=G();
    for(const a of [0,PI/2]){
      const tree=treePlane(type,w,h);tree.rotation.y=a;g.add(tree)
    }
    return g
  }
  const cedars=[10.2,11.7,13.1,14.4,16,17.3].map(H=>vegetation('fir',H*.82,H));
  const broad=[6.4,7.8,8.7,9.6,10.5].map(H=>vegetation('tree',H*1.01,H));
  // Multipliers use linear RGB; retain the original foliage alpha and light.
  const maple=[[8.4,.44,.14],[6.7,1.34,.13],[5.4,2.41,.26],[8.9,.23,.16],[4.4,1.62,.19]].map((rgb,i)=>{
    const h=8.7+i*1.02,g=vegetation('tree',h*1.04,h);
    for(const t of g.children){
      t.material=t.material.clone();t.material.color.setRGB(...rgb);
      t.material.emissive.setRGB(.054,.007,.002);
    }
    return g;
  });
  // A continuous terrain mesh joins far-away sections of the pass. The lower
  // road limits the rise where the uphill and downhill carriageways approach.
  function mountain(){
    // Sample the entire valley on a local grid. Nearby roads constrain the terrain
    // from above even where the road doubles back by a lower section of hillside.
    const step=10,margin=280;
    let xMin=Infinity,zMin=Infinity,xMax=-Infinity,zMax=-Infinity;
    for(let s=-150;s<=L+150;s+=20){
      const p=at(s);xMin=min(xMin,p.x);xMax=max(xMax,p.x);zMin=min(zMin,p.z);zMax=max(zMax,p.z);
    }
    const ox=floor(xMin/step)*step-margin,oz=floor(zMin/step)*step-margin;
    const nx=Math.ceil((xMax+margin-ox)/step)+1,nz=Math.ceil((zMax+margin-oz)/step)+1,N=nx*nz;
    const levels=new Float32Array(N).fill(-620),capY=new Float32Array(N).fill(1e5);
    const near=new Float32Array(N).fill(1e5),along=new Float32Array(N);
    for(let s=-115;s<L+120;s+=6){
      const p=at(s),ix=floor((p.x-ox)/step),iz=floor((p.z-oz)/step);
      for(let j=max(0,iz-24);j<=min(iz+24,nz-1);j++)for(let i=max(0,ix-24);i<=min(ix+24,nx-1);i++){
        const k=j*nx+i,dx=ox+i*step-p.x,dz=oz+j*step-p.z,d=sqrt(dx*dx+dz*dz);
        levels[k]=max(levels[k],p.y-6.8-max(0,d-7)*.63);
        capY[k]=min(capY[k],p.y-7.5+max(0,d-16)*.65);
        if(d<near[k]){near[k]=d;along[k]=s}
      }
    }
    for(let k=0;k<N;k++){
      const noise=sin(k%nx*.63)*cos(floor(k/nx)*.43)*4.5+sin(k*.126)*2.4;
      levels[k]=min(levels[k]+noise*min(near[k]/33,1),capY[k])-1.6*max(0,near[k]-132)
    }
    for(let row=0;row<nz-1;row+=14)for(let col=0;col<nx-1;col+=14){
      const k0=min(nz-1,row+7)*nx+min(nx-1,col+7);if(near[k0]>218)continue;
      const g=G(),p=[],uv=[],idx=[],xEnd=min(col+14,nx-1),zEnd=min(row+14,nz-1),stride=xEnd-col+1;
      const s=along[k0],q=at(s);
      for(let j=row;j<=zEnd;j++)for(let i=col;i<=xEnd;i++){
        const x=ox+i*step-q.x,z=oz+j*step-q.z,k=j*nx+i;
        p.push(x,levels[k]-q.y,z);uv.push(x/18,z/18);
        if(i>col&&j>row){const a=p.length/3-1;idx.push(a-stride-1,a-1,a,a-stride-1,a,a-stride)}
        if(i===xEnd||j===zEnd||near[k]<26||near[k]>99||random()>.52)continue;
        const u=random(),v=random(),y=(1-v)*((1-u)*levels[k]+u*levels[k+1])+v*((1-u)*levels[k+nx]+u*levels[k+nx+1]);
        const o=pick(random()<.19?broad:cedars).clone();
        o.position.set(x+u*step,y-q.y-2.12,z+v*step);
        o.rotation.y=range(-.71,.71);g.add(o)
      }
      buffer(g,hillside,p,uv,idx);api.place(g,s,0,-q.yaw)
    }
  }
  for(const side of [-1,1])for(let layer=0;layer<3;layer++){
    for(let s=range(0,5);s<L;s+=range(3.4+layer*.42,5.55+layer*.58)){
      if(special(s,7))continue;
      const colour=inside(autumn,s),gap=!colour&&empty(s,side);
      if(gap&&(layer===0||s<188||s>L-110||abs(s-1695)<35||abs(s-2942)<35||random()<.92))continue;
      const x=side*(R+range(5.1,6.45)+layer*2.29);
      if(x*at(s).curve>.79||!api.clear(s,x,min(abs(x)-.22,R+5.7)))continue;
      const leaf=random()<.31+.22*sin(s*.041);
      const m=pick(colour&&random()<.84?maple:leaf?broad:(layer===0?cedars.slice(0,2):cedars));
      put(m,s,x,range(-.69,.69),floorAt(s,x)-.34-(gap?4:0))
    }
  }
  // Rural distribution poles. Each wire connects two actual crossarm tips,
  // including the local heading and elevation difference of the adjoining span.
  const pole=G(),powerX=R+2.03,wire=mat(0x292630,false);
  tube(pole,poleGrey,0,5.35,0,.116,.22,10.8,7,true);
  box(pole,shadow,0,10.04,0,2.53,.16,.17);
  box(pole,shadow,0,8.7,0,1.2,.1,.14);
  for(const x of [-1.05,1.05]){
    beam(pole,shadow,[0,9.13,0],[x,10.04,0],.064);
    tube(pole,pale,x,10.25,0,.085,.106,.33,6,true);
  }
  tube(pole,slate,0,1.93,0,.19,.204,1.44,7,true);
  for(const y of [1.34,1.62,1.9])tube(pole,lampAmber,0,y,0,.212,.212,.108,7,true);
  const transformer=G();
  tube(transformer,steel,.48,8.06,0,.34,.34,1.04);
  tube(transformer,slate,.48,8.62,0,.4,.4,.13);
  box(transformer,shadow,.39,7.49,0,1,.11,.51);
  const poleCount=Math.round(L/32.4);
  for(let i=0;i<poleCount;i++){
    const s=11+i*L/poleCount,q=s+L/poleCount;
    if(special(s,15))continue;
    put(pole,s,powerX);
    if(i%4===0)put(transformer,s,powerX);
    if(special(q,15)||q>=L)continue;
    const local=frame(s,powerX),g=G(),p=[],uv=[],idx=[];
    for(const [dx,dy,sag,r] of [[-1.05,10.41,.57,.025],[1.05,10.41,.57,.025],[-.49,8.75,.85,.039]]){
      const a=local(s,powerX+dx,dy),b=local(q,powerX+dx,dy);
      const theta=Math.atan2(b[2]-a[2],b[0]-a[0]);
      for(let j=0;j<=6;j++){
        const t=j/6,x=a[0]*(1-t)+t*b[0],y=a[1]*(1-t)+t*b[1]-4*sag*t*(1-t),z=a[2]*(1-t)+t*b[2];
        const base=p.length/3;
        for(let k=0;k<3;k++){
          const A=k*tau/3,dr=r*cos(A);
          p.push(x-dr*sin(theta),y+r*sin(A),z+dr*cos(theta));uv.push(k/3,t);
          if(j){const l=base+k,h=base+(k+1)%3;idx.push(l-3,l,h-3,h-3,l,h)}
        }
      }
    }
    buffer(g,wire,p,uv,idx);put(g,s,powerX)
  }
  const lamp=G();
  tube(lamp,steel,0,3.72,0,.077,.135,7.51,7,true);
  tube(lamp,shadow,0,.46,0,.147,.19,.94);
  beam(lamp,steel,[0,7.39,0],[.71,8.04,0],.14);
  beam(lamp,steel,[.71,8.04,0],[2.09,8.38,0],.142);
  box(lamp,steel,2.34,8.4,0,1.24,.18,.5).rotation.z=.06;
  box(lamp,lampWhite,2.36,8.28,0,1.08,.11,.45).rotation.z=.06;
  for(let s=29,i=0;s<L-7;s+=39,i++){
    if(special(s,6)||abs(at(s+5).curve)>.012)continue;
    const side=(s<181||s>L-90)?1:i%5===1?1:-1;
    const x=side*(R+1.66);
    put(lamp,s,x,side>0?PI:0);
    api.glow(s,x-side*2.36,8.27,4.5,0xffaf55,.42);
    api.glow(s,x-side*2.36,8.27,1.72,0xffeead,.57);
  }
  // Amber-rimmed convex traffic mirrors at the tighter switchbacks.
  const mirror=G();
  tube(mirror,orange,0,1.98,0,.062,.077,3.96,7,true);
  box(mirror,shadow,0,2.1,0,.24,.94,.12);
  for(const h of [1.78,2.04,2.30])box(mirror,lampAmber,0,h,.067,.24,.12,.045).rotation.z=.32;
  const mirrorArt=texture(256,256,(c,w,h)=>{
    const grad=c.createLinearGradient(0,0,0,h);
    grad.addColorStop(0,'#445485');grad.addColorStop(.44,'#ffbf9e');grad.addColorStop(.51,'#ff9663');
    grad.addColorStop(.54,'#283443');grad.addColorStop(1,'#363f4f');
    c.fillStyle=grad;c.fillRect(0,0,w,h);c.fillStyle='#242f39';
    for(let i=0;i<80;i++){
      const x=range(0,w),y=135-abs(x-116)*.51+range(-32,13);
      c.beginPath();c.moveTo(x,y);c.lineTo(x-13,155);c.lineTo(x+15,155);c.fill()
    }
    c.fillStyle='#746575';c.beginPath();c.moveTo(-6,240);c.quadraticCurveTo(79,147,158,133);
    c.quadraticCurveTo(139,174,250,254);c.lineTo(-6,256);c.fill();
    c.strokeStyle='#ffa367';c.lineWidth=4;c.beginPath();c.moveTo(79,256);c.quadraticCurveTo(110,149,158,134);c.stroke();
    c.strokeStyle='#fffee3';c.lineWidth=5;c.beginPath();c.arc(128,128,110,3.5,4.76);c.stroke();
  },false,false);
  const rim=tube(mirror,orange,0,3.64,.05,.63,.63,.16,20);rim.rotation.x=PI/2;
  add(mirror,new T.CircleGeometry(.579,20),mirrorArt,0,3.64,.139);
  for(const s of [323,585,796,1040,1593,1770,1850,2041,2124,2563,2769,2815,3286]){
    if(special(s,8))continue;
    const side=-Math.sign(at(s).curve||1);
    put(mirror,s,side*(R+2.25),-side*.44)
  }
  // Retroreflective blue direction signs. The lettering is baked into each face.
  function gantry(kanji,latin){
    const g=G(),surface=texture(1536,384,(c,w,h)=>{
      c.fillStyle='#0a4498';c.fillRect(0,0,w,h);c.lineWidth=10;c.strokeStyle='#f3f6ff';
      c.beginPath();c.roundRect(12,12,w-24,h-24,28);c.stroke();
      c.textAlign='center';c.fillStyle='#ffffff';
      c.font='bold 146px "Yu Gothic","Microsoft YaHei",sans-serif';
      c.fillText(kanji,764,190,924);
      c.font='bold 77px Arial';c.fillText(latin,766,308,909);
      c.lineWidth=10;c.beginPath();c.moveTo(68,110);c.quadraticCurveTo(172,81,276,110);
      c.quadraticCurveTo(278,211,172,291);c.quadraticCurveTo(62,211,68,110);c.stroke();
      c.font='bold 94px Arial';c.fillText('78',172,211);
      c.beginPath();c.moveTo(1372,58);c.lineTo(1473,189);c.lineTo(1404,163);
      c.lineTo(1404,309);c.lineTo(1340,309);c.lineTo(1340,163);c.lineTo(1271,189);c.fill();
      grain(c,w,h,6);
    },false,false);
    for(const side of [-1,1]){
      const x=side*(R+1.14);
      tube(g,steel,x,4.08,0,.17,.23,8.16,9);
      box(g,slate,x,.49,0,.68,1,.75);
      beam(g,steel,[x,6.41,0],[x-side*1.46,7.86,0],.15);
    }
    for(const y of [7.07,7.96])box(g,steel,0,y,0,2*R+2.4,.21,.31);
    for(let i=-8;i<8;i++)beam(g,steel,[i*.9,7.07+i%2*.89*((i<0)?-1:1),0],[(i+1)*.9,7.07+(1-abs(i%2))*.89,0],.08);
    box(g,shadow,0,7.42,.19,9.55,2.42,.16);
    quad(g,surface,0,7.42,.282,9.48,2.37);
    for(const x of [-4.46,-1.52,1.52,4.46])box(g,steel,x,7.45,.035,.13,2.53,.11);
    return g
  }
  put(gantry('霧 峰 山 頂','Kirimine Summit'),97);
  put(gantry('霧 峰 峠','Kirimine Pass'),1489);
  // Mountain shrine and roadside tea house. Use intersecting curved eaves,
  // a ridge cap, tiled veranda, wood lattice windows and hanging lanterns.
  const red=0xba341e,blackWood=0x291c1e,wood=0x763e28,cream=0xeee1c8;
  const warm=mat(0xffbf78,false),duskRed=mat(0xff5e34,false);
  const tiles=texture(512,512,(c,w,h)=>{
    c.fillStyle='#263145';c.fillRect(0,0,w,h);
    for(let i=0;i<10;i++){
      const x=w*i/10;
      c.fillStyle='#181c2b';c.fillRect(x,0,16,h);
      c.fillStyle='#6e7582';c.fillRect(x+6,0,9,h);
      c.fillStyle='#40485a';c.fillRect(x+10,0,9,h)
    }
    for(let j=0;j<8;j++){
      c.fillStyle='#121925';c.fillRect(0,j*h/8,w,4);
      c.fillStyle='#666c80';c.fillRect(0,j*h/8+4,w,4)
    }
  });
  function eaves(g,x,y,z,w,d,h){
    for(let side=0;side<4;side++){
      const p=[],uv=[],idx=[],W=side%2?d:w,D=side%2?w:d;
      const a=side*PI*.5;
      for(let j=0;j<=4;j++)for(let i=0;i<=10;i++){
        const t=j/4,b=i/5-1;
        const X=b*(.5*W*(1-t)+max(0,(W-D)*.5)*t),Z=D*(1-t)*.5;
        const Y=y+h*(.49*t+.51*t*t)+.57*Math.pow(b,4)*(1-t);
        p.push(x+cos(a)*X+sin(a)*Z,Y,z+cos(a)*Z-sin(a)*X);
        uv.push(X/2.72,1.39*t);
        if(i&&j){const k=j*11+i;idx.push(k-12,k-11,k,k-12,k,k-1)}
        if(j===0&&i)beam(g,roof,p.slice(-6,-3),p.slice(-3),.24,.2);
      }
      buffer(g,tiles,p,uv,idx)
    }
    box(g,roof,x,y+h+.12,z,w-d+.89,.3,.34);
    for(let side of [-1,1])box(g,roof,x+side*((w-d)*.5+.38),y+h+.28,z,.42,.49,.48)
  }
  function paperLantern(g,x,y,z){
    const geo=new T.SphereGeometry(.27,9,6),light=add(g,geo,duskRed,x,y,z);light.scale.y=1.38;
    for(const s of [-1,1])tube(g,blackWood,x,y+s*.36,z,.118,.118,.095,7);
    box(g,blackWood,x,y+.54,z,.036,.38,.037);
    for(let i=-1;i<2;i++)tube(g,warm,x,y+i*.12,z,i===0?.273:.258,i===0?.273:.258,.02,9,true)
  }
  function lodge(shrine){
    const g=G(),paint=shrine?red:wood;
    const base=new T.BoxGeometry(18.68,17.15,18.52),uv=base.attributes.uv;
    for(let i=0;i<uv.count;i++)uv.setXY(i,uv.getX(i)*3,uv.getY(i)*5);
    add(g,base,masonry,0,-8.55,0);
    box(g,pale,0,.03,0,18.88,.28,18.66);
    for(const side of [-1,1]){
      for(let i=0;i<5;i++){
        const bush=vegetation('tree',3.2+i%2*.6,2.75+i%2*.57);
        bush.position.set(side*8.27,-.27,7.6-i*3.3);bush.rotation.y=.27*i;g.add(bush);
      }
      for(let i=0;i<=4;i++)box(g,slate,side*(4.05+i*1.17),.61,8.51,.19,.97,.19);
      box(g,paint,side*6.37,.98,8.51,4.95,.14,.16);
      box(g,paint,side*6.37,.63,8.51,4.95,.1,.12);
    }
    box(g,blackWood,0,.45,-1.6,13.89,.62,8.8);
    box(g,paint,0,.8,-1.6,14.14,.18,9.11);
    box(g,cream,0,2.51,-1.6,12.72,3.35,7.14);
    box(g,paint,0,4.14,-1.58,13.92,.42,7.64);
    for(let side of [-1,1]){
      const y=2.44;
      for(let i=-2;i<=2;i++){
        const x=i*2.52,z=-1.6+side*3.62;
        box(g,paint,x-1.25,2.52,z,.19,3.28,.28);
        box(g,blackWood,x,y,z,2.26,2.58,.19);
        box(g,warm,x,y,z+side*.1,2.06,2.27,.03);
        for(let k=-2;k<=2;k++)box(g,blackWood,x+k*.369,y,z+side*.13,.041,2.35,.04);
        for(let k=-2;k<=2;k++)box(g,blackWood,x,y+k*.41,z+side*.13,2.13,.039,.04);
      }
      for(let j=-1;j<=1;j++){
        const z=j*2.35-1.6;
        box(g,paint,6.42*side,y,z,.18,3.27,.25);
        box(g,warm,6.39*side,y,z+1.04,.12,1.98,1.54);
        for(let k=-1;k<=1;k++)box(g,wood,6.48*side,y,z+1.05+k*.4,.04,2,.05);
      }
    }
    for(let x of [-6.66,-3.73,-1.58,1.58,3.73,6.66]){
      box(g,paint,x,2.59,2.64,.22,3.56,.22);
      box(g,blackWood,x,1.1,2.64,.36,.49,.36);
      box(g,paint,x,4.02,2.64,.7,.32,.52);
    }
    for(const x of [-5.22,-2.58,2.58,5.22])paperLantern(g,x,3.38,2.98);
    for(let k=0;k<4;k++)box(g,slate,0,.188+k*.17,4.15-k*.334,4.26,.33,.43);
    eaves(g,0,4.29,-1.62,16,10.42,2.88);
    if(shrine){
      eaves(g,0,4.47,1.66,6.91,5.26,1.48);
      const Z=6.95;
      for(const side of [-1,1]){
        const x=side*2.66;
        tube(g,red,x,2.98,Z,.238,.324,5.66,12).rotation.z=side*.038;
        tube(g,blackWood,x+side*.1,.66,Z,.351,.438,1.07,12);
        tube(g,red,x,5.46,Z,.42,.32,.34,12);
        box(g,blackWood,x,5.72,Z,.83,.22,.78);
      }
      box(g,red,0,4.41,Z,7.3,.37,.32);
      box(g,red,0,5.89,Z,8.39,.42,.52);
      box(g,blackWood,0,6.18,Z,8.89,.23,.79);
      box(g,red,0,5.11,Z,.61,1.22,.26);
      box(g,blackWood,0,5.18,Z+.24,.89,1.34,.13);
      for(const s of [-1,1]){
        box(g,blackWood,4.67*s,6.28,Z,1.09,.25,.79).rotation.z=s*.19;
        box(g,red,4.36*s,5.99,Z,.87,.28,.49).rotation.z=s*.19;
      }
      for(const x of [-4.45,4.45]){
        box(g,slate,x,.92,5.34,.45,1.74,.45);
        box(g,slate,x,1.76,5.34,.94,.17,.94);
        box(g,warm,x,2.12,5.34,.72,.65,.72);
        for(let a of [-1,1])for(let b of [-1,1])box(g,blackWood,x+a*.35,2.12,5.34+b*.35,.073,.78,.073);
        tube(g,slate,x,2.64,5.34,.21,.86,.43,4).rotation.y=PI/4;
      }
    }else{
      const curtain=texture(512,160,(c,w,h)=>{
        c.fillStyle='#772123';c.fillRect(0,0,w,h);c.fillStyle='#ffedcd';
        c.textAlign='center';c.font='bold 92px "Yu Mincho","Microsoft YaHei",serif';c.fillText('峠の茶屋',w/2,113);
        for(let i=0;i<5;i++){c.fillStyle='#340c10';c.fillRect(54+101*i,24,4,h)}
      },false,false);
      quad(g,curtain,0,3.13,2.72,3.04,.96)
    }
    return g
  }
  for(const [s,x,b] of [[1695,18.52,true],[2942,-18.74,false]]){
    if(!api.clear(s,x,18))continue;
    const a=x>0?-1.394:1.397;
    put(lodge(b),s,x,a);
    for(const j of [-5.22,-2.58,2.58,5.22]){
      api.glow(s+j*sin(a)-2.98*cos(a),x+j*cos(a)+2.98*sin(a),3.38,2.87,0xff6f24,.42)
    }
  }
  // Sweep the structure with the centre line. Adjacent sections share end
  // positions, including on the grades and the tightest descending hairpins.
  function sweep(s0,s1,outline,m,period){
    const n=Math.ceil((s1-s0)/3.3),s=(s0+s1)/2,local=frame(s),g=G(),p=[],uv=[],idx=[],stride=outline.length;
    for(let j=0;j<=n;j++){
      const u=s0+(s1-s0)*j/n;
      for(let k=0;k<stride;k++){
        const [x,y,v]=outline[k];p.push(...local(u,x,y));uv.push((u-s0)/period,v??k/(stride-1));
        if(j&&k){const h=j*stride+k;idx.push(h-stride-1,h-stride,h,h-stride-1,h,h-1)}
      }
    }
    buffer(g,m,p,uv,idx);put(g,s);
  }
  const tunnelMats=['#ffc67d','#81cbff'].map((hue,i)=>texture(512,512,(c,w,h)=>{
    const grad=c.createLinearGradient(0,0,0,h);
    ['#181d24','#57545a','#88847b','#48454b','#24232b','#151821','#24232b','#48454b',
     '#88847b','#57545a','#181d24'].forEach((col,k)=>grad.addColorStop(k/10,col));
    c.fillStyle=grad;c.fillRect(0,0,w,h);
    for(const y of [0,396]){
      for(let j=y;j<y+116;j+=13)for(let x=0;x<w;x+=32){
        c.fillStyle='rgba(230,211,175,'+range(.07,.32)+')';c.fillRect(x,j,31,12);
      }
    }
    for(const y of [83,420]){
      c.fillStyle=i?'#107892':'#b43815';c.fillRect(0,y,512,9);
      c.fillStyle=hue;c.fillRect(0,y+3,512,1.7);
    }
    for(const y of [157,355]){
      const a=c.createRadialGradient(256,y,3,256,y,123);
      a.addColorStop(0,hue);a.addColorStop(.38,hue+'47');a.addColorStop(1,hue+'00');
      c.fillStyle=a;c.fillRect(0,y-124,w,248);
    }
    for(let j=0;j<h;j+=32){c.fillStyle='#050c1c36';c.fillRect(0,j,w,1)}
    for(let j=0;j<w;j+=128){c.fillStyle='#141a224d';c.fillRect(j,0,2,h)}
    grain(c,w,h,11);
  },false));
  const hazard=texture(128,256,(c,w,h)=>{
    c.fillStyle='#151923';c.fillRect(0,0,w,h);
    c.fillStyle='#ffbf4d';
    for(let j=-128;j<320;j+=85){
      c.beginPath();c.moveTo(0,j);c.lineTo(w,j+64);c.lineTo(w,j+105);c.lineTo(0,j+41);c.fill()
    }
  },false);
  const W=R+2.32;
  covers.forEach(([a,b,open,title],zone)=>{
    const cool=zone===2||zone===5||zone===8,light=mat(cool?0xe2f7ff:0xffecbd,false);
    const rim=mat(cool?0x77d1ff:0xff9641,false),step=(b-a)/Math.ceil((b-a)/(open?8.5:12.6));
    const shell=[[-W,-.4,0],[-W,4.7,.219],[-W+1.15,6.82,.302],[-W+3.64,8.36,.396],
      [0,8.93,.5],[W-3.64,8.36,.604],[W-1.15,6.82,.698],[W,4.7,.781],[W,-.4,1]];
    const shape=!open?shell:open===1?shell.slice(0,-1):shell.slice(1);
    sweep(a,b,shape,tunnelMats[+cool],step);
    const rib=G();
    for(let j=1;j<shell.length;j++){
      const [x,y]=shell[j-1],[u,v]=shell[j];
      beam(rib,open?0x946553:0x39404a,[x,y,0],[u,v,0],open?.64:.3,open?.72:.26);
    }
    const strip=G();
    for(const side of [-1,1]){
      box(strip,0x1a2733,side*(W-1.28),6.65,0,.58,.43,3.56);
      box(strip,light,side*(W-1.28),6.41,0,.57,.087,3.36);
      box(strip,rim,side*(W-1.28),6.62,1.81,.48,.26,.045);
      box(rib,rim,side*(W-(open?.38:.21)),1.66,0,.15,.58,.24);
      if(open===side){
        box(rib,0xb2a59e,side*W,2.47,0,.97,5.7,.85);
        beam(rib,0x9d8d83,[side*W,3.8,0],[side*(W-2.45),7.13,0],.51,.81);
        box(rib,0x774332,side*W,1.13,0,1.09,2.52,.97);
      }
    }
    for(let j=0;j<Math.round((b-a)/step);j++){
      const s=a+j*step;
      put(rib,s);put(strip,s+step*.5);
      for(const side of [-1,1])api.glow(s+step*.5,side*(W-1.28),6.32,5.3,cool?0x84cbff:0xffbf60,.66);
    }
    put(rib,b);
    const portal=G(),label=texture(512,96,(c,w,h)=>{
      c.fillStyle='#202a34';c.fillRect(0,0,w,h);c.lineWidth=3;c.strokeStyle='#efda9b';c.strokeRect(5,5,502,86);
      c.fillStyle='#ffe5ac';c.font='bold 62px "Yu Mincho","Microsoft YaHei",serif';c.textAlign='center';
      c.fillText(title.split('').join(' '),256,69);
    },false);
    for(const side of [-1,1]){
      const x=side*(W+3.48);
      box(portal,masonry,x,4.1,0,7.36,9.84,3.53);
      box(portal,0xaaa297,side*W,3.07,0,.96,6.5,4.31);
      quad(portal,hazard,side*W,1.86,2.166,.71,3.6);
      beam(portal,0x9d958b,[side*W,5.5,0],[side*(W-4.65),9.25,0],1.1,4.3);
      box(portal,0x9c9d96,side*(W+4.1),8.99,0,8.2,.41,4);
      box(portal,light,side*W,5.83,2.27,.55,.24,.21);
      if(!open){
        const tree=cedars[zone%3].clone();tree.position.set(x,8.51,-4.65);portal.add(tree);
        box(portal,masonry,x,2.95,-4.31,7.19,12.46,6.41);
      }
    }
    box(portal,0x8b8887,0,9.04,0,W*2+2.38,1.91,4.37);
    box(portal,0xcec8ba,0,10.08,0,W*2+2.9,.31,4.65);
    box(portal,rim,0,8.11,2.23,10.55,.126,.08);
    quad(portal,label,0,9.12,2.22,7.54,1.41);
    put(portal,a);put(portal,b,0,PI);
  });
  // Curved steel crossings with a central suspension cable or a triangulated roof.
  bridges.forEach(([a,b],district)=>{
    const truss=[1,4,6].includes(district),paint=[0xc33426,0x2c566c,0xd4692e,0xdcd2bd,0x9e3a25,0xc33021,0x4a6d82][district];
    const edge=R+1.6,light=mat(truss?0xffda81:0xff5132,false);
    const count=Math.ceil((b-a)/(truss?21:116)),span=(b-a)/count,H=truss?9.3:23.6,tower=G();
    for(const side of [-1,1]){
      const x=side*edge;
      box(tower,0x64646b,x,.65,0,1.47,1.91,1.68);
      box(tower,paint,x,H/2,0,truss?.65:1.03,H,1.15);
      box(tower,paint,x,H-.3,0,1.2,1.3,1.46);
      box(tower,light,x,H+.51,0,.42,.26,.5);
      beam(tower,paint,[x,5.14,0],[x-side*3.4,8.87,0],.46,.72);
      if(!truss){
        box(tower,paint,x*1.14,H*.5,0,.42,H,1.13);
        for(let j=0;j<6;j++)beam(tower,paint,[x,3.89*j,0],[x*1.14,3.89*(j+1),0],.22,.25);
      }
    }
    box(tower,paint,0,9,0,edge*2+.67,.71,.77);
    box(tower,lampWhite,0,8.59,0,4.2,.094,.35);
    if(!truss){
      box(tower,paint,0,H-1,0,edge*2+.25,1.33,1.12);
      for(const side of [-1,1])beam(tower,paint,[side*edge,9,0],[-side*edge,H-1,0],.42,.42)
    }
    for(let i=0;i<=count;i++){
      const s=a+i*span;put(tower,s);
      api.glow(s,0,8.42,4.2,0xffc474,.46);
      if(!truss)for(const d of [-1,1])api.glow(s,d*edge,H+.65,6,0xff4318,.8);
      if(i===count)break;
      const g=G(),local=frame(s),n=truss?3:17;
      for(let j=0;j<n;j++)for(const side of [-1,1]){
        const pos=(k,h)=>local(s+k*span/n,side*edge,h);
        const cable=k=>pos(k,2.35+(H-2.35)*(k/n*2-1)**2);
        beam(g,paint,pos(j,1.22),pos(j+1,1.22),.28);
        beam(g,paint,pos(j,.25),pos(j+1,.25),.38);
        if(truss){
          beam(g,paint,pos(j,9),pos(j+1,9),.39);
          beam(g,paint,pos(j,j%2?9:.57),pos(j+1,j%2?.57:9),.37);
          beam(g,paint,pos(j,9),local(s+(j+1)*span/n,-side*edge,9),.19);
        }else{
          beam(g,paint,cable(j),cable(j+1),.31);
          beam(g,0x5c5552,pos(j,1.25),cable(j),.091);
        }
        const [x,y,z]=pos(j,1.4);
        box(g,light,x,y,z,.3,.19,.38);box(g,paint,x,y-.76,z,.21,1.53,.24)
      }
      put(g,s);
    }
  });
  // Hot-spring hamlets. One baked lattice pattern lights the paper windows.
  const timber=texture(512,256,(c,w,h)=>{
    c.fillStyle='#211826';c.fillRect(0,0,w,h);
    for(let j=0;j<2;j++)for(let i=0;i<6;i++){
      const x=i*85+6,y=j*129+10,g=c.createLinearGradient(0,y,0,y+100);
      g.addColorStop(0,'#a55223');g.addColorStop(.35,'#ffcc72');g.addColorStop(1,'#e58343');
      c.fillStyle=(i===4&&j===1)?'#554034':g;c.fillRect(x,y,74,95);
      c.fillStyle='#502c1e';
      for(let k=1;k<=5;k++)c.fillRect(x+k*12,y,2,96);
      for(let k=1;k<=4;k++)c.fillRect(x,y+k*19,74,2);
      c.fillStyle='#231823';c.fillRect(x+35,y,4,96);
      c.fillStyle='#88502a';c.fillRect(x-4,y+96,84,6);
    }
    grain(c,w,h,8);
  },false);
  const paper=new T.SphereGeometry(1,7,4);
  const houses=['温泉','そば','旅館','茶屋','山荘','甘味'].map((name,j)=>{
    const g=G(),H=j%3===0?9.9:7.1,paint=[0x4c2931,0x133e52,0x70522a,0x912b22,0x31594d,0x502143][j];
    const board=texture(128,384,(c,w,h)=>{
      c.fillStyle=['#a71a12','#f8cf81','#1e3440'][j%3];c.fillRect(0,0,w,h);
      c.lineWidth=5;c.fillStyle=c.strokeStyle=j%3===1?'#461922':'#fff1b0';c.strokeRect(6,6,w-12,h-12);
      c.textAlign='center';c.font='bold 96px "Yu Mincho","Microsoft YaHei",serif';
      c.fillText(name[0],64,165);c.fillText(name[1],64,285);
    },false);
    box(g,masonry,0,-4.3,0,14.58,9.24,12.1);
    box(g,blackWood,0,H*.5,0,12.69,H,9.87);
    quad(g,timber,0,H*.489,4.95,12.48,H-.88);
    for(const side of [-1,1]){
      quad(g,timber,side*6.37,H*.49,0,9.62,H-.92,side*PI/2);
      const e=box(g,tiles,0,H+.82,side*2.76,14.06,.36,6.01);e.rotation.x=side*.315;
      box(g,0x5f321e,side*6.27,H*.48,4.99,.32,H,.37);
      box(g,0x452524,side*6.4,H*.48,0,.29,H,.24);
    }
    box(g,roof,0,H+1.82,0,14.3,.36,.34);
    box(g,roof,0,H*.52,5.23,13.46,.26,1.56).rotation.x=.13;
    box(g,paint,0,H*.52-.62,5.84,11.73,.92,.135);
    for(let i=-2;i<=2;i++){
      box(g,wood,2.43*i,H*.24,5.12,.15,H*.53,.17);
      add(g,paper,duskRed,2.43*i,H*.49-.96,5.98).scale.set(.24,.36,.24);
    }
    box(g,wood,-5.7,4.1,5.66,1.57,4.51,.43);
    quad(g,board,-5.7,4.1,5.91,1.35,4.29);
    return g;
  });
  const gate=G();
  for(const side of [-1,1]){
    const x=side*(R+1.52);
    tube(gate,red,x,4.76,0,.38,.54,9.82,10,true);
    tube(gate,blackWood,x,.82,0,.59,.63,1.68,10);
    box(gate,red,x,9.37,0,2.07,.61,1.48);
    beam(gate,0x29242d,[x,9.98,0],[x+side*3.4,10.56,0],.64,1.3);
    beam(gate,red,[x,9.5,0],[x+side*2.79,9.91,0],.53,1.15);
    for(const d of [-1,1])box(gate,red,x,2.4,d*1.05,.28,4.91,.25).rotation.x=d*.23;
  }
  box(gate,red,0,7.69,0,2*R+6.35,.61,.7);
  box(gate,red,0,9.53,0,2*R+3.12,.58,1.09);
  box(gate,blackWood,0,10.01,0,2*R+3.28,.67,1.31);
  box(gate,wood,0,8.6,0,1.52,2.15,.94);
  box(gate,0xcb953b,0,8.6,.48,1.18,1.82,.09);
  const festoon=G();
  for(const side of [-1,1])box(festoon,blackWood,side*(R+1.48),4,0,.19,8.37,.19);
  for(let j=-6;j<=6;j++){
    const f=t=>[t*(R+1.48)/6,6.65+.042*t*t,0];
    if(j<6)beam(festoon,blackWood,f(j),f(j+1),.049);
    const [x,y]=f(j);
    add(festoon,paper,j%2?duskRed:warm,x,y-.49,0).scale.set(.315,.429,.315);
    box(festoon,blackWood,x,y-.065,0,.29,.15,.29);
    box(festoon,blackWood,x,y-.9,0,.26,.095,.26);
  }
  villages.forEach(([a,b],i)=>{
    if(i%2===0){put(gate,a+9);put(gate,b-13)}
    for(let s=a+31;s<b-26;s+=i%2?81:48){
      put(festoon,s);
      for(let j=-2;j<=2;j++)api.glow(s,j*(R+1.48)/3,6.19+j*j*.168,3.36,0xff7d33,.48);
    }
    for(const side of [-1,1])for(let s=a+12+(side>0?7:0);s<b-8;s+=range(16.7,23.5)){
      if((side>0&&abs(s-1695)<22)||(side<0&&abs(s-2942)<22))continue;
      const x=side*range(16.63,18.11);
      if(!api.clear(s,x,16.5))continue;
      put(pick(houses),s,x,-side*PI/2+range(-.083,.083));
      api.glow(s,x-side*6.3,2.83,5.1,0xff9038,.43);
    }
  });
  for(const [s,a,b] of [[2190,'紅 葉 橋','Momiji Bridge'],[5430,'白 糸 川','Shiraito River'],
    [8270,'金 霞 橋','Kinka Bridge'],[11260,'雲 海 峠','Unkai Pass'],[13950,'赤 松 峠','Akamatsu'],
    [16720,'月 影 橋','Tsukikage Bridge'],[20160,'夕 凪 峠','Yunagi Pass']])put(gantry(a,b),s);
  mountain();
}
