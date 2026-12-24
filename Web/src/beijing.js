/* Warm floodlights along Chang'an Avenue. All geometry, façades and tile
   textures are generated locally to keep the offline build self-contained. */
function buildCapital(api) {
  const T=THREE, PI=Math.PI, L=api.length, R=api.half;
  let seed=75029;
  const rnd=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
  const G=()=>new T.Group(), cube=new T.BoxGeometry(1,1,1), plane=new T.PlaneGeometry(1,1);
  const mats=new Map();
  function mat(c) {
    if(typeof c!=='number') return c;
    if(!mats.has(c)) mats.set(c,new T.MeshBasicMaterial({color:c}));
    return mats.get(c);
  }
  function art(w,h,draw,extra={}){
    const c=document.createElement('canvas');c.width=w;c.height=h;
    draw(c.getContext('2d'),w,h);
    const t=new T.CanvasTexture(c); t.colorSpace=T.SRGBColorSpace; t.anisotropy=4;
    return new T.MeshBasicMaterial({map:t,...extra});
  }
  function grad(c,h,...cols){
    const a=c.createLinearGradient(0,0,0,h);
    cols.forEach((v,i)=>a.addColorStop(i/(cols.length-1),v));return a;
  }
  function bloom(c,x,y,w,h,col) {
    c.save(); c.translate(x,y); c.scale(w,h);
    const a=c.createRadialGradient(0,0,0,0,0,1);
    a.addColorStop(0,col); a.addColorStop(1,'rgba(255,150,55,0)');
    c.fillStyle=a;c.fillRect(-1,-1,2,2);c.restore();
  }
  function put(g,geo,col,x=0,y=0,z=0,w=1,h=1,d=1){
    const m=new T.Mesh(geo,mat(col));m.position.set(x,y,z);m.scale.set(w,h,d);g.add(m);return m;
  }
  const box=(g,c,x,y,z,w,h,d)=>put(g,cube,c,x,y,z,w,h,d);
  function poster(g,c,x,y,z,w,h,yaw=0) {
    const m=put(g,plane,c,x,y,z,w,h);m.rotation.y=yaw;return m;
  }
  function pipe(g,c,x,y,z,rt,rb,h,n=8,open=false) {
    return put(g,new T.CylinderGeometry(rt,rb,h,n,1,open),c,x,y,z);
  }
  function bar(g,c,a,b,w,n=5){
    const p=new T.Vector3(...a),q=new T.Vector3(...b), m=p.clone().lerp(q,.5);
    const t=pipe(g,c,m.x,m.y,m.z,w,w,p.distanceTo(q),n,true);
    t.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),q.sub(p).normalize());return t;
  }
  function face(g,c,vs,uv=[0,0,1,0,1,1,0,1]){
    const geo=new T.BufferGeometry();
    geo.setAttribute('position',new T.Float32BufferAttribute(vs.flat(),3));
    geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
    geo.setIndex([0,1,2,0,2,3]);geo.computeVertexNormals();return put(g,geo,c);
  }
  const glow=(s,x,y,size,c,a)=>api.glow(s,x,y,size,c,a);
  // Reserve the bridge decks, underpasses and sight lines before infilling
  // the adjacent blocks. Stations are in metres on the 22.5 km stage.
  const scale=L/22500,station=s=>s*scale;
  const spans=[
    [270,630,'fly'],[2160,2270,'mall'],[6570,7370,'park'],[7490,8600,'plaza'],
    [14100,14500,'fly'],[21465,22335,'fly']
  ];
  function span(s,margin=0){
    const u=s/scale;
    for(const [a,b,z] of spans)if(u>=a-margin&&u<=b+margin)return z;
    return ''
  }
  function district(s){
    const u=s/scale;
    return u<2200?'finance':u<4450?'mall':u<8650?'old':u<10300?'hotel':'east'
  }
  const orb=new T.IcosahedronGeometry(1,0), pearl=new T.SphereGeometry(1,10,7), globe=new T.SphereGeometry(1,8,4);
  function fluted(a,b,t) {
    return art(128,256,(c,w,h)=>{
      const g=c.createLinearGradient(0,0,w,0);
      for(let i=0;i<4;i++){
        g.addColorStop(i/4,a);g.addColorStop(i/4+.08,b);g.addColorStop(i/4+.2,b);
      }
      g.addColorStop(1,a);c.fillStyle=g;c.fillRect(0,0,w,h);
      for(let i=0;i<w;i+=4){c.fillStyle='#190e1130';c.fillRect(i,0,1,h);}
      c.fillStyle=grad(c,h,'#15060b96','#16081905','#16081910','#15060d60');c.fillRect(0,0,w,h);
      c.fillStyle=t;c.fillRect(0,20,w,5);c.fillRect(0,h-9,w,4);
    });
  }
  const marble=fluted('#b17c45','#ffe4b0','#f7d590'),redwood=fluted('#770e07','#fa3b14','#ffad36');
  const pole=G(), off=R+1.65;
  const bronze=0x8a7354, steel=0x706546, gilt=0xffda84, white=0xfff8d5;
  // White branching lamp standards. The glow is shared by the whole crown.
  pipe(pole,0x4c4340,0,.43,0,.21,.34,.86,8);
  pipe(pole,bronze,0,4.7,0,.085,.158,7.86,7,true);
  for(const y of [1,7.55,8.56]) pipe(pole,0xd8b475,0,y,0,.18,.16,.135,6,true);
  for(const i of [-3,-2,-1,0,1,2,3]){
    const k=Math.abs(i), x=i*.63,y=10.25-k*.48,z=k===2?.28:0;
    if(i===0) bar(pole,bronze,[0,8.46,0],[x,y-.24,z],.075);
    else {
      bar(pole,0xb29a73,[0,y-.99,0],[x,y-.61,z],.055,4);
      bar(pole,0xb29a73,[x,y-.61,z],[x,y-.2,z],.055,4);
    }
    const r=i?.295:.40;
    put(pole,globe,white,x,y,z,r,r*1.12,r);
  }
  const pool=art(128,128,(c)=>bloom(c,64,64,64,64,'rgba(255,202,126,.17)'),
      {transparent:true,depthWrite:false,blending:T.AdditiveBlending});
  const poolG=G();poster(poolG,pool,0,0,0,23,32).rotation.x=-PI/2;
  const knot=G();
  const lanternTex=art(96,192,(c,w,h)=>{
    c.fillStyle=grad(c,h,'#a4100b','#ff4d19','#ff3312','#bb0f06');c.fillRect(0,0,w,h);
    c.strokeStyle='#ffba51';c.lineWidth=2;c.strokeRect(5,5,w-10,h-10);
    c.fillStyle='#ffcc6d';
    for(let j=0;j<5;j++){
      const a=j*PI*2/5;c.beginPath();c.ellipse(48+15*Math.sin(a),97+15*Math.cos(a),6,12,-a,0,2*PI);c.fill();
    }
    c.fillStyle='#ffdc83';c.fillRect(0,2,w,6);c.fillRect(0,h-8,w,6);
  },{side:T.DoubleSide});
  bar(knot,steel,[0,6.85,0],[1.02,6.85,0],.045);
  poster(knot,lanternTex,.61,5.98,0,.72,1.63);
  function canopy() {
    const old=seed;
    const m=art(384,512,(c,w,h)=>{
      c.lineCap='round';
      const leaves=[];
      function twig(x,y,r,len,angle,n){
        const nx=x+Math.sin(angle)*len,ny=y-Math.cos(angle)*len;
        c.strokeStyle='#231e22';c.lineWidth=r;c.beginPath();c.moveTo(x,y);c.lineTo(nx,ny);c.stroke();
        c.strokeStyle='#725740';c.lineWidth=r*.2;c.beginPath();c.moveTo(x+r*.33,y);c.lineTo(nx+r*.35,ny);c.stroke();
        if(n===0){leaves.push([nx,ny]);return;}
        for(let i=-1;i<=1;i++) {
          const a=angle*.69+i*.73+(rnd()-.5)*.36;
          twig(nx,ny,r*.65,len*(.59+rnd()*.21),a,n-1);
        }
      }
      twig(196,512,19,148,-.05,4);
      leaves.sort((a,b)=>a[1]-b[1]);
      for(const [x,y] of leaves){
        const r=22+rnd()*30;
        const g=c.createRadialGradient(x+7,y+10,0,x,y,r);
        g.addColorStop(0,'#233827');g.addColorStop(1,'#0a191a');
        c.fillStyle=g;c.beginPath();c.arc(x,y,r*.82,0,PI*2);c.fill();
        for(let i=0;i<166;i++){
          const a=rnd()*PI*2,t=Math.sqrt(rnd()),v=rnd();
          const px=x+Math.cos(a)*t*r,py=y+Math.sin(a)*t*r;
          if(px<2||px>w-2||py<3)continue;
          c.fillStyle=v<.88?['#101f1c','#1d2c22','#1a261c','#182723'][i%4]:
            Math.cos(a-1.1)>.58?(v>.975?'#897943':'#566334'):'#2d4831';
          c.beginPath();c.ellipse(px,py,2+rnd()*4,1+rnd()*2,a,0,PI*2);c.fill();
        }
      }
    },{side:T.DoubleSide,alphaTest:.39});
    seed=old;return m;
  }
  const foliage=typeof treePlane==='function'?null:canopy();
  const treeVariants=[];
  for(let i=0;i<4;i++){
    const tree=G(), h=8+i*1.4, w=h*(.78+.13*rnd());
    if(typeof treePlane==='function'){
      for(let k=0;k<2;k++){
        const p=treePlane('tree',w,h);p.rotation.y+=k*PI/2; tree.add(p);
      }
    } else {
      for(let k=0;k<2;k++)poster(tree,foliage,0,h*.5,0,w,h,k*PI/2);
    }
    treeVariants.push(tree);
  }
  function row(s,sign,start=0){
    return api.clear(s,sign*start,Math.min(14,start-.15));
  }
  const nL=Math.round(L/34.5);
  const modern=G();
  box(modern,0x455678,0,4.56,0,.19,9.12,.19);
  bar(modern,0x8599ad,[0,9,0],[2,9.73,0],.084);
  box(modern,0x405677,2.75,9.72,0,1.74,.21,.47);
  box(modern,0xd4f8ff,2.72,9.59,0,1.71,.105,.44);
  box(modern,0x57b6ed,0,2,0,.21,2.73,.212);
  for(let j=0;j<nL;j++){
    const s=(j+.42)*L/nL;
    const zone=span(s,6),districtName=district(s);
    if(zone==='fly')continue;
    for(let sign of [-1,1]){
      if(sign<0 && s>7830 && s<8200) continue;
      const x=sign*off;
      if(districtName==='finance'||districtName==='mall'||(s>14250&&s<16600)||s>19500){
        api.place(modern,s,x,sign===1?PI:0);
        glow(s,x-sign*2.75,9.56,6.8,0x95dfff,.45);
        continue;
      }
      api.place(pole,s,x);api.place(poolG,s,x,0,.047);
      glow(s,x,9.4,10.5,0xffca7b,.35);
      glow(s,x,9.42,5.6,0xfff2c2,.61);
      if((s>5600&&s<8650)||j%5===0) {
        api.place(knot,s,x,sign===1?PI:0);
        glow(s,x-sign*.6,5.95,3.3,0xff4721,.35);
      }
    }
  }
  // Roadside greenery, intentionally set back for long sight lines at the gate.
  for(let s=2;s<L;s+=10.2+rnd()*4.9){
    if(span(s,10)||district(s)==='mall'&&rnd()>.3||s>10300&&rnd()>.23)continue;
    for(const sign of [-1,1]){
      if(sign<0&&s>5850&&s<6530)continue;
      const d=R+6.4+rnd()*2.8;
      if(row(s,sign,d)) api.place(treeVariants[Math.floor(rnd()*4)],s,sign*d,rnd()*1.4);
    }
  }

  const gate=G(), S=8050, X=-64;
  // Long vermilion walls with rows of warm ground-mounted uplights.
  function masonry(w,h,withDoors) {
    return art(w,h,(c,w,h)=>{
      c.fillStyle=grad(c,h,'#641519','#b52d27','#ea4320','#8d191a');c.fillRect(0,0,w,h);
      const count=withDoors?12:4;
      for(let i=0;i<count;i++){
        const x=(i+.5)*w/count;
        bloom(c,x,h*.71,w/count*.76,h*.92,'rgba(255,143,52,.74)');
        bloom(c,x,h*.88,w/count*.32,h*.27,'rgba(255,190,79,.55)');
      }
      for(let i=0;i<6800;i++){
        c.fillStyle='rgba(64,14,2,'+(rnd()*.14)+')';c.fillRect(rnd()*w,rnd()*h,3+rnd()*6,1);
      }
      c.fillStyle=grad(c,h*.16,'#350d14ac','#80140d00');c.fillRect(0,0,w,h*.16);
      c.fillStyle='#844224';c.fillRect(0,h*.91,w,h*.09);
      c.fillStyle='#d28c51';c.fillRect(0,h*.91,w,h*.014);
      if(withDoors){
        for(const a of [-2,-1,0,1,2]){
          const x=w*(.5+a*.145),r=w*(a===0?.046:.031),y=h*(a===0?.50:.61);
          function arch(rad,col){
            c.fillStyle=col;c.beginPath();c.moveTo(x-rad,h);c.arc(x,y,rad,PI,2*PI);c.lineTo(x+rad,h);c.fill();
          }
          arch(r*1.18,'#76171a');arch(r*1.13,'#ffb459');arch(r*1.065,'#974627');arch(r,'#3e1515');
          arch(r*.91,'#1b0e14');arch(r*.83,'#541816');
          c.fillStyle='#260c08';c.fillRect(x-2,y-r*.8,4,h);
          for(let i=-4;i<=4;i++)for(let j=0;j<10;j++){
            if(i===0)continue;c.fillStyle='#cb802e';c.fillRect(x+i*r*.164,y+j*r*.34-r*.22,3,3);
          }
        }
        // Gold cloud relief panels on each side of the central opening.
        for(const sign of [-1,1]){
          const x=w*(.5+sign*.261),y=h*.20,W=w*.323,H=h*.16;
          c.fillStyle='#ab1714';c.fillRect(x-W/2,y-H/2,W,H);
          c.strokeStyle='#ef992d';c.lineWidth=2;c.strokeRect(x-W/2,y-H/2,W,H);
          c.strokeStyle='#f9bc58';c.lineWidth=3;
          for(let a=-6;a<=6;a++) {
            const ax=x+a*W/14;c.beginPath();c.moveTo(ax-18,y);c.lineTo(ax,y-10);
            c.lineTo(ax+18,y);c.lineTo(ax,y+10);c.closePath();c.stroke();
            c.fillStyle='#ffbe57';c.fillRect(ax-3,y-3,6,6);
          }
        }
      }
    });
  }
  const walltex=masonry(512,128,false);
  const sidewall=G();
  box(sidewall,0x701d19,0,2.65,0,22,5.3,2.7);
  poster(sidewall,walltex,0,2.65,1.37,22,5.3);
  box(sidewall,0x5f2b1f,0,5.36,0,22,.24,3.2);
  box(sidewall,0xffbe63,0,5.52,0,22,.094,3.23);
  box(sidewall,0xbd6e23,0,5.73,0,22,.34,2.56);
  box(sidewall,0xffce6e,0,5.96,0,22,.13,1.6);
  for(const sign of [-1,1]) for(let i=0;i<8;i++){
    const s=S+sign*(50.5+i*22);
    api.place(sidewall,s,X+3,PI/2);
    for(let k=-1;k<=1;k++)
      api.place(treeVariants[Math.floor(4*rnd())],s+k*7,X-3-rnd()*5,rnd());
  }
  // Stone terraces and an arcade with five vaulted doors.
  // The archway faces have actual openings. A recessed oak door and a deep
  // semicircular intrados are visible as the car moves past each arch.
  const portals=[-24,-12.2,0,12.2,24].map((x,i)=>({x,r:i===2?3.24:2.31,h:i===2?5.06:4.3}));
  const bricks=art(2048,384,(c,w,h)=>{
    c.fillStyle=grad(c,h,'#512127','#9a3b2c','#913127','#651b16');c.fillRect(0,0,w,h);
    for(let j=0;j<68;j++)for(let i=-1;i<130;i++){
      const x=16*i+8*(j%2),y=j*5.65;
      c.fillStyle='rgba(35,12,6,'+rnd()*.19+')';c.fillRect(x,y,15.6,5.3);
      c.fillStyle='#ebbe971c';c.fillRect(x,y,15.7,.57);
    }
    for(let i=0;i<19;i++){
      bloom(c,(i+.5)*w/19,318,142,349,'rgba(255,111,53,.54)');
      bloom(c,(i+.5)*w/19,346,67,146,'rgba(255,176,108,.55)');
    }
    c.fillStyle=grad(c,80,'#220f027e','#31120500');c.fillRect(0,0,w,80);
    for(let i=0;i<3;i++)for(let j=-1;j<52;j++){
      c.fillStyle='hsl(30,14%,'+(43+13*rnd())+'%)';c.fillRect(j*41+20*(i%2),356+i*10,40.4,9.5);
    }
    c.fillStyle='#d9c1a1';c.fillRect(0,353,w,3);
    c.save();c.scale(w/81.8,h/13.28);c.translate(40.9,13.28);
    c.globalCompositeOperation='destination-out';c.fillStyle='#000';
    for(const {x,r,h} of portals){
      c.beginPath();c.moveTo(x-r,1);c.arc(x,-h,r,PI,2*PI);c.lineTo(x+r,1);c.fill();
    }
    c.restore();
  },{alphaTest:.56});
  const oak=art(256,256,(c,w,h)=>{
    c.fillStyle=grad(c,h,'#0a0809','#251318','#4e1b18','#1a1016');c.fillRect(0,0,w,h);
    for(let i=0;i<18;i++){c.fillStyle='#190a0fc9';c.fillRect(i*14.4,0,1.1,h)}
    for(let i=0;i<11;i++)for(let j=0;j<10;j++){
      if(i===5)continue;
      c.fillStyle='#855438';c.beginPath();c.arc(18+i*22,82+j*17,2.1,0,2*PI);c.fill()
    }
  });
  box(gate,0x371820,0,6.63,-3.12,81.7,13.26,13.77);
  poster(gate,bricks,0,6.64,10.025,81.8,13.28);
  for(const {x,r,h} of portals){
    poster(gate,oak,x,(h+r)/2,4.11,2*r+.13,h+r);
    for(const i of [-1,1]){
      box(gate,0x461f1b,x+i*(r+.063),h*.5,7,.145,h,6.09);
      for(let j=0;j<9;j++){
        box(gate,j%3?0x994b35:0xae5741,x+i*(r+.194),(j+.5)*h/9,10.041,.409,h/9-.017,.09);
      }
      bar(gate,0xdaa278,[x+i*(r+.424),0,10.08],[x+i*(r+.424),h,10.08],.047,4);
    }
    const point=(a,d,z)=>[x+Math.cos(a)*d,h+Math.sin(a)*d,z];
    for(let k=0;k<28;k++){
      const t=PI*k/28,u=PI*(k+1)/28;
      face(gate,0x361b1a,[point(t,r,10.07),point(u,r,10.07),point(u,r,4.04),point(t,r,4.04)]);
      face(gate,k%2?0xac6a4e:0x995339,[point(t,r,10.07),point(t,r+.39,10.075),point(u,r+.39,10.075),point(u,r,10.07)]);
      bar(gate,0xe5b486,point(t,r+.42,10.07),point(u,r+.42,10.07),.052,4)
    }
  }
  // The gate's long red boards sit in the masonry, below the parapet.
  for(const side of [-1,1]){
    const plaque=art(1280,128,(c,w,h)=>{
      c.fillStyle='#a21a17';c.fillRect(0,0,w,h);
      c.strokeStyle='#cc5338';c.lineWidth=4;c.strokeRect(3,3,w-6,h-6);
      c.textAlign='center';c.textBaseline='middle';c.font='bold 92px "Microsoft YaHei",sans-serif';
      const t=side<0?'中华人民共和国万岁':'世界人民大团结万岁';
      for(let j=0;j<t.length;j++){
        const x=(j+.5)*(w-106)/t.length+53;
        c.fillStyle='#761410';c.fillText(t[j],x+2,73);
        c.fillStyle='#fff5d7';c.fillText(t[j],x,68);
      }
    });
    poster(gate,plaque,side*20.7,10.01,10.12,27.7,2.12);
  }
  const crest=art(192,192,(c,w,h)=>{
    c.fillStyle='#852219';c.fillRect(0,0,w,h);
    c.strokeStyle='#fdc45f';c.lineWidth=5;c.strokeRect(4,4,w-8,h-8);c.strokeRect(13,13,w-26,h-26);
    c.translate(96,96);c.lineWidth=3;
    for(let j=0;j<16;j++){c.rotate(PI/8);c.beginPath();c.ellipse(0,34,9,36,0,0,PI*2);c.stroke()}
  });
  box(gate,0x7b3b27,0,11.38,10.16,3.94,4.03,.31);
  world.gateMap=crest.map;
  if(gatePhoto)paintGateImage(gatePhoto);
  poster(gate,crest,0,11.38,10.34,3.83,3.96);
  for(const sign of [-1,1]){
    poster(gate,walltex,sign*40.88,6.64,0,20,13.28,sign*PI/2);
    for(const y of [14.19,14.69])box(gate,0xffe3b0,sign*40.95,y,0,.22,.125,20.4);
    for(let i=-8;i<=8;i++){
      box(gate,0xf5d8ac,sign*40.95,14.5,1.26*i,.21,1.19,.21);
      if(i%3===0)put(gate,orb,white,sign*40.95,15.14,1.26*i,.19,.24,.19);
    }
  }
  box(gate,0xa86c47,0,13.31,0,82.5,.42,20.6);
  box(gate,0xffdd94,0,13.57,0,83,.15,20.82);
  box(gate,0xbc8b61,0,13.76,0,82.6,.23,20.57);
  box(gate,0xffecbc,0,14.69,10.1,82,.15,.28);
  box(gate,0xedcb96,0,14.19,10.1,82,.12,.4);
  for(let i=-32;i<=32;i++){
    box(gate,0xfde9c8,i*1.28,14.5,10.12,.21,1.19,.21);
    if(i%3===0) put(gate,orb,white,i*1.28,15.14,10.12,.18,.23,.18);
  }
  const warmLamp=art(128,128,(c,w,h)=>{
    c.fillStyle=grad(c,h,'#732017','#f44516','#ff792b','#f64111','#83160c');c.fillRect(0,0,w,h);
    for(let i=0;i<16;i++){c.fillStyle='#59091174';c.fillRect(i*8,0,1,h)}
    bloom(c,55,65,48,47,'rgba(255,235,113,.58)');
  });
  const silk=art(256,104,(c,w,h)=>{
    c.fillStyle=grad(c,h,'#e5512c','#be2315','#8e1813');c.fillRect(0,0,w,h);
    for(let i=0;i<w;i++){
      c.fillStyle='rgba(255,115,67,'+(.153+.14*Math.sin(i*.081))+')';c.fillRect(i,0,1,h)
    }
  },{side:T.DoubleSide});
  const screens=art(384,384,(c,w,h)=>{
    c.fillStyle=grad(c,h,'#310b0c','#8c190e','#70120a');c.fillRect(0,0,w,h);
    for(let j=0;j<6;j++){
      const x=j*64+5;
      c.fillStyle=grad(c,h,'#421b13','#b35b24','#ffcb78','#c46b29','#74251d');c.fillRect(x,23,54,236);
      c.fillStyle='#451f19';
      for(let i=1;i<=4;i++) c.fillRect(x+i*11-2,22,3,238);
      for(let i=1;i<=17;i++) c.fillRect(x,22+i*13,54,4);
      c.fillRect(x,120,54,8);
      c.strokeStyle='#d96013';c.lineWidth=3;c.strokeRect(x+2,280,48,76);
    }
    c.fillStyle='#ffc34b';c.fillRect(0,267,w,4);c.fillRect(0,366,w,4);
  });
  const paint=art(512,96,(c,w,h)=>{
    c.fillStyle='#135451';c.fillRect(0,0,w,h);c.strokeStyle='#f3b14b';c.lineWidth=6;c.strokeRect(0,2,w,h-4);
    c.lineWidth=3;
    for(let i=0;i<=12;i++) {
      const x=i*w/12;c.beginPath();c.moveTo(x-21,48);c.lineTo(x,19);c.lineTo(x+21,48);c.lineTo(x,77);c.closePath();
      c.fillStyle='#1d3955';c.fill();c.stroke();c.fillStyle='#f5c55f';c.fillRect(x-4,42,8,12);
    }
  });
  function hall(width,y,h,d,bays){
    box(gate,0x581b12,0,y+h/2,0,width,h,d);
    for(const sign of [-1,1]){
      for(let j=-1;j<=1;j++){
        poster(gate,screens,sign*(width/2+.041),y+h*.45,j*d/3,d/3-.28,h*.86,sign*PI/2);
        poster(gate,paint,sign*(width/2+.052),y+h*.924,j*d/3,d/3,h*.155,sign*PI/2);
      }
      for(let j=0;j<=3;j++){
        const x=sign*(width/2+.37), z=(j/3-.5)*d;
        pipe(gate,redwood,x,y+h/2,z,.31,.38,h);
        box(gate,0x9d441a,x,y+h-.47,z,1.37,.25,1.85);
        box(gate,0xebac39,x,y+h-.26,z,1.65,.27,1.1);
        box(gate,0x4b764d,x,y+h-.11,z,2.3,.15,1.58);
      }
    }
    for(let i=0;i<bays;i++){
      const x=-width/2+width*(i+.5)/bays;
      poster(gate,screens,x,y+h*.45,d/2+.045,width/bays-.48,h*.86);
      poster(gate,paint,x,y+h*.924,d/2+.052,width/bays,h*.155);
    }
    for(let i=0;i<=bays;i++){
      const x=-width/2+width*i/bays,z=d/2+.35;
      pipe(gate,redwood,x,y+h/2,z,.31,.38,h);
      for(const v of [.26,h-.92,h-.46]){
        pipe(gate,0xffbc49,x,y+v,z,.39,.39,.124);
      }
      box(gate,0x9d441a,x,y+h-.43,z,1.85,.25,1.37);
      box(gate,0xebac39,x,y+h-.22,z,1.1,.27,1.65);
      if(y<19&&i!==0&&i!==bays){
        const yy=y+h-.97;
        bar(gate,0xbaa569,[x,yy,z+.64],[x,yy-.7,z+.64],.038);
        put(gate,pearl,warmLamp,x,yy-1.21,z+.64,.58,.8,.58);
        for(const dy of [-.55,-1.9])pipe(gate,0xffd467,x,yy+dy,z+.64,.27,.27,.16);
        bar(gate,0xe8af42,[x,yy-1.96,z+.64],[x,yy-2.5,z+.64],.083);
      }
    }
  }
  hall(61,13.91,7.66,15.3,11);hall(56,24.9,4.83,13.7,11);
  const tiles=art(1024,192,(c,w,h)=>{
    c.fillStyle=grad(c,h,'#ecb04e','#834325','#cc8136','#eaa84f','#ffc579');c.fillRect(0,0,w,h);
    for(let i=0;i<w;i+=6){
      c.fillStyle='#813006a1';c.fillRect(i,0,2,h);
      c.fillStyle='#fff2a7ac';c.fillRect(i+2,0,1,h);
    }
    for(let i=0;i<h;i+=9){c.fillStyle='#72320555';c.fillRect(0,i,w,1);}
    c.fillStyle='#fff3af';c.fillRect(0,h-6,w,5);
  },{side:T.DoubleSide});
  function roof(width,depth,y,h,ridge){
    // Concave hip roof with corner lifts, luminous tile ridges and deep fascia.
    const W=width/2,D=depth/2;
    const top=(t,v,zsign)=>[t*(ridge+(W-ridge)*v),y+h*Math.pow(1-v,1.82)+1.9*Math.pow(Math.abs(t),6)*v*v,zsign*D*v];
    const n=42,m=9;
    for(const sign of [-1,1]){
      for(let i=0;i<n;i++){
        const a=i*2/n-1,b=a+2/n;
        for(let j=0;j<m;j++){
          const v=j/m,t=(j+1)/m;
          face(gate,tiles,[top(a,t,sign),top(b,t,sign),top(b,v,sign),top(a,v,sign)],
              [i/n,1-t,(i+1)/n,1-t,(i+1)/n,1-v,i/n,1-v]);
        }
        const u=top(a,1,sign),v=top(b,1,sign);
        bar(gate,0xffec96,u,v,.115);u[1]-=.32;v[1]-=.32;bar(gate,0xbd4b13,u,v,.236);
        u[1]-=.28;v[1]-=.28;bar(gate,0xffb53d,u,v,.073);
      }
      for(let j=0;j<m;j++){
        const v=j/m,t=(j+1)/m;
        const a=top(sign,t,1),b=top(sign,t,-1),c=top(sign,v,-1),d=top(sign,v,1);
        face(gate,tiles,[a,b,c,d],[.5-t*.21,1-t,.5+t*.21,1-t,.5+v*.21,1-v,.5-v*.21,1-v]);
        bar(gate,gilt,a,d,.173);bar(gate,gilt,b,c,.173);
        if(j>=3) put(gate,orb,gilt,a[0],a[1]+.21,a[2],.19,.38,.19);
      }
      bar(gate,0xffbc4b,top(sign,1,1),top(sign,1,-1),.13);
    }
    box(gate,0x44231d,0,y-.14,0,width*.93,.27,depth*.94);
    for(const side of [-1,1]){
      for(let j=0;j<=12;j++){
        const z=depth*(j/12-.5)*.86;
        box(gate,0x99643c,side*width*.448,y-.52+.33*Math.pow(Math.abs(j/6-1),2),z,width*.075,.21,.46);
      }
    }
    // Recessed green-and-gold bracket sets under the paired tiled eaves.
    for(let i=-18;i<=18;i++){
      const x=i*width/40,offset=Math.pow(Math.abs(i/20),6);
      for(let j=0;j<3;j++){
        const z=depth*.395+.27*j;
        box(gate,[0x123d40,0x286359,0x213f48][j],x,y-1.1+.24*j+offset,z,1.04+.23*j,.21,.61);
        box(gate,0xd6a963,x,y-1+.24*j+offset,z+.31,.18+.13*j,.086,.073);
      }
    }
    for(let j=-43;j<=43;j++){
      const x=j*width/94,ym=y-.33+Math.pow(Math.abs(j)/43,7)*.19;
      box(gate,0x8b4422,x,ym,depth*.43,width/175,.15,depth*.133);
      box(gate,0xffc34a,x,ym-.07,depth*.493,width/180,.12,.19);
    }
    for(let j=-12;j<=12;j++) for(const sign of [-1,1]){
      const z=j*depth/26;
      box(gate,0x8b4422,sign*width*.437,y-.34,z,width*.077,.18,.39);
      box(gate,0xffcf66,sign*width*.477,y-.33,z,.13,.17,.34);
    }
    box(gate,0xffba34,0,y+h+.17,0,ridge*2+.74,.56,.72);
    box(gate,0xffe386,0,y+h+.48,0,ridge*2+1,.13,.84);
    for(const sign of [-1,1]){
      const x=sign*ridge;
      put(gate,pearl,0xffaa2a,x,y+h+.67,0,.55,.89,.43);
      bar(gate,gilt,[x,y+h+1,0],[x+sign*.6,y+h+1.8,0],.16);
    }
  }
  roof(72,23,21.56,3.73,23.5);roof(67,21,29.69,6.38,20.3);
  // Stone watches, flagstaffs, and shallow ceremonial stairway.
  // Golden Water bridges span the moat. Distinct stone courses and balusters
  // are silhouetted against the dark, lightly rippled water.
  const poolWater=art(1024,128,(c,w,h)=>{
    c.fillStyle=grad(c,h,'#131828','#1c2530','#1e283d');c.fillRect(0,0,w,h);
    for(let i=0;i<5200;i++){
      const x=rnd()*w,y=rnd()*h;
      c.fillStyle=Math.abs(Math.sin(x/22))<.28?'rgba(255,178,101,.45)':'rgba(105,140,165,.28)';
      c.fillRect(x,y,rnd()*16+.6,rnd()*1.25+.3)
    }
  },{side:T.DoubleSide});
  poster(gate,poolWater,0,.024,27,190,13).rotation.x=-PI/2;
  box(gate,0x77604e,0,.11,20.5,190,.31,.42);
  box(gate,0x75675a,0,.11,33.5,190,.31,.42);
  for(const x of [-37,-24,-12.2,0,12.2,24,37]){
    const w=x===0?8.8:5.72;
    for(let k=0;k<9;k++){
      const z=15+k*3,yy=.76*Math.sin(PI*k/8);
      box(gate,0x928273,x,yy-.22,z,w,.58,3.08);
      for(const side of [-1,1]){
        const q=x+side*w*.5;
        box(gate,marble,q,yy+.58,z,.24,1.33,.24);
        put(gate,orb,0xe1d1bc,q,yy+1.37,z,.16,.235,.16);
        if(k<8)for(const h of [.19,.91])bar(gate,0xdac8ae,[q,yy+h,z],[q,.76*Math.sin(PI*(k+1)/8)+h,z+3],.091,4)
      }
    }
  }
  for(const sign of [-1,1]){
    const x=sign*35.65,z=14.6;
    pipe(gate,0xccb28d,x,.28,z,1.47,1.82,.56);
    pipe(gate,0xe3d0a8,x,1.1,z,.73,1.32,1.08);
    pipe(gate,marble,x,6.8,z,.46,.68,10.42,12);
    for(let k=0;k<30;k++){
      const t=k*.56,u=(k+1)*.56,y=2.2+.265*k,r=.68-k*.005;
      bar(gate,0xb59978,[x+r*Math.cos(t),y,z+r*Math.sin(t)],[x+r*Math.cos(u),y+.265,z+r*Math.sin(u)],.065,4)
    }
    for(let j=0;j<7;j++) pipe(gate,0xffedbb,x,2.6+j*1.39,z,.737-j*.032,.73-j*.032,.11);
    box(gate,0xfce3b5,x,10.8,z,3.91,.82,.38);
    for(const s1 of [-1,1])put(gate,pearl,0xfddca3,x+s1*1.8,10.86,z,.64,.51,.27);
    pipe(gate,0xf9dfb4,x,12.38,z,1.05,.68,.56);
    put(gate,pearl,0xdcb787,x,13,z,.53,.87,.61);
    for(let j=0;j<5;j++){
      const X1=sign*(22+j*3.7);
      pipe(gate,0xffdf94,X1,16.2,9.23,.038,.049,4.4,5,true);
      const u=18.42-.05*j;
      const phase=rnd()*4;
      for(let k=0;k<8;k++){
        const cloth=(t,down)=>[X1+2.19*t,u-1.12*down-.18*t+.09*Math.sin(6*t+phase),9.23+t*.24*Math.sin(t*9+phase)];
        const a=k/8,b=(k+1)/8;
        face(gate,silk,[cloth(a,1),cloth(b,1),cloth(b,0),cloth(a,0)],[a,0,b,0,b,1,a,1]);
      }
    }
  }
  const apron=art(1024,256,(c,w,h)=>{
    c.fillStyle=grad(c,h,'#221d28','#79523c','#453941','#2a2c38');c.fillRect(0,0,w,h);
    for(let j=0;j<34;j++)for(let i=-1;i<80;i++){
      const x=i*13+6*(j%2);
      c.fillStyle='rgba(22,19,20,'+(.09+.19*rnd())+')';c.fillRect(x,j*7.6,12.3,7);
    }
    for(let k=0;k<15;k++)bloom(c,(k+.5)*w/15,51,68,72,'#e89a5028');
  },{side:T.DoubleSide});
  poster(gate,apron,0,.009,28.4,182,37.3).rotation.x=-PI/2;
  for(const j of [-1,1]){
    for(let i=0;i<11;i++){
      const a=j*(8.28+i*2.73);
      box(gate,0x543b34,a,.23,11.02,1.38,.34,1.35);
      box(gate,0xffcf92,a,.42,11.02,.93,.066,.61);
    }
  }
  api.place(gate,S,X,PI/2);
  for(let i=-4;i<=4;i++)glow(S+i*5.55,X+9.5,19.4,4.1,0xff5521,.57);
  for(let i=-6;i<=6;i++)glow(S+i*6,X+10.28,1.28,6.6,0xff993a,.28);

  // Building glass is shaded per façade. Clusters of warm and cool offices
  // appear on the same floor, with dark bands for mechanical levels.
  function glass(cols,rows,family) {
    const tones=[
      ['#172944','#0b1222','#24344c','#baa679','#fdde99','#abc3ca'],
      ['#142444','#0e1928','#33476a','#97afce','#d2f0fe','#ffd493'],
      ['#261d2b','#151527','#42313b','#c98946','#fcd692','#ffefcb'],
      ['#152447','#0c1724','#23405f','#5d94af','#b9efff','#f2c280']
    ][family];
    const W=cols*14,H=rows*21;
    return art(W,H,(c,w,h)=>{
      c.fillStyle=grad(c,h,tones[2],tones[1],tones[0]);c.fillRect(0,0,w,h);
      for(let x=0;x<cols;x++){
        c.fillStyle='rgba(95,130,170,'+(rnd()*.12)+')';c.fillRect(x*14,0,13,h);
        c.fillStyle='#0007147a';c.fillRect(x*14,0,2,h);
      }
      for(let y=0;y<rows;y++){
        const solid=rnd()>.932,occupied=rnd()*.69+.05,yy=y*21;
        let lit=false,col=tones[3];
        c.fillStyle='#00041480';c.fillRect(0,yy+17,w,4);
        c.fillStyle='#a2d5ff18';c.fillRect(0,yy,w,2);
        for(let x=0;x<cols;x++){
          const xx=x*14;
          if(x===0||rnd()>.64){
            lit=!solid&&rnd()<occupied;
            col=tones[rnd()<.2?5:rnd()<.46?4:3];
          }
          if(!lit)continue;
          const h0=rnd()<.18?7:14;
          c.globalAlpha=.3+rnd()*.64;c.fillStyle=col;c.fillRect(xx+2,yy+2,11,h0);
          c.fillStyle='#ffffff';c.globalAlpha*=.72;c.fillRect(xx+2,yy+2,11,2);
          c.fillStyle='#151220';c.globalAlpha=.3;c.fillRect(xx+2,yy+h0-2,11,4);
          c.globalAlpha=1;
        }
      }
      c.fillStyle=grad(c,h,'#20243910','#17233900','#11193646','#09101ba9');c.fillRect(0,0,w,h);
      if(family===3)for(let i=0;i<cols;i+=4){
        c.fillStyle='#8cbdd258';c.fillRect(i*14,0,2,h);
      }
      if(family===2)for(let i=0;i<cols;i+=6) {
        c.fillStyle='#d09f7130';c.fillRect(i*14,0,8,h);
      }
    });
  }
  const office=[glass(19,13,0),glass(17,10,2),glass(15,9,1),glass(18,14,3)];
  const glassTower=[glass(24,31,0),glass(22,33,1),glass(23,22,2),glass(20,36,3)];
  function block(g,x,y,z,w,h,d,front,side=front){
    poster(g,front,x,y+h/2,z+d/2,w,h);
    poster(g,front,x,y+h/2,z-d/2,w,h,PI);
    poster(g,side,x+w/2,y+h/2,z,d,h,PI/2);
    poster(g,side,x-w/2,y+h/2,z,d,h,-PI/2);
    poster(g,0x263144,x,y+h,z,w,d).rotation.x=-PI/2;
  }
  // Lit porticos and carved stone stairs on the opposite side of the avenue.
  const limestone=art(768,256,(c,w,h)=>{
    c.fillStyle=grad(c,h,'#7e4324','#f1b063','#d69758','#644634');c.fillRect(0,0,w,h);
    for(let i=0;i<16;i++){
      const x=i*48;
      bloom(c,x+22,h*.88,31,184,'#ffda82cb');
      c.fillStyle='#683824';c.fillRect(x+8,23,33,191);
      c.fillStyle=grad(c,h,'#392a24','#ffc578','#613521');c.fillRect(x+11,30,27,177);
      c.fillStyle='#563320';
      for(let j=0;j<9;j++)c.fillRect(x+10,30+j*20,28,4);
      c.fillRect(x+22,23,5,182);
      c.fillStyle='#ffd591';c.fillRect(x+6,20,37,5);
      c.fillRect(x+6,211,37,5);
    }
  });
  function museum(w,h){
    const g=G();
    block(g,0,1,0,w,h-1,22,limestone);
    for(let i=0;i<5;i++)box(g,0xb29a75,0,.12+i*.25,0,w+3-i*.42,.25,39-1.5*i);
    for(const side of [-1,1]){
      block(g,side*w*.409,1,4,w*.195,h+1.35,21.5,limestone);
      for(let i=0;i<3;i++)
        box(g,[0xffe393,0xb67c48,0xffefbf][i],side*w*.409,h+1+i*.53,4,w*.21,.27,22.4);
    }
    const bays=Math.round(w*.16);
    for(let i=0;i<=bays;i++){
      const x=w*.59*(i/bays-.5);
      pipe(g,marble,x,h*.49,15,.56,.71,h*.84,12,true);
      pipe(g,0xffdf98,x,1.9,15,.85,1,1);
      pipe(g,0xffdb8a,x,h*.89,15,1,.69,1.06);
      bar(g,0xffecbb,[x-.14,2,15.7],[x-.14,h*.86,15.53],.11,4);
      if(i%5===2)box(g,0xb32113,x+1.68,h*.67,14,.98,h*.46,.1);
    }
    box(g,0xe9ae73,0,h*.96,12,w*.64,h*.145,9.6);
    for(let i=0;i<3;i++)
      box(g,[0xffd173,0xb77132,0xffe9a1][i],0,h*1.035+i*.37,2,w*.66,.26,30.7);
    return g;
  }
  api.place(museum(151,31),7910,117,PI);
  api.place(museum(176,28),8196,119,0);
  const monument=G();
  for(let i=0;i<6;i++)box(monument,0xbd9974,0,.17+i*.35,0,26-i*2,.35,21-i*1.6);
  box(monument,0xd9aa72,0,4.2,0,13,4.4,10);
  box(monument,0xffdc8d,0,6.62,0,14,.45,10.65);
  const obelisk=pipe(monument,0xf2ce95,0,18.2,0,4.15,5.16,22.7,4);obelisk.rotation.y=PI*.25;
  box(monument,0x926040,0,29.86,0,6.55,.82,6.55);
  for(let i=0;i<3;i++)box(monument,i===1?0xd69350:0xffdf98,0,30.54+i*.45,0,7.3-i*.76,.48,7.3-i*.76);
  api.place(monument,8050,159,-PI/2);
  // Plaza perimeter in low light, with the view to the center left open.
  const rail=G();
  for(let j=0;j<6;j++)box(rail,0xc0a482,-5+j*2,.54,0,.19,1.09,.21);
  for(const y of [.33,.87])box(rail,0xf8cf91,0,y,0,12,.085,.12);
  for(let j=-25;j<=25;j++){
    const s=S+j*12;
    if(Math.abs(s-S)>50)api.place(rail,s,-16.9,PI/2);
    if(Math.abs(s-S)>32)api.place(rail,s,19.3,-PI/2);
  }
  for(const dir of [-1,1])for(let j=0;j<15;j++){
    const s=S+dir*(110+j*11);
    for(const d of [-31,38,53])api.place(treeVariants[Math.floor(rnd()*4)],s,d,1.7*rnd());
  }
  // Small, illuminated bus shelters and blue bilingual street-name plates.
  const transit=art(768,320,(c,w,h)=>{
    c.fillStyle=grad(c,h,'#c1e0e8','#e7e3c9','#9ebcc2');c.fillRect(0,0,w,h);
    c.fillStyle='#173f59';c.fillRect(0,0,w,59);
    c.fillStyle='#efffff';c.font='bold 36px "Microsoft YaHei",sans-serif';
    c.fillText('北京公交',19,42);c.font='bold 24px Arial';c.fillText('BEIJING',184,42);
    c.font='bold 21px Arial';c.fillText('BUS',700,40);
    const colors=['#b83b2c','#246193','#11847c','#ae4320'];
    for(let j=0;j<4;j++){
      const y=85+j*59;c.fillStyle=colors[j];c.fillRect(16,y-10,76,39);
      c.fillRect(101,y+4,648,4);c.fillStyle='#fbefd9';c.font='bold 30px Arial';
      c.fillText(['  1',' 52',' 99','120'][j],24,y+20);
      for(let i=0;i<23;i++){
        const x=105+i*29;
        c.fillStyle='#163c50';c.fillRect(x-3,y,7,13);c.fillRect(x-6,y+18,12,3);
        c.fillStyle='#e6f5e8';c.fillRect(x-1,y+2,3,9);
      }
    }
  });
  const shelter=G();
  for(const x of [-4.5,-1,2.7,4.5]){
    box(shelter,0x617181,x,1.76,-.71,.11,3.52,.13);
    box(shelter,0x3f4f58,x,3.44,0,.14,.14,2);
  }
  box(shelter,0x334553,0,3.56,0,9.77,.19,2.47);
  box(shelter,0xcbdfe5,0,3.48,1.21,9.68,.076,.11);
  box(shelter,0x192f3c,-.96,1.82,-.64,7.14,2.45,.16);
  poster(shelter,transit,-.96,1.82,-.53,6.94,2.27);
  box(shelter,0x544338,.12,.51,0,6.4,.12,.65);
  for(const x of [-2.61,2.83])box(shelter,0x425664,x,.22,0,.165,.44,.5);
  for(const s of [1100,1970,2600,3380,4180,5030,5710,6725,7460,8780,9300,9990,10820,12650,13450,15180,16400,18300,20520]){
    const sign=s%3===0?1:-1;
    api.place(shelter,s,sign*(R+4.51),-sign*PI/2);
    glow(s,sign*(R+3.81),2.5,5.6,0x85ddff,.18);
  }
  // A skyline of curtain walls. The foreground has restrained cornice
  // lighting, while the more distant financial district has cooler glass.
  function highrise(w,h,d,k,tall){
    const b=G(), tint=[0xffc884,0xc9eeff,0xffd07c,0x81bcf6][k];
    const textures=tall?glassTower:office;
    block(b,0,0,0,w,h,d,textures[k],textures[(k+3)%4]);
    if(tall){
      const crown=rnd()*h*.125+2;
      box(b,0x1a2131,0,h+crown*.5,0,w*.84,crown,d*.86);
      box(b,tint,0,h+crown,0,w*.85,.19,d*.87);
      if(rnd()>.52){
        box(b,0x39485b,w*.24,h+crown+3,0,.24,6,.24);
        put(b,orb,0xff4935,w*.24,h+crown+6.1,0,.26,.22,.26);
      }
      if(k!==0)for(const x of [-w*.5,w*.5])for(const z of [-d*.5,d*.5]){
        box(b,k===2?0xa77852:0x6696b0,x,h*.5,z,.18,h,.18);
      }
      if(k===1)for(const i of [.18,.55,.92])
        box(b,0x79aacc,0,h*i,0,w+.28,.17,d+.28);
    } else {
      box(b,0x2f3032,0,h+.67,0,w*.95,1.51,d*.93);
      box(b,0x1b2433,0,3,0,w+1.12,6,d+1.12);
      box(b,0xdd9952,0,5.6,0,w+1.22,.18,d+1.22);
      block(b,0,.54,0,w+1.21,4.55,d+1.21,office[1]);
      if(k!==3)for(let i=-2;i<=2;i++){
        box(b,0x4b4b4e,i*w*.21,h*.5,d*.5+.22,.6,h,.62);
        box(b,0x886646,i*w*.21,h*.5,d*.5+.53,.23,h,.09);
      }
    }
    box(b,tint,0,h-.052,0,w+.26,.218,d+.26);
    return b;
  }
  const low=[],high=[];
  for(let j=0;j<12;j++){
    const w=26+rnd()*13,h=15+rnd()*31,d=15+rnd()*11;
    low.push(highrise(w,h,d,j%4,false));
    high.push(highrise(24+rnd()*13,50+rnd()*91,25+rnd()*12,j%4,true));
  }
  for(const sign of [-1,1]){
    for(let row=0;row<2;row++){
      for(let s=(row?234:256)+rnd()*25;s<L-90;s+=47+rnd()*22){
        if(span(s,56)||district(s)==='old'||s>10300&&row===0)continue;
        if(sign>0&&s>14500&&s<15650||sign<0&&s>8550&&s<9350)continue;
        if(district(s)==='hotel'&&row===0||s>10300&&s<14500&&rnd()<.57)continue;
        const d=sign*(s>10300?144+rnd()*24:93+row*48+rnd()*12);
        if(!api.clear(s,d,47))continue;
        api.place(high[Math.floor(rnd()*high.length)],s,d,-sign*PI/2+rnd()*.4);
      }
    }
  }
  // China Zun, with flared crown and a gently tapered waisted section.
  const zun=G(), height=191;
  const zGlass=glass(30,53,3), edge=0xb4d7ff;
  const radius=t=>14.6+Math.pow((t-.58)*1.6,2)*8.5+Math.pow(t,7)*2.8;
  function corner(t,i) {
    const r=radius(t),u=.67*r;
    const [x,z]=[[-u,r],[u,r],[r,u],[r,-u],[u,-r],[-u,-r],[-r,-u],[-r,u]][i%8];
    return [x,height*t,z];
  }
  for(let i=0;i<8;i++){
    for(let j=0;j<18;j++){
      const a=j/18,b=(j+1)/18;
      const p=corner(a,i),q=corner(a,i+1),r=corner(b,i+1),v=corner(b,i);
      const u=i%2?.32:1;
      face(zun,zGlass,[p,q,r,v],[0,a,u,a,u,b,0,b]);bar(zun,edge,p,v,.112,4);
      if(j===17||j===16)bar(zun,0xa5d4ff,p,q,.27,4);
      if(j===17)bar(zun,0xfff3d0,v,r,.48,4);
    }
  }
  // Angular continuous loop inspired by the CCTV headquarters.
  const tv=G(), steelGlass=glass(19,31,0);
  function part(x,y,X1,Y1,w,d){
    const va=[[x-w/2,y,d],[x+w/2,y,d],[X1+w/2,Y1,d],[X1-w/2,Y1,d]];
    face(tv,steelGlass,va);
    const vb=va.map(([a,b,c])=>[a,b,-c]);
    face(tv,steelGlass,[vb[1],vb[0],vb[3],vb[2]]);
    for(let j=0;j<4;j++){
      const k=(j+1)%4;
      face(tv,steelGlass,[va[j],vb[j],vb[k],va[k]]);
      bar(tv,0x8d99a4,va[j],va[k],.154,4);
    }
    for(let j=0;j<7;j++){
      const t=j/7,v=(j+1)/7;
      const a=x*(1-t)+X1*t,b=x*(1-v)+X1*v,ya=y+(Y1-y)*t,yb=y+(Y1-y)*v;
      for(const sign of [-1,1])
        bar(tv,0x597080,[a+sign*w/2,ya,d+.067],[b-sign*w/2,yb,d+.067],.15,4);
    }
  }
  part(-31,0,-16,99,20,11);part(30,0,16,117,21,11);part(-16,99,16,117,20,11.01);
  box(tv,0x242c3c,0,7,0,71,14,24);
  const black=0x10192a,iron=0x364963,silver=0x98b3cb,ice=0x8cecff,ember=0xff944a;
  // Concrete ramps at the three ring-road junctions. Their decks curve in
  // plan and rise over the carriageway. Paired edge strips pick out the grade.
  const girders=art(512,144,(c,w,h)=>{
    c.fillStyle=grad(c,h,'#495978','#7b8894','#586278','#28374f','#121f34');c.fillRect(0,0,w,h);
    for(let x=0;x<512;x+=32){
      c.fillStyle='#17233b';c.fillRect(x,0,2,h);
      c.fillStyle='#9badc8';c.fillRect(x+2,2,1,h);
    }
    c.fillStyle='#b9d7e8';c.fillRect(0,8,w,6);
    c.fillStyle='#1e3654';c.fillRect(0,43,w,6);
  },{side:T.DoubleSide});
  function flyover(s,angle,H,sweep,color,grade){
    const g=G(),deck=6.7,F=(i,z,y)=>[i*11,H+y+grade*i,sweep*i*i+z];
    for(let i=-7;i<7;i++){
      const slab=(u,v,b,h,c)=>face(g,c,[F(i,u,b),F(i+1,u,b),F(i+1,v,h),F(i,v,h)]);
      slab(-deck,deck,1.65,1.65,iron);slab(deck,-deck,0,0,black);
      for(const d of [-1,1]){
        slab(deck*d,deck*d,0,1.65,girders);
        bar(g,color,F(i,deck*d,.34),F(i+1,deck*d,.34),.11,4);
        bar(g,silver,F(i,deck*d,2.28),F(i+1,deck*d,2.28),.087,4);
        box(g,iron,...F(i,deck*d,1.82),.14,.95,.14);
        bar(g,0x3e4d68,F(i,deck*d*.72,-.24),F(i+1,deck*d*.72,-.24),.375,4);
      }
      if(Math.abs(i)<=1)box(g,0xffefbe,...F(i+.5,0,-.21),.32,.17,7.55);
      if(Math.abs(i)===2||Math.abs(i)===5){
        const x=i*11,z=sweep*i*i,height=H+grade*i;
        for(const d of [-1,1]){
          box(g,0x455367,x,height*.45,z+d*3.8,1.9,height*.94,2.1);
          box(g,0x7893a2,x,height*.45,z+d*3.8+1.06,1.76,height*.9,.06);
          bar(g,0x4e6070,[x,height-3.48,z+d*3.8],[x,height-.6,z+d*5.66],.79,5);
        }
        box(g,0x546379,x,height-.57,z,3.59,1.3,13.38);
      }
      if(i%3===0){
        box(g,iron,...F(i,-deck+.3,5),.138,7,.14);
        box(g,silver,...F(i,-deck+1.16,8.5),.162,.14,1.98);
        box(g,white,...F(i,-deck+2.68,8.5),.39,.15,1.12);
      }
    }
    api.place(g,s,0,angle);
    for(let j=-2;j<=2;j++){
      const u=j*11,v=sweep*j*j+deck;
      glow(s+u*Math.sin(angle)-v*Math.cos(angle),u*Math.cos(angle)+v*Math.sin(angle),H+j*grade+.31,5.4,color,.28);
    }
  }
  flyover(353,.14,8.6,.63,ice,.14);
  flyover(462,-.41,13.7,-.45,0xffcc82,-.35);
  flyover(547,.24,8.2,-.46,ice,.12);
  flyover(14175,-.28,11.4,.5,0xffb161,-.34);
  flyover(14300,.09,8.24,.22,white,.14);
  flyover(14427,.46,14.4,.34,0xfbb570,.35);
  flyover(21577,.39,10.8,-.5,ice,-.1);
  flyover(21712,-.35,8.5,.4,0x64a7ff,.24);
  flyover(21835,.35,14.65,-.46,ice,-.48);
  flyover(22098,-.3,11.3,.41,0xffb854,-.4);
  flyover(22215,.02,8.56,.19,0xffc56c,.06);
  for(const [a,b] of [[282,615],[14085,14503],[21430,22330]]){
    for(let s=a;s<=b;s+=10){
      const g=G();
      for(let side of [-1,1]){
        box(g,0x53627a,side*(R+1),.56,0,.92,1.12,10.5);
        box(g,0xb1ccdd,side*(R+1),1.14,0,.99,.12,10.53);
        box(g,0xffae42,side*(R+.48),.91,0,.087,.16,2.71);
        if((s-a)%30===0){box(g,iron,side*(R+2),4.2,0,.173,8.5,.16);box(g,white,side*(R+2),8.55,0,.61,.25,.64)}
      }
      api.place(g,s,0);
    }
  }
  for(const [a,b] of [[268,640],[14070,14535],[21400,22360]]){
    for(let s=a;s<b;s+=12)for(const sign of [-1,1]){
      api.place(treeVariants[Math.floor(rnd()*4)],s,sign*(42+rnd()*6),rnd());
      api.place(treeVariants[Math.floor(rnd()*4)],s+3,sign*(73+rnd()*6),rnd());
    }
    for(let s=a;s<b;s+=68)for(const sign of [-1,1]){
      if(api.clear(s,sign*107,76))api.place(high[Math.floor(rnd()*high.length)],s,sign*107,sign*.2);
    }
  }
  // Financial Street and Xidan. A stepped skyline, separate street-level
  // arcades, copper cornices, recessed entries, and a few large lit façades.
  const signArt=art(1024,1024,(c,w,h)=>{
    c.fillStyle='#151e2b';c.fillRect(0,0,w,h);
    const names=['金融街','复兴门','西单商场','西单文化广场','北京图书大厦','北京电报大楼','北京饭店','长安大厦'];
    for(let i=0;i<8;i++){
      const y=i*128;
      c.fillStyle=i===2?'#891e23':i===4?'#254746':'#171c29';c.fillRect(0,y,w,128);
      c.textAlign='center';c.font='bold 86px "Microsoft YaHei",sans-serif';c.fillStyle=i<2||i===6?'#ffdb8f':'#f9f6de';
      c.fillText(Array.from(names[i]).join('   '),w/2,y+97,910);
    }
  },{side:T.DoubleSide});
  function lettering(g,n,x,y,z,w,h){
    const uv=plane.clone();uv.scale(w,h,1);
    const v=uv.attributes.uv;
    for(let i=0;i<v.count;i++)v.setY(i,(7-n+v.getY(i))/8);
    put(g,uv,signArt,x,y,z)
  }
  const lightbox=art(1024,1024,(c,w,h)=>{
    for(let j=0;j<4;j++){
      const y=j*256;
      c.fillStyle=['#30224c','#162e58','#752937','#193745'][j];c.fillRect(0,y,w,256);
      for(let i=0;i<36;i++){
        c.strokeStyle=['#cb68be','#58dff6','#ffb881','#cfe98d'][j];c.lineWidth=2;
        c.beginPath();c.moveTo(0,y+29+i*5);c.bezierCurveTo(347,y+265-i*3,611,y+i*2,1024,y+186-i*4);c.stroke()
      }
      for(let i=0;i<256;i+=4){c.fillStyle='#02132638';c.fillRect(0,y+i,w,1)}
    }
  },{side:T.DoubleSide});
  function frontage(k,w,d,h,kind,label){
    const b=G(),retail=kind==='mall',officeBlock=kind==='finance',tint=retail?[0xff9bca,0x5aeaff,0xff934e,0xc3e772][k]:officeBlock?0x9ad7f2:0xffcb81;
    if(kind==='old'){
      block(b,0,.35,0,w,h,d,limestone,office[1]);
      box(b,0x724630,0,h-.1,0,w+1.6,1.05,d+1.75);
      box(b,gilt,0,h+.62,0,w+1.96,.19,d+2.04);
      box(b,bronze,0,h+1.36,0,w*.84,1.39,d*.87);
      for(let i=-3;i<=3;i++)box(b,0xb48757,i*.14*w,h*.48,d/2+.29,.56,h-.5,.72);
    }else{
      block(b,0,0,0,w,h,d,office[k],office[(k+1)%4]);
      block(b,0,.38,d*.12,w+.69,h*.33,d,retail?office[2]:office[3]);
      if(officeBlock){
        const X=w*(k%2?.15:-.18),high=h*(1.41+k*.16);
        block(b,X,0,-1.7,w*.58,high,d*.95,glassTower[(k+1)%4],glassTower[k]);
        box(b,0x2e3748,X,high+1,0,w*.61,2,d*.94);
        for(let side of [-1,1])box(b,tint,X+side*w*.288,high*.53,d*.473-1.6,.16,high*.94,.19);
        box(b,tint,X,high+2,0,w*.62,.24,d*.96);
      }
      if(retail&&Math.floor(w)%4===0){
        const panel=plane.clone(),v=panel.attributes.uv;
        for(let i=0;i<4;i++)v.setY(i,(3-k+v.getY(i))*.25);
        put(b,panel,lightbox,w*(k%2?.11:-.11),h*.58,d*.5+.25,w*.69,h*.327);
        for(const u of [.371,.792])box(b,tint,0,h*u,d*.5+.3,w*1.01,.162,.29);
      }
      if(retail&&Math.floor(w)%4!==0){
        const side=k%2?-1:1,ww=w*(.32+.05*k);
        block(b,side*w*.22,1,3.4,ww,h+2.7,d,office[(k+1)%4],office[(k+2)%4]);
        if(k===1||k===3)for(let i=-2;i<=2;i++){
          box(b,silver,side*w*.22+i*ww*.21,h*.53,d*.5+3.61,.47,h*.96,.55);
        }else{
          for(let i=1;i<=4;i++)box(b,tint,side*w*.22,h*.215*i,d*.5+3.61,ww,.09,.64);
        }
      }
      for(const y of [h,h*.34])box(b,tint,0,y,0,w+.97,.13,d*1.25);
    }
    const faceZ=(kind==='old'?.5:.62)*d;
    box(b,iron,0,4.31,faceZ+1.1,w*.66,.43,3.75);
    box(b,tint,0,4.19,faceZ+3,w*.66,.092,.14);
    for(let i=-2;i<=2;i++)box(b,steel,i*w*.15,2.09,faceZ+2.46,.32,4.25,.39);
    if(label>=0)lettering(b,label,0,h*.32+.83,faceZ+.56,Math.min(w*.83,31),3.72);
    return b
  }
  function lineBlocks(from,to,side,kind){
    let s=from,i=0;
    while(s<to-38){
      const k=Math.floor(rnd()*4),d=18+rnd()*7,w=Math.min(to-s-4,39+rnd()*31),height=kind==='mall'?23+rnd()*17:kind==='finance'?29+rnd()*22:16+rnd()*12;
      const station=s+w*.5,off=side*(40+rnd()*7);
      let name=-1;
      if(kind==='mall'&&side===1&&i===4)name=2;
      if(kind==='mall'&&side===-1&&i===11)name=3;
      if(kind==='mall'&&side===1&&i===19)name=4;
      if(kind==='finance'&&side===-1&&i===2)name=0;
      if(kind==='finance'&&side===1&&i===5)name=1;
      if(kind==='hotel'&&side<0&&i===4)name=7;
      if(api.clear(station,off,37))api.place(frontage(k,w,d,height,kind,name),station,off,-side*PI/2);
      const inner=side*api.at(station).curve;
      s+=w/Math.max(.52,1-Math.max(0,inner)*Math.abs(off))+8+rnd()*14;i++;
    }
  }
  for(let d of [-1,1]){
    for(const [a,b] of [[-76,224],[662,2088]])lineBlocks(a,b,d,'finance');
    lineBlocks(2285,4420,d,'mall');
    lineBlocks(4470,4790,d,'old');
    lineBlocks(5090,5820,d,'old');
    lineBlocks(8600,9370,d,'hotel');
    lineBlocks(9600,10255,d,'hotel');
  }
  // Xidan pedestrian galleries with stairs and open lattice guard panels.
  function skywalk(s){
    const b=G();
    box(b,iron,0,7.4,0,43,.61,5.9);box(b,ice,0,7.42,3,43,.15,.13);
    for(let x=-20;x<=20;x+=2.5){
      box(b,silver,x,8.88,2.82,.11,2.67,.12);
      bar(b,0x48638b,[x,7.68,2.73],[x+2.26,9.07,2.73],.084,4)
    }
    for(const side of [-1,1]){
      box(b,iron,side*15.46,3.62,0,1.24,7.3,2.3);
      box(b,0x3f536c,side*19.26,3.63,side*8.4,4.28,.66,17.8).rotation.x=side*.44;
      box(b,0xa1cdf3,0,9.21,side*2.77,42.15,.11,.19);
    }
    box(b,0x34415d,0,10.23,0,43.1,.35,6.48);
    box(b,white,0,10.06,3.28,43,.11,.14);api.place(b,s,0)
  }
  skywalk(2200);
  // The telegraph office's clock tower, flanked by two lower symmetrical wings.
  const clock=art(384,384,(c,w,h)=>{
    c.fillStyle='#553528';c.fillRect(0,0,w,h);c.translate(192,192);
    for(const [r,col] of [[190,'#a58159'],[181,'#322727'],[166,'#f2d99a'],[157,'#faeaca']]){
      c.beginPath();c.arc(0,0,r,0,2*PI);c.fillStyle=col;c.fill()
    }
    c.fillStyle='#261d21';
    for(let i=0;i<60;i++){c.rotate(PI/30);c.fillRect(i%5?-2:-6,-150,i%5?4:12,i%5?12:33)}
    c.rotate(-.78);c.fillRect(-9,-96,18,104);c.rotate(1.87);c.fillRect(-6,-131,12,137)
  });
  const tele=G();
  block(tele,0,0,0,132,22,28,limestone,office[0]);
  for(const side of [-1,1]){
    block(tele,side*29,21,0,37,6.4,28,limestone);
    box(tele,gilt,side*29,27.56,0,37,.28,28);
    block(tele,side*54,0,0,24,23,33,office[1],limestone);
  }
  block(tele,0,0,2,23,37,32,limestone);
  for(const [y,w,d,h] of [[37,22,22,5],[42,16.3,16.3,13],[55,15,15,3]]){
    box(tele,0x8f6548,0,y+h*.5,2,w,h,d);box(tele,gilt,0,y+h,2,w+.67,.27,d+.67)
  }
  for(let i=0;i<4;i++)poster(tele,clock,8.25*Math.sin(i*PI/2),48.54,2+8.25*Math.cos(i*PI/2),9.85,9.85,i*PI/2);
  pipe(tele,bronze,0,61,2,1.5,10.9,6,4).rotation.y=PI/4;
  pipe(tele,gilt,0,68,2,.13,.39,9,7);
  lettering(tele,5,0,28.42,18.09,21.7,3.54);
  api.place(tele,4935,-49,PI/2);
  api.place(museum(102,24),4935,55,-PI/2);
  // Red palace wall and the low two-storey gate at the northern edge of the park.
  const xinhua=G();
  box(xinhua,0x761e18,0,4.42,0,45,8.84,14);
  for(const d of [-1,1]){
    box(xinhua,0xad6136,0,9.14,0,50,.68,17);
    box(xinhua,0xbd7033,0,10.19,d*4.72,49,.51,10.7).rotation.x=d*.218;
    box(xinhua,gilt,0,9.19,d*10.1,50,.16,.24);
    box(xinhua,0xe39638,0,17.75,d*3.82,44,.51,9.8).rotation.x=d*.34;
    box(xinhua,gilt,0,16.16,d*8.66,45,.17,.24);
    for(let i=0;i<4;i++){
      const x=d*(7.68+i*4.24);
      poster(xinhua,screens,x,4.37,7.1,3.84,6.55);
      pipe(xinhua,redwood,x+2.1,4.56,7.45,.29,.32,8.7);
    }
  }
  box(xinhua,0x782616,0,13,0,42,6,13);
  box(xinhua,gilt,0,19.32,0,44,.35,.53);
  box(xinhua,black,0,4.08,7.16,10,8.16,.3);
  for(let i=-4;i<=4;i++)poster(xinhua,screens,i*4.56,13.4,6.71,4.1,4.8);
  poster(xinhua,paint,0,15.65,6.92,42,.91);
  const xinhuaName=art(512,160,(c,w,h)=>{
    c.fillStyle='#0c293a';c.fillRect(0,0,w,h);c.strokeStyle='#c99a54';c.lineWidth=10;c.strokeRect(4,4,w-8,h-8);
    c.fillStyle='#ffdc86';c.textAlign='center';c.font='bold 109px KaiTi,serif';c.fillText('新 华 门',256,121)
  });
  poster(xinhua,xinhuaName,0,8.37,8.36,7.36,2.3);
  for(const side of [-1,1]){
    poster(xinhua,screens,side*21.1,13.11,0,12.6,4.59,side*PI/2);
    box(xinhua,0x6b2018,side*27.6,2.87,0,12,5.78,1.92);
    box(xinhua,gilt,side*27.6,5.86,0,12.34,.15,2.22);
  }
  api.place(xinhua,6224,-34,PI/2);
  for(let s=5840;s<7610;s+=22){
    if(Math.abs(s-6224)<33)continue;
    api.place(sidewall,s,-34,PI/2);
    for(const x of [-41,-54,-63])api.place(treeVariants[Math.floor(4*rnd())],s+6*rnd(),x,rnd())
  }
  lineBlocks(5830,6550,1,'old');
  lineBlocks(7150,7520,1,'old');
  // The theatre shell is a clipped ellipsoid of titanium ribs with two
  // luminous glass wedges. Its approach looks across the reflecting pool.
  const theatre=G(),dome=art(1024,384,(c,w,h)=>{
    c.fillStyle=grad(c,h,'#f8deb8','#7a829b','#3b4f72','#1a2c4a');c.fillRect(0,0,w,h);
    for(let j=0;j<h;j+=8){c.fillStyle='#141e367f';c.fillRect(0,j,w,1)}
    for(let i=0;i<w;i+=8){c.fillStyle='#a1bdd57a';c.fillRect(i,0,1,h)}
    for(let i=0;i<5;i++)bloom(c,110+i*227,308,115,245,'#bfdfff66');
  },{side:T.DoubleSide});
  const glassRoof=art(256,256,(c,w,h)=>{
    c.fillStyle=grad(c,h,'#1b294e','#56859d','#e5b678','#ffdb92','#58412e');c.fillRect(0,0,w,h);
    c.fillStyle='#192339ad';for(let i=0;i<256;i+=16){c.fillRect(i,0,3,h);c.fillRect(0,i,w,3)}
  },{side:T.DoubleSide});
  const shell=(i,j)=>{
    const a=i*PI/42,t=j*PI/36;return [103*Math.cos(a)*Math.cos(t),44*Math.sin(t),64*Math.sin(a)*Math.cos(t)]
  };
  for(let i=0;i<84;i++)for(let j=0;j<18;j++){
    const glass=Math.abs((i%42)-20)<4+j*.32;
    const a=shell(i,j),b=shell(i+1,j),q=shell(i+1,j+1),d=shell(i,j+1);
    const u=(i%21)/21,v=j/18;
    face(theatre,glass?glassRoof:dome,[a,b,q,d],[u,v,u+1/21,v,u+1/21,v+1/18,u,v+1/18]);
    if(i%3===0)bar(theatre,glass?0xffdeb4:0x9cbad4,a,d,.127,4);
    if(j===0)bar(theatre,0xffca80,a,b,.39,4)
  }
  poster(theatre,poolWater,0,.011,0,271,177).rotation.x=-PI/2;
  api.place(theatre,6912,111,-PI/2);
  for(let s=6595;s<7145;s+=14)api.place(rail,s,18,-PI/2);
  const hotel=G();
  block(hotel,0,.95,0,131,39,31,office[1],limestone);
  for(let j=0;j<11;j++){
    box(hotel,0xa47551,0,4.2+j*3.15,1.14,133,.38,33.8);
    box(hotel,0xffdfa0,0,4.41+j*3.15,18.11,133,.086,.21);
  }
  for(let j=-8;j<=8;j++)box(hotel,0xbb915e,j*7.75,20,18.18,.7,40,.68);
  box(hotel,0x775446,0,40,0,136,2.36,34);
  box(hotel,gilt,0,41.36,0,137,.26,34.21);
  box(hotel,0x6d432b,0,4.36,18,41,.65,16);
  lettering(hotel,6,0,44,0,32,4);
  api.place(hotel,9480,-51,PI/2);
  lineBlocks(9360,9625,1,'hotel');
  for(let s=7510;s<8600;s+=16){
    for(const side of [-1,1]){
      const x=side<0?-87:204;
      for(let i=0;i<2;i++)api.place(treeVariants[Math.floor(4*rnd())],s+rnd()*9,x+i*side*12,rnd())
    }
  }

  if(typeof buildEast==='function')buildEast(api,{G,box,bar,pipe,poster,art,block,glassTower,office,treeVariants,zun,tv,face,put,mat,glow});
}
