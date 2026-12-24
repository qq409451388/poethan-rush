// Separate flat course for standing-start runs. Continue the same tangent
// behind the start and beyond the finish for the chase camera and infield.
function makeRunway(){
  const length=4000,half=7.5;
  const at=(s,offset=0)=>({x:offset,y:0,z:-s,yaw:0,pitch:0,curve:0});
  return {...locations[1],index:1,runway:true,name:'极速测试场',region:'三亚',
    tag:'海滨直道',length,half,at,laps:1,open:true,road:[[0,0],[0,-length]],
    pts:Array.from({length:length+1},(_,i)=>new THREE.Vector3(0,0,-i)),
    clear:(s,x,r)=>Math.abs(x)>=r};
}
function buildRunway(api){
  const T=THREE,L=api.length,R=api.half,navy=0x10263c,white=0xe9ece9,
    orange=0xff501e,steel=0x627a8a,glass=0x245671,mint=0x05bfae,grey=0x9fa9ad;
  let seed=602391;
  const rnd=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
  const put=(g,s,x,yaw=0,y=0)=>api.place(g,s,x,yaw,y);
  const cube=new T.BoxGeometry(),sheet=new T.PlaneGeometry(),palette=new Map();
  function shape(g,geo,c,x,y,z,w,h,d){
    if(!c.isMaterial&&!palette.has(c))palette.set(c,new T.MeshLambertMaterial({color:c}));
    const m=new T.Mesh(geo,c.isMaterial?c:palette.get(c));
    m.position.set(x,y,z);m.scale.set(w,h,d);g.add(m);return m
  }
  const box=(g,...v)=>shape(g,cube,...v);
  function sign(g,label,x,y,z,w,h,accent='#cfff33'){
    const map=canvasMap(512,128,c=>{
      c.fillStyle='#0b1f34';c.fillRect(0,0,512,128);
      c.fillStyle=accent;c.fillRect(0,0,15,128);
      c.fillStyle='#ffffff';c.font='italic 900 91px Arial';c.textAlign='center';
      c.fillText(label,264,97,450);
    });
    shape(g,sheet,new T.MeshBasicMaterial({map}),x,y,z,w,h,1)
  }
  // Measured, fixed world-space markings remain in sync with the odometer.
  for(let s=250;s<L;s+=250){
    const g=new T.Group();
    if(s%1000===0){
      const stripe=[0,mint,orange,0x258cfd][s/1000];
      for(const side of [-1,1]){
        const x=side*(R+.68);
        box(g,navy,x,3.24,0,.42,6.48,.85);
        box(g,stripe,x,3.83,.45,.34,4.98,.06);
        box(g,grey,x,1.19,0,.69,2.38,1.08);
        for(let i=0;i<3;i++)box(g,white,x,1.41+i*.31,.56,.69,.09,.06)
      }
      box(g,navy,0,6.49,0,2*R+2,1.86,.88);
      box(g,stripe,0,5.58,.03,2*R+2,.15,.94);
      sign(g,s/1000+' KM',0,6.5,.449,6.7,1.68);
      for(let i=0;i<6;i++)for(let d of [-1,1])
        box(g,i%3?white:stripe,d*(4.33+i*.67),6.49,.46,.33,1.22,.045).rotation.z=-.39;
      put(g,s,0)
    }else{
      box(g,steel,0,1.54,0,.135,3.08,.16);
      box(g,grey,0,2.63,0,3.4,.89,.18);
      sign(g,s+' m',0,2.63,.1,3.34,.84,'#46efd9');
      put(g,s,-R-1.89,.33)
    }
  }
  const marker=new T.Group();
  box(marker,navy,0,.83,0,.2,1.66,.15);
  box(marker,white,0,1.46,.08,.2,.34,.035);
  box(marker,orange,0,1.35,.1,.14,.095,.025);
  for(let s=0;s<=L;s+=20)for(let d of [-1,1]){
    if(s%1000)put(marker,s,d*(R+.33),-.28*d)
  }
  // Recessed pit glazing, awning, roller doors and rooftop timing strip.
  function paddock(s,n,accent){
    const g=new T.Group(),len=n*6;
    box(g,grey,0,4.9,0,15,9.8,len);
    box(g,glass,-.18,7.43,0,15.3,3.84,len+.1);
    for(let j=0;j<n;j++){
      const z=(j+.5)*6-len*.5;
      box(g,navy,-7.56,2.34,z,.18,4.68,5.37);
      box(g,j%6===3?0x1c2831:0x586b7a,-7.7,2.12,z,.13,4.24,4.91);
      box(g,accent,-7.79,4.46,z,.14,.43,5);
      for(let k of [-2,0,2])box(g,white,-7.85,7.49,z+k,.22,3.92,.087)
    }
    for(let y of [5.23,9.74]){
      box(g,white,-1.9,y,0,19.58,.44,len+.74);
      box(g,accent,-11.72,y,0,.145,.32,len+.74)
    }
    for(let z=-len/2+1.5;z<len/2;z+=12)box(g,white,-11,2.57,z,.23,5.14,.32);
    sign(g,'RUSH   /   SANYA',-.2,3.21,len/2+.1,12,2.54);
    put(g,s,24.5)
  }
  paddock(49,22,mint);paddock(191,20,orange);paddock(3883,17,0x2e97e9);
  function tribune(s,len,d,color){
    const g=new T.Group();
    for(let i=0;i<12;i++){
      box(g,grey,d*i*.83,1.02+i*.236,0,.86,2.04+i*.472,len);
      for(let j=-1;j<=1;j++)
        box(g,(j*4+i)%7===0?white:color,d*i*.83,2.3+i*.472,len*j/3,.5,.56,len/3-1.4)
    }
    for(let z=-len/2+2;z<len/2;z+=8){
      box(g,steel,d*10.3,5.6,z,.42,11.2,.37);
      box(g,navy,d*5.12,10.76,z,14,.28,.18).rotation.z=-d*.083;
      box(g,white,d*7.69,9.52,z,.26,6.22,.23).rotation.z=-d*1.25
    }
    box(g,white,d*5.13,11,0,14,.28,len+1).rotation.z=-d*.083;
    box(g,color,-d*1.82,11.45,0,.24,.66,len+1);
    put(g,s,d*12.4)
  }
  tribune(40,98,-1,0x1978cd);tribune(154,92,-1,mint);
  tribune(3758,144,1,orange);tribune(3911,158,-1,0x1761a4);
  // A coastal service strip on the right with a pair of timing towers,
  // an apron, low flight sheds and striped windsocks.
  const tower=new T.Group(),round=new T.CylinderGeometry(.5,.5,1,10);
  box(tower,white,0,11,0,5,22,6);
  box(tower,steel,-2.57,11,0,.31,22,2.96);
  for(let j=0;j<6;j++)box(tower,glass,0,3+j*3,3.08,2.3,1.62,.22);
  for(let [r,y,h,c] of [[11,21,1,navy],[10,23,3.4,glass],[12,25,1,white],[10,25.63,.35,orange],[5,26.56,1.6,steel]]){
    shape(tower,round,c,0,y,0,r,h,r)
  }
  for(let i=0;i<3;i++)box(tower,white,-1+i,28,0,.13,4+i*1.85,.13);
  put(tower,278,23,.28);tower.scale.setScalar(1.64);put(tower,2128,47,-.37);
  const sheds=new T.Group();
  box(sheds,grey,0,5,0,29,10,50);
  for(let side of [-1,1])box(sheds,white,0,11.17,side*13,32,.48,27).rotation.x=side*.12;
  for(let j=-3;j<=3;j++){
    box(sheds,steel,-14.61,4.87,j*6,.32,9.74,5.87);
    box(sheds,glass,-14.8,7.5,j*6,.2,1.52,5.64)
  }
  box(sheds,orange,-14.78,9.53,0,.29,.71,45);
  for(let s of [1876,1936,2220,2320,2382,2444])put(sheds,s,66);
  const apron=new T.Group();box(apron,0x9b9e9f,0,-.101,0,93,.15,150);
  for(let s=1800;s<2550;s+=150)put(apron,s,59);
  const wind=new T.Group();
  box(wind,steel,0,5,0,.16,10,.16);
  for(let i=0;i<5;i++){
    const geo=new T.CylinderGeometry(.64-i*.083,.557-i*.083,1,10);
    shape(wind,geo,i%2?white:orange,.49+i*.976,10-i*.195,0,1,1,1).rotation.z=1.374
  }
  for(let s of [355,1654,1840,2014,2314,2605,3530])put(wind,s,15,.19);
  // Coastal stretches alternate sea views with palm groves and low headlands.
  const palm=treePlane('palm',14,13),tree=treePlane('tree',14,11);
  function grove(s,x,t,k){
    t.scale.setScalar(k);const a=(rnd()-.5)*1.32;
    put(t,s,x,a);put(t,s,x,a+1.57)
  }
  for(let s=-70;s<L+112;s+=5+rnd()*7){
    if(s>210&&s<3795&&(s<780||s>1440&&s<1860||s>2650&&s<3580))
      grove(s,-15-rnd()*9,palm,.66+rnd()*.66);
    if(s>320&&s<3670&&(s<1710||s>2570)){
      grove(s,14+rnd()*12,s>1070&&s<1490||s>3050?tree:palm,.56+rnd()*.88);
      if(rnd()<.76)grove(s,28+rnd()*28,tree,.9+rnd()*.97)
    }
  }
  const hill=new T.DodecahedronGeometry(1,1);
  for(let s=0;s<L+300;s+=76+rnd()*101){
    const g=new T.Group();
    shape(g,hill,0x487660,0,-15,0,75+rnd()*51,45+rnd()*65,98+rnd()*50);
    put(g,s,166+rnd()*85,.21)
  }
  const sail=new T.Group();
  box(sail,white,0,0,0,2,1,9);
  box(sail,steel,0,6,0,.12,12,.12);
  const cloth=new T.BufferGeometry();
  cloth.setAttribute('position',new T.Float32BufferAttribute([0,1,0,0,12,0,0,1,4.4],3));
  cloth.computeVertexNormals();
  shape(sail,cloth,new T.MeshLambertMaterial({color:0xfff6e3,side:T.DoubleSide}),0,0,0,1,1,1);
  for(let s of [512,822,1084,1142,1516,2036,2200,2602,3158,3645]){
    sail.scale.setScalar(.95+rnd()*1.45);put(sail,s,-46-rnd()*74,.48+rnd(),-.64)
  }
  const mast=new T.Group();
  box(mast,steel,0,6,0,.18,12,.18);
  box(mast,navy,0,11.7,0,3.8,1.3,.19);
  for(let x=-2;x<=2;x++)box(mast,white,x*.71,11.7,.12,.65,1.09,.12);
  for(let s=24;s<L;s+=72){
    if(s<316||s>3650||s>1700&&s<2490)put(mast,s,10.7,-.71);
    if(s<316||s>3650)put(mast,s,-10.7,.71)
  }
}
