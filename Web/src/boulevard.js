// The start position of each district also provides a solo practice checkpoint.
const sections=[
 [[0,'复兴门','FUXINGMEN'],[2200,'西单','XIDAN'],[4450,'西长安街',"WEST CHANG'AN AVE"],[6000,'新华门','XINHUAMEN'],[7700,'天安门广场',"TIAN'ANMEN SQ"],[8650,'东长安街',"EAST CHANG'AN AVE"],[10300,'王府井','WANGFUJING'],[12200,'东单','DONGDAN'],[14100,'建国门','JIANGUOMEN'],[16000,'永安里',"YONG'ANLI"],[17400,'国贸','GUOMAO'],[19600,'大望路','DAWANGLU'],[21400,'远通桥','YUANTONG BRIDGE']],
 [[0,'椰梦长廊'],[950,'海湾'],[2100,'滨海大道'],[3200,'岬角'],[5300,'礁岸'],[7900,'观海台'],[9800,'临海公路'],[12800,'东湾'],[15700,'海岸公路'],[19000,'南湾']],
 [[0,'山口'],[580,'穿山隧道'],[1380,'温泉街'],[2160,'峡谷'],[3410,'临崖长廊'],[4300,'杉林'],[5500,'溪谷'],[8000,'山脊'],[12200,'后山'],[16300,'林道'],[19200,'山脚']]
];
function sectionNo(i,s){
  const chain=sections[i];let j=0;while(j<chain.length-1&&s>=chain[j+1][0])j++;
  return j;
}
function dressAvenue(api){
  const groups=sections[0],R=api.half;
  const cube=new T.BoxGeometry(1,1,1),card=new T.PlaneGeometry(1,1),cache=new Map();
  const colors=color=>{
    if(color.isMaterial)return color;
    if(!cache.has(color))cache.set(color,new T.MeshBasicMaterial({color}));
    return cache.get(color);
  };
  const part=(g,geometry,c,x,y,z,w,h,d)=>{
    const o=new T.Mesh(geometry,colors(c));o.position.set(x,y,z);o.scale.set(w,h,d);g.add(o);return o
  };
  const box=(g,c,x,y,z,w,h,d)=>part(g,cube,c,x,y,z,w,h,d);
  const image=(g,c,x,y,z,w,h)=>part(g,card,c,x,y,z,w,h,1);
  const panel=(name,en,id)=>{
    const map=canvasMap(768,224,(ctx,w,h)=>{
      const grad=ctx.createLinearGradient(0,0,0,h);grad.addColorStop(0,'#1465a8');grad.addColorStop(1,'#093776');
      ctx.fillStyle=grad;ctx.fillRect(0,0,w,h);
      ctx.lineWidth=6;ctx.strokeStyle='#e8f6ff';ctx.beginPath();ctx.roundRect(7,7,w-14,h-14,14);ctx.stroke();
      ctx.fillStyle='#effbff';ctx.font='bold 89px "Microsoft YaHei",sans-serif';ctx.textAlign='center';ctx.fillText(name,332,112);
      ctx.font='bold 37px Arial';ctx.fillText(en,332,175);
      ctx.lineWidth=17;ctx.beginPath();ctx.moveTo(654,177);ctx.lineTo(654,48);ctx.lineTo(598,108);ctx.moveTo(654,48);ctx.lineTo(710,108);ctx.stroke();
    });
    return new T.MeshBasicMaterial({map});
  };
  const pole=0x808895,edge=0x3a414f;
  // Cantilevers clear the entire carriageway. Each board has a different destination.
  groups.forEach(([s,name,en],j)=>{
    const dist=s===0?156:s-(j===4?352:206),arm=new T.Group();
    const side=j%3===1?-1:1;
    box(arm,pole,side*(R+.58),4,0,.25,8,.25);
    box(arm,edge,side*(R+.58),.48,0,.54,.96,.54);
    for(const y of [6.48,7.6])box(arm,pole,side*7.23,y,0,8.8,.146,.18);
    box(arm,edge,side*6.6,7.04,.12,7.38,2.24,.14);
    image(arm,panel(name,en,j),side*6.6,7.04,.198,7.32,2.16);
    box(arm,0xedf7ff,side*6.6,8.19,.35,4.35,.052,.25);api.place(arm,dist,0);
  });
  // Painted lane arrows, recessed drain grates and signal arms at street crossings.
  const arrow=canvasMap(96,384,(ctx,w,h)=>{
    ctx.fillStyle='#c6cdd1';ctx.beginPath();ctx.moveTo(48,0);ctx.lineTo(92,125);ctx.lineTo(60,105);
    ctx.lineTo(60,382);ctx.lineTo(36,382);ctx.lineTo(36,105);ctx.lineTo(5,125);ctx.fill();
  });
  const arrowMat=new T.MeshLambertMaterial({map:arrow,alphaTest:.48});
  const paint=new T.MeshLambertMaterial({color:0xbec2c4});
  const signal=new T.Group();
  box(signal,pole,-11.9,3.16,0,.25,6.32,.25);
  box(signal,edge,-11.9,.61,0,.48,1.21,.48);
  box(signal,pole,-3.25,6.27,0,17.41,.18,.19);
  for(const x of [-6.2,4.5]){
    box(signal,0x191e24,x,6.16,.18,2.26,.91,.29);
    for(let i=-1;i<=1;i++)part(signal,new T.CircleGeometry(.232,16),[0x331e22,0x332c1c,0x52ffb8][i+1],x+i*.68,6.16,.335,1,1,1);
  }
  const white=new T.Group();
  for(let i=-14;i<=14;i++)box(white,paint,i*.70,.019,0,.36,.004,4.28);
  box(white,paint,0,.022,3.76,20.37,.003,.29);
  const marking=new T.Group();
  for(let i=0;i<6;i++){
    const x=(i-2.5)*R/3;
    image(marking,arrowMat,x,.021,0,1.19,5.4).rotation.x=-PI/2;
  }
  for(const s of [820,1780,2560,3280,4120,4710,5610,6250,7510,8740,9280,10150,10980,11920,12940,13840,15220,16260,16970,18340,19480,20310,21250]){
    api.place(white,s,0);api.place(signal,s+17,0);api.place(marking,s-31,0);api.place(marking,s-72,0);
    for(const x of [-5.52,5.18])api.glow(s+17,x,6.16,1.56,0x44ffac,.63);
  }
  const grate=new T.Group();box(grate,0x20232c,0,.009,0,.32,.016,1.04);
  for(let j=-5;j<=5;j++)box(grate,0x545862,0,.021,j*.088,.314,.009,.026);
  const hedge=new T.Group();box(hedge,0x6e6965,0,.182,0,1.44,.37,6);
  box(hedge,0x243c2d,0,.49,0,1.34,.37,5.87);
  let seed=570;
  const rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
  const blossom=new T.IcosahedronGeometry(1,0);
  for(let i=0;i<23;i++){
    part(hedge,blossom,[0x9c4443,0xde9b5d,0x8e343f,0xedd1ab][i%4],rand()-.5,.63+rand()*.1,rand()*5.5-2.75,.14,.16,.29);
  }
  const rail=new T.Group();
  for(const y of [.29,.78])box(rail,0x89929a,0,y,0,.074,.085,3.98);
  for(let j=0;j<8;j++)box(rail,j?0x676f81:0xb6babc,0,.42,j*.5-2,.06,j?.69:.92,.047);
  for(let s=3;s<api.length;s+=4){
    const i=sectionNo(0,s);
    if(s%32===3)for(const side of [-1,1])api.place(grate,s,side*(R-.24));
    if(s<650||s>21410||s>7440&&s<8640||s>14030&&s<14560)continue;
    if([0,1,5,6,7,9,11].includes(i)&&s%320<175)api.place(rail,s,-R-.49);
    if(s%20===3&&s%420<190)api.place(hedge,s,i%2?-14.15:14.32);
  }
}
