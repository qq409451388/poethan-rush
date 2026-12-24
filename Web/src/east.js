// Eastbound night stage. Station numbers are race distances, not a map projection.
function buildEast(api,h) {
  const {G,box,bar,pipe,poster,art,block,glassTower,office,treeVariants,zun,tv,face,put,mat,glow}=h;
  const T=THREE,{PI,sin,cos,abs,floor,ceil,min,max,sqrt}=Math,tau=2*PI,S=[-1,1];
  let seed=125691;
  const rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
  const pick=a=>a[floor(rand()*a.length)],rr=(a,b)=>a+rand()*(b-a);
  const ink=0x131925,slate=0x303749,snow=0xe7f5ff,silver=0x9ea6b2,bronze=0x9e754a,amber=0xffc476,
        cream=0xffe7b3,warm=0xffad5a,ice=0x92d4ff,red=0xff4d3f,teal=0x3fcbc9;
  const sphere=new T.SphereGeometry(1,12,8),sphereLow=new T.SphereGeometry(1,8,5);
  const beam=(g,c,a,b,r)=>bar(g,c,a,b,r,4);
  function fade(c,x,y,X,Y,colors){
    const gr=c.createLinearGradient(x,y,X,Y);colors.forEach((p,i)=>gr.addColorStop(i/(colors.length-1),p));return gr
  }
  function fill(c,w,H,colors){c.fillStyle=fade(c,0,0,0,H,colors);c.fillRect(0,0,w,H)}
  // Bay-size details stay aligned through each floor. Shopfronts contain
  // suspended lamps, mullions, backlit display shelves and columns.
  function arcade(kind){
    const colors=[['#fdcc92','#44271c','#94715d'],['#ddf5ff','#142038','#748b9b'],['#f9c29e','#3d252e','#6e3741']][kind];
    return art(768,192,(c,w,H)=>{
      fill(c,w,H,[colors[2],colors[1],colors[1],'#090f1c']);
      for(let i=0;i<8;i++){
        const x=i*96;
        c.fillStyle=fade(c,0,0,0,170,['#211c23',colors[0],colors[2],colors[1],'#171824']);
        c.fillRect(x+6,26,83,152);
        for(let a=0;a<5;a++){
          const q=x+9+a*15;c.fillStyle=pick(['#342c2e','#484142','#706354',colors[2]]);
          c.fillRect(q,rr(67,116),rr(4,17),68);
          c.fillStyle='#fff5d9';c.fillRect(q,31,8,3);
        }
        c.fillStyle='#100f18';c.fillRect(x+44,26,4,159);c.fillRect(x+3,62,86,5);
        c.fillStyle='#25232acc';c.fillRect(x+9,121,78,19);
        c.fillStyle='#bfa975';c.fillRect(x+15,122,65,2);
        c.fillStyle=colors[2];c.fillRect(x,23,5,160);
        c.fillStyle=colors[0];c.fillRect(x,4,96,4);
      }
    })
  }
  const lobby=[0,1,2].map(arcade);
  function masonry(kind){
    const tones=[
      ['#a88360','#6b5548','#ffdd9c','#352d30'],['#775044','#583531','#ffc17c','#241f28'],
      ['#8e8c81','#66615c','#ffeaad','#182236'],['#484f60','#333843','#c3eaff','#121828']
    ][kind];
    return art(768,512,(c,w,H)=>{
      fill(c,w,H,[tones[1],tones[0],tones[1]]);
      if(kind===1){
        c.fillStyle='#d18a5724';for(let j=0;j<H;j+=7)for(let i=0;i<w;i+=21)c.fillRect(i+(j%2?10:0),j,19,5);
      }
      for(let i=0;i<12;i++){
        const x=i*64;
        for(let j=0;j<6;j++){
          const y=j*85.33;
          c.fillStyle=tones[1];c.fillRect(x+9,y+13,46,64);
          c.fillStyle='#221e2a';c.fillRect(x+12,y+15,40,58);
          const lit=rand()<(kind===2?.67:.45);
          c.fillStyle=fade(c,x,y,x,y+68,lit?[tones[3],tones[2],tones[1]]:['#101526','#2b3442','#171927']);
          c.fillRect(x+15,y+17,34,52);
          c.fillStyle=tones[3];c.fillRect(x+30,y+16,3,56);c.fillRect(x+13,y+34,39,4);
          c.fillStyle=tones[0];c.fillRect(x+8,y+72,48,4);
          c.fillStyle='#04071272';c.fillRect(x+7,y+77,50,3);
        }
        c.fillStyle=fade(c,x,0,x+64,0,['#0d0d1d50','#ffffff09','#08091546']);c.fillRect(x,0,64,H);
      }
      c.fillStyle=fade(c,0,0,0,H,['#0b0a1c6c','#11163020','#19152236','#ffb25020']);c.fillRect(0,0,w,H);
    })
  }
  const brick=[0,1,2,3].map(masonry);
  const fronts=[...brick,...office];
  const etched=art(512,384,(c,w,H)=>{
    fill(c,w,H,['#61503e','#171b27','#312635']);
    for(let j=0;j<8;j++)for(let i=-1;i<13;i++){
      const x=i*44+(j%2?22:0),y=j*53;
      c.beginPath();c.moveTo(x,y-21);c.lineTo(x+22,y+5);c.lineTo(x,y+31);c.lineTo(x-22,y+5);c.closePath();
      c.fillStyle=fade(c,x-22,y,x+22,y,[pick(['#8d5b3a','#433234','#78593c']),'#211e27']);c.fill();
      c.strokeStyle='#efb46e';c.lineWidth=1;c.stroke();
    }
  });
  const films=Array.from({length:6},(_,j)=>art(384,512,(c,w,H)=>{
    const schemes=[['#ac2a35','#32131d','#ffb277'],['#1b5268','#152138','#54d7fb'],['#805d33','#2a161c','#ffe7a2'],
      ['#3e2b7b','#150e37','#ff94a6'],['#9d4444','#190e1f','#ffe6cc'],['#16446a','#150f36','#6bbfff']];
    const [a,b,f]=schemes[j];
    fill(c,w,H,[b,a,b]);
    c.strokeStyle=f;c.lineWidth=3;
    for(let i=0;i<14;i++){
      c.beginPath();
      if(j%3===0)c.ellipse(192,197,61+i*8,137,.167*i,0,tau);
      else if(j%3===1){c.moveTo(0,83+i*16);c.bezierCurveTo(183,387-i*17,187,0,384,108+i*16)}
      else c.arc(192,200,33+i*8,i*.19,PI*1.39+i*.19);
      c.stroke();
    }
    c.font='bold 42px "Microsoft YaHei"';c.fillStyle='#ffeed7';c.textAlign='center';
    c.fillText(['东方美学','都会影像','艺境长安','流光之夜','城市光谱','创意设计'][j],192,399);
    c.font='19px Arial';c.fillText(['ORIENTAL','URBAN IMAGE','ART WEEK','NIGHTLIGHT','SPECTRUM','DESIGN'][j],192,442);
    c.strokeRect(10,10,w-20,H-20);
  }));
  const halo=art(128,256,(c,w,H)=>{
    const g=c.createLinearGradient(0,H,0,0);g.addColorStop(0,'#ffd795bf');g.addColorStop(.55,'#ff994b36');g.addColorStop(1,'#ffe8c900');
    c.fillStyle=g;c.beginPath();c.moveTo(50,H);c.lineTo(78,H);c.lineTo(w,0);c.lineTo(0,0);c.fill();
  },{transparent:true,blending:T.AdditiveBlending,depthWrite:false});
  function sign(text,latin='',tint='#ffe4ae',bg='#18212e'){
    return art(640,144,(c,w,H)=>{
      fill(c,w,H,[bg,'#11151f',bg]);c.textAlign='center';c.textBaseline='middle';
      c.fillStyle=tint;c.shadowColor=tint;c.shadowBlur=11;
      c.font='bold '+Math.floor(min(latin?74:103,552/text.length))+'px "Microsoft YaHei",sans-serif';
      c.fillText(text,w/2,latin?51:74);
      if(latin){c.shadowBlur=3;c.font='bold 24px Arial';c.fillText(latin,w/2,116)}
      c.shadowBlur=0;c.fillRect(9,4,w-18,2);c.fillRect(9,H-6,w-18,2)
    })
  }
  function nameplate(g,label,w,d,y,side,m=17){
    const width=min(m,w-.3);
    box(g,ink,0,y,d/2+.25,width+.4,width*.228+.35,.45);
    poster(g,label,0,y,d/2+.49,width,width*.225);
    const len=min(d-1,width);
    poster(g,label,side*(w/2+.13),y,0,len,len*.225,side*PI/2)
  }
  // Ground-level storefronts, signage and independent roof lines.
  function base(g,w,d,k,edge){
    block(g,0,.18,0,w,5.86,d,lobby[k%3],lobby[(k+1)%3]);
    box(g,ink,0,.11,0,w+.69,.23,d+.74);
    box(g,slate,0,6.12,0,w+1.41,.39,d+1.33);
    box(g,edge,0,6.329,0,w+1.45,.106,d+1.41);
    const n=max(3,Math.round(w/6.1));
    for(let i=0;i<=n;i++)box(g,k===1?silver:bronze,w*(i/n-.5),3.11,d/2+.22,.29,5.93,.52);
    const canopy=w*(k%2?.44:.71);
    box(g,slate,0,4.61,d/2+1.71,canopy,.43,3.71);
    box(g,edge,0,4.52,d/2+3.59,canopy,.133,.18);
    for(const side of S){
      box(g,silver,side*(canopy*.5-.37),2.3,d/2+2.84,.18,4.6,.21);
      beam(g,silver,[side*(canopy*.5-.31),6,d/2],[side*(canopy*.5-.31),4.8,d/2+3.4],.068);
    }
  }
  function cornice(g,w,d,y,c){
    box(g,0x41393a,0,y,0,w+.86,.58,d+.96);
    box(g,c,0,y+.33,0,w+1.1,.17,d+1.2);
    box(g,0x6c5850,0,y+1.1,0,w-.8,1.29,d-.81);
    box(g,c,0,y+1.78,0,w+.32,.12,d+.34)
  }
  function roof(g,x,y,z,w,d,rise,c,ridge){
    const tile=mat(c).clone();tile.side=T.DoubleSide;
    const crest=max(.6,w*.5-d*.34);
    for(const l of S){
      let last;
      for(let i=0;i<=10;i++){
        const t=i/5-1;
        const a=[x+t*w/2,y+Math.pow(abs(t),6)*1.35,z+l*d/2],b=[x+t*crest,y+rise,z];
        if(last){
          face(g,tile,[last[0],a,b,last[1]]);
          beam(g,ridge,last[0],a,.127);
        }
        last=[a,b]
      }
      const a=[x+l*w/2,y+1.35,z-d/2],b=[a[0],y+1.35,z+d/2],t=[x+l*crest,y+rise,z];
      face(g,tile,[a,b,t,t]);beam(g,ridge,a,b,.137);beam(g,ridge,a,t,.093);beam(g,ridge,b,t,.093);
    }
    box(g,ridge,x,y+rise+.11,z,crest*2+1,.37,.47)
  }
  function clock(g,x,y,z,r){
    const dial=art(256,256,(c,w,H)=>{
      c.fillStyle='#3b2b25';c.fillRect(0,0,w,H);
      c.fillStyle='#ffe7ae';c.beginPath();c.arc(128,128,116,0,tau);c.fill();
      c.translate(128,128);c.fillStyle='#3b1e19';
      for(let j=0;j<60;j++){c.fillRect(-2,-107,j%5?3:6,j%5?8:21);c.rotate(tau/60)}
      c.rotate(PI*.33);c.fillRect(-4,-91,8,101);c.rotate(PI*1.04);c.fillRect(-6,-67,12,80)
    });
    box(g,bronze,x,y,z,2*r+.3,2*r+.3,.19);
    poster(g,dial,x,y,z+.13,2*r,2*r);
  }
  function terrace(g,H,w,d,n,c,front,side){
    const rise=H/n;
    for(let j=0;j<n;j++){
      const u=w-j*w*.113,v=d-j*d*.113;
      block(g,0,6.4+rise*j,0,u,rise,v,front,side);
      cornice(g,u,v,6.41+(j+1)*rise,c);
    }
  }
  // A curtain-wall loft can taper, swell or pivot between mechanical levels.
  function shell(g,x,z,y,H,W,D,curve,m,c,twist=0,steps=9,count=18){
    function pt(i,t){
      const a=i*tau/count+twist*t;
      const radius=1+curve*sin(t*PI);
      return [x+cos(a)*radius*W*.5,y+t*H,z+sin(a)*radius*D*.5];
    }
    for(let i=0;i<count;i++){
      const u=(i%(count/3))/(count/3),v=u+3/count;
      for(let j=0;j<steps;j++){
        const a=j/steps,b=(j+1)/steps;
        const p=pt(i,a),q=pt(i,b),r=pt(i+1,b),s=pt(i+1,a);
        face(g,m,[s,p,q,r],[v,a,u,a,u,b,v,b]);
        if(j===steps-1)beam(g,c,q,r,.188);
        if(i%3===0)beam(g,c,p,q,.076);
      }
    }
  }
  const zones=[
    // north / south, length, depth, name and a unique anchor type
    [10372,-1,92,32,'王府井百货大楼','WANGFUJING','store'],
    [10475,1,108,34,'北京饭店','BEIJING HOTEL','grand'],
    [10625,-1,98,32,'东方新天地','THE MALLS AT ORIENTAL PLAZA','oriental'],
    [10785,1,84,31,'霞公府','XIA GONG FU','court'],
    [10942,-1,104,34,'北京协和医院','PEKING UNION MEDICAL COLLEGE','medical'],
    [11184,1,69,29,'长安影城','CHANGAN CINEMA','cinema'],
    [11315,-1,112,31,'东方广场','ORIENTAL PLAZA','atrium'],
    [11631,1,96,27,'长安大戏院','CHANGAN GRAND THEATRE','theatre'],
    [11789,-1,79,31,'东单','DONGDAN','sports'],
    [12094,1,77,32,'东单体育中心','DONGDAN SPORTS CENTRE','stadium'],
    [12291,-1,86,26,'东单书店','BOOK STORE','library'],
    [12597,1,72,23,'东交民巷','DONGJIAO MINXIANG','arch'],
    [12770,-1,88,31,'东长安街','EAST CHANGAN AVENUE','civic'],
    [13064,1,139,38,'北 京 站','BEIJING RAILWAY STATION','station'],
    [13216,-1,68,31,'建国门内','JIANGUOMENNEI','terrace'],
    [13556,1,99,34,'明城墙遗址公园','CITY WALL RELICS PARK','wall'],
    [13818,1,73,34,'古观象台','ANCIENT OBSERVATORY','observatory'],
    [14004,-1,79,29,'建国门','JIANGUOMEN','plaza'],
    [14655,-1,97,37,'使馆区','DIPLOMATIC QUARTER','diplomatic'],
    [14913,1,77,24,'赛特大厦','SCITECH','arc'],
    [15162,-1,119,33,'双子座大厦','TWIN TOWERS','twins'],
    [15406,1,93,30,'长安汇','CHANGAN HUI','terraces'],
    [15704,-1,83,33,'秀水街','SILK STREET','silk'],
    [15955,1,88,32,'永安里','YONGANLI','fan'],
    [16265,-1,72,34,'建外','JIANWAI','spire'],
    [16530,1,64,33,'银泰中心','YINTAI CENTRE','hotel'],
    [16741,-1,98,29,'国贸商城','CHINA WORLD MALL','mall'],
    [17122,-1,87,43,'中国国际贸易中心','CHINA WORLD TRADE CENTER','world'],
    [17477,1,94,42,'国贸','GUOMAO','oblique'],
    [17623,-1,115,49,'中央电视台','CCTV','television'],
    [17954,-1,94,54,'中国尊','CITIC TOWER','citic'],
    [18097,1,90,41,'建外中心','JIANWAI','step'],
    [18315,-1,83,35,'光华路','GUANGHUA ROAD','media'],
    [18696,1,89,39,'通惠河','TONGHUI RIVER','wave'],
    [18935,-1,139,43,'华贸中心','CHINA CENTRAL PLACE','trio'],
    [19207,-1,96,33,'大望路','DAWANGLU','quilt'],
    [19481,1,104,30,'西大望路','WEST DAWANG ROAD','ramp'],
    [19764,-1,69,28,'华贸广场','HUAMAO PLAZA','radius'],
    [19901,1,111,32,'东郊','DONGJIAO','arts'],
    [20255,-1,105,37,'朝阳','CHAOYANG','terraced'],
    [20586,1,111,38,'城市公园','URBAN PARK','park'],
    [20937,-1,94,35,'四惠','SIHUI','hub'],
    [21207,1,151,33,'四惠东','SIHUI EAST','rail'],
    [22418,-1,91,33,'远通桥','YUANTONG BRIDGE','finish']
  ];
  const taken=[[],[]],occupied=sg=>taken[sg<0?0:1];
  const add=(s,sg,w)=>occupied(sg).push([s-w/2,s+w/2]);
  for(const sg of S){add(14300,sg,444);add(21900,sg,937)}
  function station(g,s,sg,w,d,advance=0){
    const bend=max(0,sg*api.at(s).curve);
    let inset=24+d*.5+advance+min(16,bend*w*w*.162);
    const aim=-sg*PI*.5;
    function safe(){
      if(!api.clear(s,sg*inset,16+d/2))return false;
      const centre=api.at(s,sg*inset);
      for(const t of S){
        const corner=api.at(s+t*w*.5);
        const dx=centre.x-t*w*.5*sin(centre.yaw)-corner.x,dz=centre.z-t*w*.5*cos(centre.yaw)-corner.z;
        if((dx*cos(corner.yaw)-dz*sin(corner.yaw))*sg<d/2+16)return false;
      }
      return true;
    }
    for(let k=0;k<6&&!safe();k++)inset+=4;
    api.place(g,s,sg*inset,aim);
    return inset;
  }
  // Each named lot is individually composed. Neighbouring shop and apartment
  // plots are generated separately after reserving these sight lines.
  for(const [s,side,w,d,cn,en,kind] of zones){
    const g=G(),front=d/2,lit=s<14500?amber:s<19000?ice:cream;
    let signHeight=9.16,signWidth=21.4,setback=0;
    const label=sign(cn,en,['store','station','silk','theatre'].includes(kind)?'#ff6145':s<14200?'#ffe2ad':'#e7f6ff');
    const col=(x,y,z,H,c=bronze)=>{box(g,c,x,y+H/2,z,.69,H,.73);box(g,cream,x+.14,y+H/2,z+.39,.176,H,.067)};
    const slab=(x,y,z,W,H,D,k=0)=>block(g,x,y,z,W,H,D,glassTower[k],glassTower[(k+1)%4]);
    const trim=(x,y,z,W,D,c)=>box(g,c,x,y,z,W+.34,.236,D+.34);
    function pillars(width,height,count,z,baseY=0){
      for(let i=0;i<=count;i++){
        const u=width*(i/count-.5);
        col(u,baseY,z,height);
        if(i%2===0)poster(g,halo,u,baseY+height*.43,z+.53,width/count*.9,height*.83)
      }
    }
    function tower(x,y,z,W,H,D,k=0){
      slab(x,y,z,W,H,D,k);
      for(const a of S)for(const b of S){
        const u=x+a*W*.5,v=z+b*D*.5;
        box(g,0x526173,u,y+H/2,v,.43,H,.44);
        box(g,[0xf0c287,0x93cffa,0xe1c298,0x66afdb][k],u+a*.218,y+H/2,v,.16,H,.22);
      }
      trim(x,y+H,z,W,D,lit);
      box(g,0x323b52,x,y+H+1.2,z,W*.89,2.34,D*.81);
      trim(x,y+H+2.4,z,W*.9,D*.82,silver);
      box(g,red,x+W*.32,y+H+3,z,.32,.44,.32);
    }
    if(['store','grand','court','medical','theatre','library','civic','diplomatic','station','sports'].includes(kind)){
      const railway=kind==='station',medical=kind==='medical',embassy=kind==='diplomatic',grand=kind==='grand',theatre=kind==='theatre';
      const H=railway?19:grand?32:embassy?15:theatre?22:medical?17:kind==='store'?28:24;
      const tone=medical||kind==='store'?1:grand||kind==='civic'?2:0;
      block(g,0,.55,0,w,H,d,brick[tone],brick[(tone+1)%4]);
      cornice(g,w,d,H+.55,amber);
      for(let j=0;j<5;j++)box(g,0x766451,0,j*.133,front+2.86,w*(.63-.019*j),.158,5.8-j*.82);
      const count=Math.floor(w/6.27);
      pillars(w*.961,H-.4,count,front+.28,.73);
      for(let j=0;j<2;j++)box(g,cream,0,H-.31-j*.42,front+.61,w+.88,.114,.25);
      block(g,0,.92,front+1.04,w*.473,7,4.21,lobby[0]);
      box(g,0x684124,0,8.06,front+2.82,w*.512,.54,5.21);
      box(g,cream,0,8.36,front+2.82,w*.521,.152,5.51);
      pillars(w*.438,7.1,6,front+4.61,.89);
      signHeight=H+4;
      box(g,0x493532,0,H+3,front-2.35,w*.424,5.4,4.64);
      if(railway||medical||theatre){
        const color=medical?0x145845:0xb66b31;
        roof(g,0,H+2.18,-2,w*.88,d*.81,4.43,color,cream);
        for(const b of S){
          const x=w*(railway?.366:.388)*b,W=railway?19:16,U=railway?34:26;
          block(g,x,0,3,W,U,d*.95,brick[tone]);
          for(const k of S)col(x+k*(W/2-.71),0,d*.48+3.19,U);
          box(g,bronze,x,U,3,W+1.76,.74,d+2.8);
          box(g,cream,x,U+.41,3,W+1.89,.173,d+3);
          if(railway)clock(g,x,U-6.7,3.25+d*.48,4.25);
          roof(g,x,U+.91,3,W+4.25,d*.91,5.61,color,cream);
          if(railway){
            box(g,0x90312a,x,U+6.69,3,8,2.24,8);
            roof(g,x,U+7.53,3,13.1,12.32,4.12,0x945428,amber);
            beam(g,amber,[x,U+11.5,3],[x,U+15.17,3],.164)
          }
        }
        if(railway){signWidth=37;setback=16;signHeight=H+4.75}
      }else if(grand||kind==='store'){
        for(let j=0;j<3;j++){
          const W=w*(.78-.15*j),D=d*(.76-.14*j);
          block(g,0,H+2.4+j*6,0,W,5.63,D,brick[grand?2:1]);
          trim(0,H+8+j*6,0,W,D,cream)
        }
        if(!grand){
          const x=-w*.315;
          box(g,0x865438,x,H+5,front-3.1,12.2,15.7,8.57);
          clock(g,x,H+7.1,front+1.27,4.17);
          trim(x,H+13,front-3.1,13.25,9.31,amber)
        }
      }else if(embassy){
        setback=13;
        for(let j=-2;j<=2;j++){
          const x=j*8.2;beam(g,silver,[x,0,front+7],[x,12.44,front+7],.086);
          const flag=box(g,[0xdd3521,0xd7d8da,0xd63323,0xd0dee0,0xd45236][j+2],x+1.55,11.13,front+7,3.1,1.94,.143);
          flag.rotation.y=-.11*j;
        }
      }
    }else if(['wall','observatory','arch'].includes(kind)){
      const obs=kind==='observatory';
      const stones=art(512,256,(c,W,H)=>{
        fill(c,W,H,['#383941','#746050','#584339']);
        for(let j=0;j<24;j++)for(let i=-1;i<16;i++){
          c.fillStyle=pick(['#0003164a','#ffd89112','#ffdfa62d','#23182428']);
          c.fillRect(i*32+(j%2)*16,j*10.67,30,9.54);
        }
      });
      const H=obs?15:10;
      block(g,0,0,0,w,H,d,stones);trim(0,H,0,w,d,0xffce86);
      for(let j=0;j<Math.floor(w/2.91);j++)box(g,0x90715a,j*2.91-w/2+1.36,H+.61,front-.44,1.62,1.35,1.16);
      for(let j=-4;j<=4;j++)poster(g,halo,j*w*.105,H/2,front+.31,9.24,H);
      if(obs){
        for(let j=-1;j<=1;j++){
          const x=j*21,Y=H+8.58,z=front-7.58,rad=j===0?6.78:4.4;
          pipe(g,0x664e34,x,H+2,z,2.15,3.56,4.12,8);
          for(let k=0;k<3;k++){
            const ring=put(g,new T.TorusGeometry(rad*(1-k*.096),.172,5,36),[0xeab777,0xffde8d,0xd8a152][k],x,Y,z);
            ring.rotation.set(k*.886,j*.63+k*.42,k*.46)
          }
          beam(g,amber,[x-rad-1,Y-2.67,z],[x+rad+1,Y+2.67,z],.32);
          put(g,sphere,0xf3a348,x,Y,z,1.13,1.13,1.13)
        }
      }else{
        const level=kind==='arch'?3:2;
        for(let j=0;j<level;j++){
          const W=38-j*4.1,D=d*.742-j*2.1,y=H+j*6.8;
          block(g,0,y,0,W,6.12,D,brick[1]);
          roof(g,0,y+5.55,0,W+5.56,D+5.73,4.13,0x84562f,amber);
        }
      }
      signHeight=5.8;
    }else if(kind==='citic'||kind==='television'){
      const landmark=kind==='citic'?zun:tv;
      landmark.rotation.y=side*(kind==='citic'?.68:.87);
      g.add(landmark);
      box(g,slate,0,.81,0,w,1.62,d);
      for(const t of S){
        block(g,t*w*.41,1.49,front-5,12,9.63,10,lobby[1]);
        trim(t*w*.41,11.17,front-5,12,10,ice)
      }
      box(g,ink,0,4.13,front,32,8.34,.77);
      signHeight=4.68;setback=22;
    }else{
      const k=pick([0,1,3]);
      base(g,w,d,k,lit);
      const top=6.41;
      if(['oriental','cinema','atrium','arc','mall','quilt','radius','wave','silk','terrace','terraces','terraced'].includes(kind)){
        const style=kind==='silk'?1:kind==='radius'?3:kind==='mall'?2:kind==='terraces'?0:k;
        const H=kind==='silk'?35:kind==='wave'?22:kind==='terraced'?58:kind==='quilt'?31:kind==='atrium'?46:kind==='oriental'?41:28;
        if(kind.startsWith('terrace')){
          terrace(g,H,w,d,kind==='terraced'?5:3,lit,fronts[(s+1)%8],office[style])
        }else{
          block(g,0,top,0,w,H,d,kind==='quilt'?etched:office[style],kind==='quilt'?etched:office[(style+1)%4]);
          cornice(g,w,d,H+top,lit);
          if(kind==='quilt'){
            for(let x=-w*.45;x<=w*.45;x+=w*.1)box(g,bronze,x,top+H/2,front+.16,.19,H,.17)
          }else if(kind==='oriental'||kind==='atrium'||kind==='mall'){
            for(let j=-1;j<=1;j++){
              const W=w*.281,x=j*w*.331;
              block(g,x,top,3,W,H+(j?0:5),d,office[style],office[(style+1)%4]);
              for(const t of S)col(x+t*W*.5,top,front+3.4,H+(j?0:5),silver);
              trim(x,H+top+(j?0:5),3,W,d,cream)
            }
            if(kind==='atrium'){
              for(let j=-5;j<=5;j++)beam(g,ice,[j*5,6.55,front+8],[j*5,H*.9,front+3.1],.121)
            }
            signHeight=top+H+8.2;
          }else if(kind==='cinema'||kind==='silk'){
            const W=w*.37;
            block(g,-w*.17,7.22,front+.98,W,H-1.38,2.22,etched);
            for(let i=0;i<4;i++){
              box(g,kind==='silk'?red:cream,.31*w,8.83+i*4.3,front+.29,w*.33,.49,.69);
              box(g,kind==='silk'?warm:0x8fe1ff,0,top+H-i*.57,0,w+.55,.119,d+.97);
            }
            signHeight=top+H+3.84;
          }else{
            shell(g,-side*w*.221,3,top,H+(kind==='wave'?8:13),w*.43,d+8,
              kind==='radius'?.128:kind==='wave'?-.16:.026,office[style],lit,kind==='wave'?.5:0,5,18);
            for(let y=top+3.5;y<H+top;y+=5.5)trim(0,y,0,w,d,lit)
          }
        }
      }else if(['stadium','fan','hub','rail','finish'].includes(kind)){
        const tall=kind==='stadium'||kind==='fan',H=tall?18:11;
        slab(0,top,0,w,H,d,1);
        const ribs=kind==='rail'?20:14,rise=kind==='hub'?11:kind==='fan'?17:tall?13:6;
        for(let j=0;j<=ribs;j++){
          const t=j/ribs,x=w*(t-.5),y=top+H;
          const roofHi=rise*(kind==='fan'?.23+.86*t:kind==='hub'?.6+.48*sin(PI*t*2):.41+.59*sin(PI*t));
          beam(g,silver,[x,y-2,-front],[x,y+roofHi*.71,-front*.3],.54);
          beam(g,ice,[x,y+roofHi*.71,-front*.3],[x,y+roofHi,front+3.8],.373);
          beam(g,0x678ca4,[x,top,front+.52],[x,y+roofHi,front+3.8],.36);
          if(j===ribs)continue;
          const next=x+w/ribs;
          face(g,j%2?0x324a62:0x536477,[[x,y+roofHi*.71,-front*.3],[next,y+roofHi*.71,-front*.3],[next,y+roofHi,front+3.8],[x,y+roofHi,front+3.8]]);
          box(g,kind==='rail'?amber:ice,x+w/ribs/2,y+roofHi,front+3.85,w/ribs,.21,.23)
        }
        if(kind==='rail'){
          box(g,slate,0,7.84,front+1.7,w,2,6);
          for(let j=-3;j<=3;j++){
            const x=j*19.3;
            box(g,0xc9d2de,x,10.75,front+1.9,18.85,3.83,3.01);
            box(g,0x2363b0,x,9.42,front+3.48,18.9,.69,.16);
            for(let n=-3;n<=3;n++)box(g,n%2?0xfddea5:0xe6f5ff,x+n*2.49,11.23,front+3.47,2.09,1.31,.18);
          }
        }
        signHeight=top+H-2.65;
      }else if(kind==='twins'||kind==='trio'){
        const n=kind==='twins'?2:3;
        for(let j=0;j<n;j++){
          const x=(j-(n-1)*.5)*w/n,W=w*.806/n,H=n===2?101:96-j*14;
          tower(x,top,0,W,H,d,1);
          for(const t of S){
            for(let i=0;i<3;i++)box(g,i===1?ice:silver,x+t*(W*.48-i*.53),H*.5+top,front+.21,.26,H,.35);
            box(g,ice,x,H+top+.69,t*(front+.29),W+.72,.218,.59);
          }
          if(n===2){
            for(let i=1;i<8;i++)trim(x,top+H*i/8,0,W,d,0x577d95)
          }else box(g,0xb3d7e4,x+W*.22,H+top+5,0,W*.31,5.5,d*.8);
        }
        box(g,ink,0,14.1,0,w*.95,14.71,d+2);
        block(g,0,top,0,w*.98,14.47,d+2.16,office[0]);
        trim(0,21,0,w,d+2.5,cream);signHeight=24.54
      }else if(kind==='arts'||kind==='park'){
        const arts=kind==='arts';
        for(let j=-2;j<=2;j++){
          const x=j*w/5;
          block(g,x,top,0,w/5,arts?12:9,d,brick[arts?1:2]);
          roof(g,x,top+(arts?12:9),0,w*.216,d+1.5,arts?5.6:2.7,arts?0x743934:0x163f4a,arts?amber:ice);
        }
        if(arts){
          pipe(g,0x7f4434,-24,38,0,2.9,4.89,76,16);
          for(let i=0;i<4;i++)pipe(g,i%2?red:cream,-24,73.12-i*3,0,3.19+i*.083,3.29+i*.084,3.15,16)
        }else{
          put(g,new T.SphereGeometry(1,30,12,0,tau,0,PI*.5),0x597996,0,19,0,27,19,18);
          for(let j=0;j<8;j++){
            const o=put(g,new T.TorusGeometry(1,.012,4,32,PI),ice,0,19,0,27,19,18);
            o.rotation.y=j*PI/8;
          }
        }
        signHeight=12;
      }else if(kind==='ramp'){
        for(let j=-2;j<=2;j++)tower(j*18,top,0,16.46,58-j*j*7,28,0);
        block(g,0,top,front,93,11,8,office[1]);trim(0,top+11,front,93,8,amber);
        signHeight=top+14.41;
      }else {
        const H=kind==='world'?156:kind==='hotel'?129:kind==='oblique'?117:kind==='spire'?92:kind==='media'?118:91;
        const W=min(w*.685,53),D=d*.902;
        if(kind==='world'){
          tower(0,top,0,W,H,D,1);
          const cap=art(384,128,(c,w,H)=>{
            fill(c,w,H,['#f5ebc5','#7395a5','#335774']);
            for(let x=0;x<w;x+=6){c.fillStyle='#17345379';c.fillRect(x,0,2,H)}
          });
          block(g,0,H+top-12,0,W+1,18,D+1,cap);
          for(let j=-5;j<=5;j++)box(g,0x91b2ca,j*W*.098,H*.5+top,front*.914,.23,H,.47);
          trim(0,H+top+6,0,W+1,D+1.245,snow);
        }else if(kind==='oblique'||kind==='media'){
          shell(g,0,0,top,H,W,D,kind==='media'?.13:-.21,glassTower[k],ice,kind==='media'?.87:.49,10,18);
        }else if(kind==='step'){
          for(let j=-1;j<=1;j++)tower(j*26,top,0,25.9,H+j*17,d*(.79+j*.066),3);
        }else{
          tower(0,top,0,W,H,D,kind==='hotel'?2:3);
          for(let j=0;j<3;j++){
            const a=.8-j*.17;
            box(g,0x4a5460,0,H+top+j*4+2,0,W*a,4,D*a);
            trim(0,H+top+j*4+4,0,W*a,D*a,kind==='hotel'?amber:ice);
          }
          if(kind==='spire'){
            beam(g,ice,[0,H+top+9,0],[0,H+top+36,0],.38);
            put(g,sphereLow,red,0,H+top+36,0,.62,.62,.62)
          }
        }
        block(g,0,top,0,w,17,d+1.12,office[k],office[(k+1)%4]);trim(0,top+17,0,w,d+1.77,lit);
        signHeight=top+12.43;
      }
    }
    box(g,ink,0,signHeight,d*.5-.49,signWidth+.16,signWidth*.225,4.5);
    if(!['citic','television'].includes(kind)&&signHeight>15){
      for(const t of S)box(g,slate,t*signWidth*.31,signHeight-4,front-.36,.42,8.61,.46)
    }
    nameplate(g,label,w,d+2.8,signHeight,side,signWidth);
    if(!['citic','television','diplomatic','wall','observatory','medical','civic'].includes(kind)){
      const x=side*(w*.424),z=front+3.75;
      const color=kind==='store'||kind==='silk'||kind==='station'||kind==='theatre'?red:s<14500?cream:ice;
      const text=cn.replaceAll(' ','').slice(0,6);
      const marque=art(144,512,(c,W,H)=>{
        fill(c,W,H,['#393749','#151927','#18131a']);
        c.fillStyle=color===red?'#ff5e41':color===cream?'#ffe6ac':'#d0edff';
        c.strokeStyle=c.fillStyle;c.lineWidth=3;c.strokeRect(5,5,W-10,H-10);
        c.font='bold '+min(101,floor(428/text.length))+'px "Microsoft YaHei"';
        c.shadowBlur=11;c.shadowColor=c.fillStyle;c.textAlign='center';c.textBaseline='middle';
        for(let j=0;j<text.length;j++)c.fillText(text[j],W/2,33+(j+.5)*446/text.length)
      });
      box(g,ink,x,11.5,z,.64,12.37,3.77);
      poster(g,marque,x+side*.34,11.5,z,3.43,12.2,side*PI/2);
      for(const dY of [6.7,15.3])box(g,slate,x,dY,front+1.3,.29,.29,3.5);
      box(g,color,x,11.5,z+1.94,.37,12.4,.11)
    }
    const x=station(g,s,side,w,d,setback);
    add(s,side,w+max(12,w*abs(api.at(s).curve)*x));
    glow(s,side*(x-front-1),signHeight,14,lit,.142);
  }
  // Distinct parcel boundaries on opposite sides of the road. Street frontage
  // steps down on the approach to the clock towers and the two CBD landmarks.
  function neighbourhood(s){
    return s<11100?0:s<12220?1:s<13900?2:s<14870?3:s<15700?4:s<16650?5:s<18400?6:s<19350?7:s<20140?8:s<21470?9:10;
  }
  const districts=[
    [18,37,[0,1,5,6],0xffcf85],[19,49,[0,1,2,4,6],0xe6d3ac],[13,29,[0,1,2,3],0xf2b36a],
    [11,26,[1,2,5],0xecbd7e],[23,42,[2,3,4,5],0xffdca5],[25,68,[3,4,6,7],0xdddeed],
    [21,87,[4,6,7,5],0x9dccf2],[28,90,[6,7,5,4],0xcff6ff],[17,43,[1,5,0,6],0xffbb81],
    [19,52,[0,3,4,6],0x91bcff],[22,80,[7,4,5,1],0x97d4ff]
  ];
  const transition=[[12850,13032],[13580,14087],[14387,14610],[16910,17104],[17315,17628],[17674,17985],[21125,21387]];
  function infill(s,side,w,d,district){
    const [lo,hi,styles,edge]=districts[district],g=G();
    const k=pick(styles),F=fronts[k],D=pick(office),r=rand();
    const raw=rr(lo,hi),low=transition.some(([a,b])=>s>=a&&s<=b)||(side===1&&s>14500&&s<15500);
    const H=low?rr(9,16):raw,street=H<30?5.08:6.05;
    const metal=k<3?0x715344:0x324053,roof=k<3?0x302523:0x1d2739;
    const front=d/2,angle=api.at(s).curve;
    block(g,0,.33,0,w,street,d,lobby[k%3],lobby[(k+district)%3]);
    trim(g,0,street,0,w+1.1,d+1.37,.56,metal);
    trim(g,0,street+.299,0,w+1.25,d+1.4,.095,edge);
    if(r<.23&&H>22){
      const split=rr(.39,.58);
      for(let j=0;j<=1;j++){
        const W=w*(j?1-split:split),x=j?(w-W)/2:(W-w)/2,top=H*(j?1:rr(.55,.91));
        block(g,x,street+.26,0,W,top,d-.51,j?D:F,j?F:D);
        trim(g,x,street+top+.36,0,W,d,.22,j?edge:silver);
        box(g,metal,x+W*.45,street+top/2,front-.021,.29,top,.69)
      }
    }else if(r<.46&&H>27){
      const split=rr(.36,.72);
      block(g,0,street+.25,0,w,H*split,d,F,D);
      trim(g,0,street+H*split+.37,0,w+.55,d+.55,.187,edge);
      const W=w*rr(.62,.85);
      block(g,0,street+H*split+.32,0,W,H*(1-split),d*.91,D,F);
      trim(g,0,street+H+.39,0,W+.36,d*.91+.32,.325,edge);
      for(const t of S)box(g,metal,t*W/2,street+H*(1+split)/2,d*.45,.44,H*(1-split),.5)
    }else{
      block(g,0,street+.2,0,w,H,d,F,D);
      const top=street+H+.29;
      trim(g,0,top,0,w+.63,d+.48,.224,edge);
      box(g,roof,0,top+1.19,0,w*.845,2.25,d*.868);
      if(k<4){
        const n=ceil(w/8.7);
        for(let i=0;i<=n;i++){
          const x=w*(i/n-.5);
          box(g,metal,x,street+H/2,front+.24,.6,H,.49);
          if((i+k)%2===0)box(g,bronze,x+.14,street+H*.5,front+.49,.12,H,.09)
        }
      }else{
        const levels=H>=48?4:2;
        for(let j=1;j<levels;j++){
          const y=street+j*H/levels;
          trim(g,0,y,0,w+.333,d+.333,.47,slate);
          if((j+district)%3===0)trim(g,0,y+.32,0,w+.41,d+.41,.089,edge)
        }
        if(k===7||district===6)for(const t of S)box(g,0x638aab,t*w*.499,street+H/2,front+.04,.19,H,.247);
      }
    }
    const left=pick([.25,0,-.17])*w;
    if(district!==2&&district!==3&&district!==4&&w>22&&H>17){
      if((district<=1||district===8)&&rand()>.48){
        const hh=min(H*.76,16),ww=.75*hh;
        const col=district===1?0xffddaa:0xff6b59;
        const id=pick(district===0?[0,2]:district===1?[2,3]:[4,5]);
        const x=side*(w*.5+.73);
        box(g,ink,x,street+hh*.56,0,.78,hh+.58,ww+.62);
        poster(g,films[id],x+side*.412,street+hh*.56,0,ww,hh,side*PI/2);
        box(g,col,x,street+hh*.56,ww*.5+.39,.29,hh,.11);
        poster(g,films[id],side*w*.26,street+hh*.56,front+.69,ww,hh);
      }else if(district>=5&&district<=8&&!low){
        const c=pick(district===6?[0x337dc7,0x458fbd,0x4ec6d5]:[0xc28148,0x9b99e1,0x589cd7]);
        const count=pick([2,3,5]);
        for(let i=0;i<count;i++){
          box(g,c,side*(w/2+.046),H*.446+street,front-.92-.81*i,.153,H*.847,.241);
          box(g,c,side*(w/2-1.08-.74*i),H*.446+street,front+.46,.23,H*.847,.139)
        }
      }
    }
    if(w>26){
      const n=rr(.24,.42)*w;
      box(g,0x1e2029,left,3.95,front+1.72,n,.43,3.72);
      box(g,edge,left,3.86,front+3.64,n,.124,.096);
      for(const t of S)box(g,metal,left+t*(n*.5-.4),1.82,front+3.11,.22,3.64,.25);
    }
    const x=station(g,s,side,w,d,rr(0,4));
    if(w>34)glow(s-side*left,(x-front-3.52)*side,3.9,5.86,edge,.21);
    if(!low&&rand()<.24&&(abs(angle)<.0045||side*angle<0)){
      for(const t of S){
        const ds=t*w*.371;
        api.place(pick(treeVariants),s+ds,side*21.4,rand());
      }
    }
  }
  function trim(g,x,y,z,w,d,H,c){box(g,c,x,y,z,w,H,d)}
  for(const side of S){
    const bounds=occupied(side).sort((a,b)=>a[0]-b[0]);
    let begin=10303;
    for(const [to,next] of [...bounds,[22608,22610]]){
      for(let start=begin;start<to-22;){
        const district=neighbourhood(start),k=side*api.at(start).curve;
        const value=rr(.78,1.22)*(district===6?51:district<3?40:47);
        const length=to-start>value+25?value:to-start;
        const w=length*(1-max(0,min(.47,k*37)))-rr(3,7);
        if(w>13)infill(start+length/2,side,w,rr(17,29),district);
        start+=length;
      }
      begin=max(begin,next);
    }
    // An independent second tier leaves breathing room around the silhouettes
    // of the railway station, the observatory and the CBD.
    for(let s=10350+rr(0,37);s<22590;s+=rr(59,86)){
      if((s>13705&&s<14630)||(side===-1&&s>16850&&s<18421)||(side===1&&((s>12926&&s<13210)||(s>14500&&s<15650))))continue;
      const typ=neighbourhood(s),g=G(),[lo,hi,styles,edge]=districts[typ];
      const W=rr(29,49),D=rr(23,38),x=side*rr(82,105);
      if(!api.clear(s,x,54))continue;
      const H=rr(hi*1.06,hi*1.84),F=pick(glassTower);
      block(g,0,0,0,W,H,D,F,pick(glassTower));
      const levels=H>81?2:1;
      for(let i=1;i<=levels;i++)trim(g,0,H*i/levels,0,W+.22,D+.22,.159,i===levels?edge:metalColor(typ));
      const crown=rr(.52,.94);
      box(g,0x252738,0,H+1.45,0,W*crown,2.56,D*crown);
      if(H>96){
        const x=W*.327,y=H+rr(6,12);
        beam(g,silver,[x,H,0],[x,y,0],.095);
        box(g,red,x,y,0,.26,.36,.26)
      }
      api.place(g,s,x,rr(-.11,.19));
    }
  }
  function metalColor(k){return k<=3?0x855a39:0x4a687e}
  // Luminous underground entrances mark the change of neighbourhood.
  const stops=[[10437,-1,'王府井','WANGFUJING'],[12192,1,'东单','DONGDAN'],[14016,1,'建国门','JIANGUOMEN'],
    [15864,-1,'永安里','YONGANLI'],[17419,1,'国贸','GUOMAO'],[19592,-1,'大望路','DAWANGLU'],
    [20972,1,'四惠','SIHUI']];
  for(const [s,t,cn,en] of stops){
    const g=G(),label=sign(cn,en,'#edf9ff','#12466e');
    box(g,0x1b3146,0,.35,0,11,.7,4.23);
    for(let j=-2;j<=2;j++)for(const u of S)box(g,silver,j*2.5,2.73,u*2.07,.115,5.22,.115);
    for(const k of [-1,1]){
      const roof=box(g,k<0?0x3c607a:0x295579,0,5.75,k*1.36,11.3,.238,2.86);
      roof.rotation.x=k*.33;
      box(g,ice,0,5.38,k*2.76,11.4,.119,.193);
    }
    poster(g,label,0,4.23,2.138,9.6,2.14);
    box(g,0xae2c2e,t*5.34,4,0,.24,2.86,4.03);
    poster(g,label,t*5.481,4.2,0,4.08,1.15,t*PI/2);
    box(g,silver,-6.62,3.41,0,.137,6.82,.169);
    box(g,0x1674b9,-6.62,6.73,0,1.55,1.62,.7);
    box(g,0xdd3640,-6.62,5.89,0,1.52,.21,.73);
    api.place(g,s,t*17.77,-t*PI/2);
    glow(s,t*15.62,4.63,4.56,ice,.27)
  }
}
