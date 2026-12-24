// RUSH: all dimensions in metres.  The shell is lofted around real wheel openings.
function createCar(type, color, hero=true) {
  const T=THREE, root=new T.Group(), ex=type==='ex', retro=type==='retro', gt=!retro&&!ex;
  const PI=Math.PI, TAU=PI*2, {sin,cos,abs,max,min,sqrt}=Math;
  const night={value:0}, tint = new T.Color(color||'#ffb716'), paint=tint.getHex();
  const dark=0x131826,black=0x090c13, rubber=0x1c1e24,steel=0x667484,silver=0xb5c2d2;
  const side=T.DoubleSide, common={vertexColors:true, side}, bags={}, materials={}, palette=new Map();
  const basic=()=>new T.MeshBasicMaterial(common);
  const body=(glass=false)=>{
    // Analytic reflection bands keep gloss legible as the chase camera swings.
    const mat=new T.MeshPhongMaterial({...common,shininess:glass?95:58,specular:glass?0x4a5f73:0x78767a});
    mat.customProgramCacheKey=()=>glass?'rush-glass':'rush-paint';
    mat.onBeforeCompile=s=>{
      s.uniforms.uNight=night;
      s.vertexShader='varying vec3 vCarPosition;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvCarPosition = position;');
      s.fragmentShader='uniform float uNight; varying vec3 vCarPosition;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`
        vec3 rv=inverseTransformDirection(reflect(-normalize(vViewPosition),normal),viewMatrix);
        float fres=pow(1.0-clamp(dot(normal,normalize(vViewPosition)),0.0,1.0),2.45);
        float y=rv.y + .037*sin(8.*rv.x+5.*rv.z) + .014*sin(29.*rv.x);
        vec3 cool=mix(vec3(.38,.68,1.),vec3(.08,.17,.48),uNight);
        vec3 lit=mix(vec3(1.,.98,.9),vec3(.44,.59,1.),uNight);
        vec3 env=mix(vec3(.033,.046,.067),mix(lit,cool,smoothstep(.09,.88,y)),smoothstep(.055,.14,y));
        env+=lit*(1.-smoothstep(.002,.026,abs(y-.008)))*.7;
        env+=lit*.18*(1.-smoothstep(.001,.016,abs(y+.22)));
        float stripe=1.-smoothstep(.01,.065,abs(rv.x+.5*rv.z-.18));
        env+=stripe*(.26+.48*uNight)*vec3(.85,.87,1.);
        env+=.22*vec3(.65,.84,1.)*(1.-smoothstep(.014,.037,abs(rv.x+.22*rv.z-.27)));
        #ifdef USE_ENVMAP
        env*=.44;
        #endif
        ${glass?`
          outgoingLight=(outgoingLight*.25+env*(.12+.26*fres))*(.38+.62*smoothstep(.79,1.42,vCarPosition.y))+vec3(.002,.004,.009);
        `:`
          float ground=.31+.69*smoothstep(.03,.77,vCarPosition.y);
          float waist=1.-.12*exp(-abs(vCarPosition.y-.58)*13.);
          float hi=1.-smoothstep(.002,.012,abs(vCarPosition.y-.54));
          outgoingLight=outgoingLight*.76+diffuseColor.rgb*(.16-.035*uNight+env*.26)+env*(.043+.54*fres);
          float flank=smoothstep(.8,.96,abs(vCarPosition.x));
          float sill=1.-.48*flank*exp(-abs(vCarPosition.y-.782)*17.);
          float valance=smoothstep(1.93,2.15,vCarPosition.z);
          float lip=1.-valance*.51*exp(-abs(vCarPosition.y-.576)*22.);
          float reflector=1.-smoothstep(.003,.025,abs(vCarPosition.y-.395));
          outgoingLight*=ground*waist*sill*lip;
          outgoingLight+=valance*reflector*diffuseColor.rgb*.106;
          outgoingLight+=.016*hi*diffuseColor.rgb;
        `}
        #include <opaque_fragment>
      `);
    };
    return mat;
  };
  materials.p=body(); materials.g=body(true);
  materials.m=new T.MeshPhongMaterial({...common, shininess:27, specular:0x343438});
  materials.b=new T.MeshLambertMaterial(common);
  materials.f=basic(); materials.t=basic(); materials.fire=basic();
  const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
  const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]];
  const unit=a=>{const k=1/(sqrt(dot(a,a))||1);return a.map(x=>x*k)};
  const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const lerp=(a,b,t)=>a+(b-a)*t;
  const mix=(a,b,t)=>a.map((v,i)=>lerp(v,b[i],t));
  const range=(n,fn)=>Array.from({length:n},(_,i)=>fn(i));
  function meshOf(key){
    const d=bags[key], g=new T.BufferGeometry();
    for(const [k,arr] of Object.entries(d))g.setAttribute(k,new T.Float32BufferAttribute(arr,3));
    const mesh=new T.Mesh(g,materials[key]); mesh.name=key;
    mesh.castShadow=key==='p'||key==='m'||key==='g';
    return mesh;
  }
  function tri(k,c,a,b,d,na,nb,nd) {
    const data=bags[k]||(bags[k]={position:[],normal:[],color:[]});
    if(!palette.has(c))palette.set(c,new T.Color(c).toArray());
    const rgb=palette.get(c);
    if(!na)na=nb=nd=unit(cross(sub(b,a),sub(d,a)));
    data.position.push(...a,...b,...d);
    data.normal.push(...na,...nb,...nd);data.color.push(...rgb,...rgb,...rgb);
  }
  function q(k,c,a,b,d,e){tri(k,c,a,b,d);tri(k,c,a,d,e)}
  function grid(k,c,rows,smooth=true) {
    const n=rows.length-1,m=rows[0].length-1;
    const normals=smooth&&rows.map((row,i)=>row.map((p,j)=>unit(cross(
      sub(rows[min(n,i+1)][j],rows[max(i-1,0)][j]),
      sub(row[min(m,j+1)],row[max(j-1,0)])))));
    for(let i=0;i<n;i++)for(let j=0;j<m;j++){
      const a=rows[i][j],b=rows[i+1][j],d=rows[i+1][j+1],e=rows[i][j+1];
      if(!smooth){q(k,c,a,b,d,e);continue}
      const A=normals[i][j],B=normals[i+1][j],D=normals[i+1][j+1],E=normals[i][j+1];
      tri(k,c,a,b,d,A,B,D);tri(k,c,a,d,e,A,D,E);
    }
  }
  function prism(k,c,front,back) {
    for(let i=1;i<front.length-1;i++){
      tri(k,c,front[0],front[i],front[i+1]);tri(k,c,back[0],back[i+1],back[i]);
    }
    for(let i=0;i<front.length;i++){
      const j=(i+1)%front.length;
      q(k,c,front[i],front[j],back[j],back[i]);
    }
  }
  function box(k,c,x,y,z,w,h,d){
    const rect=a=>[[x-w/2,y-h/2,a],[x+w/2,y-h/2,a],[x+w/2,y+h/2,a],[x-w/2,y+h/2,a]];
    prism(k,c,rect(z-d/2),rect(z+d/2));
  }
  function line(k,c,points,r){
    for(let i=1;i<points.length;i++){
      const a=points[i-1],b=points[i],v=unit(sub(b,a)),l=unit(cross(v,abs(v[1])<.93?[0,1,0]:[0,0,1])),u=cross(v,l);
      const face=p=>range(4,j=>p.map((x,h)=>x+r*(l[h]*cos(j*PI/2)+u[h]*sin(j*PI/2))));
      const A=face(a),B=face(b);
      for(let j=0;j<4;j++)q(k,c,A[j],B[j],B[(j+1)%4],A[(j+1)%4]);
    }
  }
  function face(k,c,z,pts,depth=0){
    const v=pts.map(([x,y])=>[x,y,z]);
    if(depth)prism(k,c,v,v.map(([x,y])=>[x,y,z+depth]));
    else for(let j=1;j<pts.length-1;j++)tri(k,c,v[0],v[j],v[j+1]);
  }
  function ring(k,c,x,y,z,rOuter,rInner,n=20,sy=1,z2=z){
    const at=(r,a,h)=>[x+r*cos(a),y+sy*r*sin(a),h];
    for(let j=0;j<n;j++){
      const a=TAU*j/n,b=TAU*(j+1)/n;
      q(k,c,at(rOuter,a,z),at(rOuter,b,z),at(rInner,b,z2),at(rInner,a,z2));
    }
  }
  const fz=ex?-1.38:retro?-1.36:-1.34,rz=ex?1.39:retro?1.29:1.34;
  const radius=ex?.37:retro?.338:.36, gap=radius+.048;
  // z, half-width, sill of glass, crown of shell, half-width at top of glass.
  const profile=ex?[
    [-2.22,.842,.51,.535,.59],[-2.135,.913,.56,.57,.642],[-1.916,.98,.71,.673,.646],
    [-1.56,1.004,.834,.756,.662],[-1.34,1.008,.852,.794,.674],[-1.12,.993,.84,.849,.69],
    [-.5,.946,.812,1.15,.636],[-.253,.944,.81,1.257,.627],[-.095,.948,.814,1.285,.626],
    [.32,.97,.839,1.282,.62],[.53,.986,.852,1.252,.607],[.91,1,.874,1.121,.60],
    [1.37,1.035,.925,.967,.616],[1.74,1.028,.935,.961,.643],[2.04,.993,.918,.937,.665],[2.185,.929,.849,.889,.69]
  ]:retro?[
    [-2.17,.83,.702,.72,.651],[-2.091,.907,.735,.765,.675],[-1.55,.932,.775,.811,.697],
    [-.993,.918,.831,.855,.70],[-.93,.914,.835,.868,.705],[-.297,.904,.855,1.367,.695],
    [-.229,.903,.858,1.405,.692],[.075,.906,.86,1.416,.692],[.65,.915,.869,1.397,.692],
    [.768,.916,.871,1.375,.688],[1.68,.932,.879,.925,.706],[1.801,.927,.874,.897,.706],
    [2.12,.889,.858,.885,.693],[2.174,.86,.835,.852,.679]
  ]:[
    [-2.204,.837,.615,.646,.634],[-2.104,.925,.682,.709,.648],[-1.891,.978,.763,.765,.669],
    [-1.55,.996,.855,.826,.677],[-1.32,.999,.865,.856,.694],[-1.037,.975,.86,.892,.705],
    [-.938,.964,.858,.922,.698],[-.545,.952,.859,1.222,.65],[-.302,.949,.86,1.344,.632],
    [-.145,.953,.868,1.377,.634],[.24,.968,.874,1.387,.64],[.59,.98,.884,1.351,.637],
    [.76,.992,.895,1.295,.625],[1.231,1.015,.93,1.076,.635],[1.501,1.018,.942,.972,.672],
    [1.81,1.003,.939,.961,.686],[2.097,.967,.925,.955,.71],[2.195,.91,.86,.899,.718]
  ];
  function section(z){
    for(let j=1;j<profile.length;j++)if(z<=profile[j][0]){
      const a=profile[j-1],b=profile[j];
      return mix(a,b,(z-a[0])/(b[0]-a[0]));
    }
    return profile[profile.length-1];
  }
  const fw=ex?[-1.12,-.253]:retro?[-.93,-.297]:[-.938,-.302];
  const rw=ex?[.53,1.37]:retro?[.768,1.68]:[.59,1.501];
  const sideA=ex?-1:retro?-.836:-.812, sideB=ex?.53:retro?1.298:1.101;
  const zmin=profile[0][0],zmax=profile[profile.length-1][0];
  const ends=[fz,rz], cut=[sideA,sideB,...fw,...rw,.41,.473];
  const samples=profile.map(a=>a[0]).concat(cut);
  const nc=hero?16:8;
  for(const center of ends)for(let j=0;j<=nc;j++)samples.push(center+gap*cos(PI*j/nc));
  const stations=[...new Set(samples.map(n=>Math.round(n*100000)/100000))].sort((a,b)=>a-b);
  const sweep=(key,c,zs,f,smooth=true)=>grid(key,c,zs.map(z=>f(...section(z))),smooth);
  const interval=(a,b)=>stations.filter(z=>z>=a-.000001&&z<=b+.000001);
  function roof(z,v,lift=0) {
    const [,w,s,t,r]=section(z);
    return [r*v,t-(retro?.024:.039)*v*v+lift,z];
  }
  const cGlass=0x111c29;
  for(const [a,b,k] of [[zmin,fw[0],'p'],[...fw,'g'],[fw[1],rw[0],ex?'g':'p'],[...rw,'g'],[rw[1],zmax,'p']]){
    const glass=k==='g', h=glass?.935:1;
    sweep(k,glass?cGlass:paint,interval(a,b),z=>[-1,-.7,-.33,0,.33,.7,1].map(x=>roof(z,x*h)));
    if(!glass)continue;
    for(const sign of [-1,1]){
      sweep('b',black,interval(a,b),z=>[roof(z,.935*sign),roof(z,.956*sign)]);
      sweep('p',paint,interval(a,b),z=>[roof(z,.956*sign),roof(z,sign)]);
    }
  }
  const sideSign=[-1,1];
  for(const s of sideSign) {
    const belt=(z,w,h)=>[s*w*.872,h-.005,z];
    const cab=(z,u)=>{const p=section(z);return mix(roof(z,s),belt(z,p[1],p[2]),u)};
    for(const [a,b] of [[zmin,sideA],[sideB,zmax]]){
      sweep('p',paint,interval(a,b),z=>[cab(z,0),cab(z,1)]);
    }
    for(const [a,b] of [[sideA,.41],[.473,sideB]]){
      sweep('g',cGlass,interval(a,b),z=>[cab(z,.105),cab(z,.92)]);
    }
    sweep('m',black,interval(.41,.473),z=>[cab(z,0),cab(z,1)]);
    for(const [a,b] of [[0,.105],[.92,1]])sweep('m',dark,interval(sideA,sideB),z=>[cab(z,a),cab(z,b)]);
    const flare=(z,w,h)=>[s*(w-.023),h+.011,z];
    const edge=(z,w,h)=>[s*w,h-(retro?.041:.062),z];
    sweep('p',paint,stations,(z,w,h)=>[belt(z,w,h),[s*(w*.935),h+.023,z],flare(z,w,h),edge(z,w,h)]);
    const skirt=.169;
    function arch(z,w,hi) {
      const dz=min(abs(z-fz),abs(z-rz));
      const y=dz>gap+.00002?skirt:radius+sqrt(max(0,gap*gap-dz*dz));
      return [s*(w-(y===skirt?.052:.005)),min(hi-.065,y),z];
    }
    for(const [a,b,inset] of [[zmin,fz-gap,false],[fz-gap,fz+gap,true],[fz+gap,rz-gap,false],[rz-gap,rz+gap,true],[rz+gap,zmax,false]]){
      const zs=[a,...stations.filter(z=>z>a+.00002&&z<b-.00002),b];
      const low=(z,w,h)=>inset?arch(z,w,h):[s*(w-.052),skirt,z];
      const mid=(z,w,h)=>{const p=mix(edge(z,w,h),low(z,w,h),.59);p[0]+=s*(inset?.002:.015);return p};
      const seam=(z,w,h)=>{
        const p=mix(edge(z,w,h),mid(z,w,h),.48);
        p[0]+=s*(inset?.002:.009);
        return p;
      };
      sweep('p',paint,zs,(z,w,h)=>[edge(z,w,h),seam(z,w,h),mid(z,w,h)]);
      sweep(retro?'m':'p',retro?dark:paint,zs,(z,w,h)=>[mid(z,w,h),low(z,w,h)]);
      if(inset){
        const A=zs.map(z=>low(...section(z)));
        A.unshift([A[0][0]-s*.047,skirt,a]);A.push([A[A.length-1][0]-s*.047,skirt,b]);
        grid('b',black,A.map(([x,y,z])=>[[x,y,z],[x-.32*s,y,z]]));
        const center=[.591*s,radius,(a+b)/2];
        for(let i=1;i<A.length;i++){
          const inner=([x,y,z])=>[x-.31*s,y,z];
          tri('b',black,center,inner(A[i-1]),inner(A[i]));
        }
        if(hero){
          line('m',retro?black:dark,A,.009);
          const outer=A.map(([x,y,z])=>[x+s*.006,y+.008,z]);
          line(retro?'m':'p',retro?dark:paint,outer,.007);
        }
      }
    }
    const point=(z,y,dx=0)=>[s*(section(z)[1]+dx),y,z];
    const blade=[[-.902,.20],[-.74,.169],[.71,.166],[.895,.265],[.918,.124],[-.883,.11]];
    prism('m',black,blade.map(([z,y])=>point(z,y,-.103)),blade.map(([z,y])=>point(z,y,.015)));
    if(!retro)line('p',paint,[point(-.849,.146,.019),point(.87,.138,.019)],.013);
    if(hero) {
      const sill=y=>-.037*max(0,(.643-y)/.46);
      const edgeLine=(pts,r=.0039)=>line('b',0x262632,pts.map(([z,y])=>point(z,y,sill(y)+.012)),r);
      edgeLine([[-.823,.803],[-.794,.53],[-.732,.241],[.485,.24],[.642,.323],[.684,.782]]);
      line('m',dark,[point(.315,.735,.009),point(.475,.739,.009)],.018);
      if(!retro){
        const filler=range(17,i=>point(1.729+.083*cos(i*TAU/16),.727+.082*sin(i*TAU/16),.011));
        if(s===-1)line('b',0x302d31,filler,.004);
        const sillLine=[point(-.749,.201,-.022),point(.027,.208,-.018),point(.807,.221,-.009)];
        line('m',dark,sillLine,.008);
      }else{
        line('b',black,stations.map(z=>point(z,section(z)[2]-.068,.004)),.021);
        for(const end of ends)box('b',rubber,.811*s,.176,end+gap+.014,.181,.163,.019);
      }
    }
    if(ex||gt){
      const scoop=ex?[[.25,.29],[.787,.679],[.857,.67],[.824,.291]]:[[-.91,.676],[-.73,.608],[-.77,.39],[-.895,.323]];
      const onSide=scoop.map(([z,y])=>point(z,y,.018));
      q('m',black,...onSide);
      line('m',steel,[onSide[0],onSide[1]],.011);
    }
    // Door mirrors
    const mx=retro?.996:1.055, my=retro?.95:.941, mz=ex?-.68:-.598;
    line('m',black,[[.817*s,.846,mz-.072],[s*mx,my,mz]],.031);
    const mirror=[[-.092,-.045],[-.107,.021],[-.046,.067],[.088,.069],[.13,.011],[.088,-.041]];
    prism(retro?'m':'p',retro?dark:paint,mirror.map(([x,y])=>[s*(mx+x),my+y,mz+.033]),mirror.map(([x,y])=>[s*(mx+.69*x),my+.69*y,mz-.114]));
    face('g',0x69738b,mz+.034,mirror.map(([x,y])=>[s*(mx+.88*x),my+y*.79]));
  }
  box('b',black,0,.272,0,retro?1.39:1.51,.28,4.14);
  for(const z of [zmin,zmax]){
    const [,w,h]=section(z);
    const top=[[-w,h-(retro?.041:.062)],[-w+.023,h+.011],[-w*.935,h+.023],[-w*.872,h-.005],...[-1,-.7,-.33,0,.33,.7,1].map(v=>roof(z,v).slice(0,2)),[w*.872,h-.005],[w*.935,h+.023],[w-.023,h+.011],[w,h-(retro?.041:.062)]];
    grid('p',paint,top.map(([x,y])=>[[x,y,z],[x*.948,.168,z]]));
  }
  // Rear valance, recessed lamps, deck, wing and exhaust.
  const red=0xff1428, bright=0xff6451, ruby=0x5b0310, led=0xdcf6ff;
  const RR=zmax,FF=zmin;
  const tail=(k,c,pts,offset=.005,d=0)=>face(k,c,RR+offset,pts,d);
  const rect=(w,y,h)=>[[-w,y-h],[w,y-h],[w,y+h],[-w,y+h]];
  const emblem=(z,y)=>{
    for(const x of [-.036,.001,.038])face('m',silver,z,[[x-.03,y-.026],[x-.008,y-.026],[x+.029,y+.026],[x+.007,y+.026]]);
  };
  const tagY=retro?.66:ex?.472:.496;
  function plate(){
    const w=.239,h=.069;
    tail('m',black,rect(w+.014,tagY,h+.012),.042,-.041);
    tail('m',steel,rect(w,tagY,h),.043);
    tail('b',0x0f1421,rect(w-.006,tagY,h-.006),.044);
    const glyphs=[
      [[0,0],[0,1],[.894,1],[.894,.54],[.04,.54],[.57,.54],[1,0]],
      [[0,1],[0,.1],[.13,0],[.87,0],[1,.1],[1,1]],
      [[1,1],[0,1],[0,.505],[1,.505],[1,0],[0,0]],
      [[0,0],[0,1],[0,.5],[1,.5],[1,1],[1,0]]
    ];
    glyphs.forEach((g,i)=>line('f',0xeaf5ff,g.map(([x,y])=>[(i-1.5)*.088+(x-.5)*.059-.012*(y-.5),tagY+(y-.5)*.074,RR+.046]),.009));
    for(const x of [-.204,.204])ring('m',silver,x,tagY,RR+.047,.007,0,6);
  }
  const nozzles=gt?[-.754,-.608,.608,.754]:retro?[-.693,-.577]:[-.135,0,.135];
  function exhaust(x) {
    const y=ex?.285:.248,r=retro?.052:.068,z=RR+.084;
    ring('m',steel,x,y,RR-.092,r*1.04,r,16,1,z);
    ring('m',silver,x,y,z,r,r*.833,16);
    ring('b',black,x,y,z-.04,r*.847,0,16);
    ring('m',0x2f3540,x,y,z,r*.833,r*.848,16,1,z-.04);
    for(let j=0;j<9;j++){
      const rim=a=>[x+.856*r*cos(a),y+.856*r*sin(a),z+.002];
      const a=rim(TAU*j/9),b=rim(TAU*(j+1)/9),c=[x,y,z+.67+(j%3)*.03];
      const p=mix(a,c,.29),u=mix(b,c,.29);
      q('fire',0xb6fbff,a,b,u,p);
      tri('fire',j%2?0x1c78fe:0x1ccfff,u,p,c);
    }
  }
  if(retro) {
    tail('m',black,rect(.875,.664,.131),.018,-.025);
    tail('m',dark,rect(.892,.353,.122),.055,-.182);
    tail('m',0x070a0e,rect(.872,.331,.035),.057);
    tail('m',black,rect(.845,.207,.057),.013,-.156);
    for(const s of sideSign){
      const lamp=(c,x,y,w,h,k='t')=>box(k,c,s*x,y,RR+.028,w,h,.011);
      box('b',ruby,s*.561,.662,RR+.023,.567,.212,.009);
      lamp(0xbd081f,.563,.616,.543,.076);
      lamp(0xfa970e,.754,.708,.15,.07,'f');
      lamp(0xb3d1dd,.623,.708,.09,.07,'m');
      lamp(0xe01128,.436,.708,.256,.07);
      for(let i=-2;i<=2;i++)box('b',0x541117,s*(.558+i*.093),.659,RR+.036,.004,.187,.003);
      box('m',dark,s*.81,.418,RR-.135,.167,.135,.369);
      box('m',rubber,s*.877,.371,0,.072,.14,1.764);
    }
    const wing=[[-.878,.937,2.037],[.878,.937,2.037],[.893,1.004,2.209],[-.893,1.004,2.209]];
    prism('m',black,wing,wing.map(([x,y,z])=>[x,y-.08,z]));
    line('m',black,[roof(1.645,-.063,.021),roof(1.363,-.369,.021)],.014);
    line('m',rubber,[roof(1.412,-.726,.022),roof(1.278,.124,.022)],.016);
    for(let i=0;i<7&&hero;i++){
      const z=.905+i*.094;
      line('m',0x272837,[-.812,-.41,0,.41,.812].map(u=>roof(z,u,.004)),.0031);
    }
  } else {
    const facade=[[-.915,.797],[-.764,.833],[.764,.833],[.915,.797],[.858,.569],[.49,.54],[-.49,.54],[-.858,.569]];
    tail('m',black,facade,.016,-.059);
    const diffuser=[[-.901,.329],[-.52,.379],[-.43,.377],[.43,.377],[.52,.379],[.901,.329],[.887,.162],[.732,.132],[-.732,.132],[-.887,.162]];
    tail('m',0x171c24,diffuser,.045,-.352);
    const base=[[-.893,.165],[-.753,.117],[.753,.117],[.893,.165],[.793,.174],[-.793,.174]];
    tail('m',black,base,.062,-.18);
    const mouth=gt?.474:.391;
    const intake=[[-mouth,.351],[mouth,.351],[mouth-.07,.197],[-mouth+.07,.197]];
    tail('b',black,intake,.047);
    if(hero){
      for(let i=0;i<4;i++)box('m',0x303641,0,.234+i*.031,RR+.048,mouth*1.69,.0045,.0045);
      line('m',0x394254,[[-.89,.332,RR+.047],[-.49,.38,RR+.047],[.49,.38,RR+.047],[.89,.332,RR+.047]],.006);
    }
    for(let i=-3;i<=3;i++){
      const x=i*(gt?.126:.212);
        const blade=[[1.785,.14],[RR+.095,.097],[RR+.073,.253],[RR-.026,.325]];
      prism('m',black,blade.map(([z,y])=>[x-.011,y,z]),blade.map(([z,y])=>[x+.011,y,z]));
    }
    for(const s of sideSign){
      tail('m',0x100f18,[[.683*s,.401],[.907*s,.548],[.879*s,.335],[.701*s,.343]],.009,-.034);
      tail('t',0x9e0714,[[.715*s,.404],[.859*s,.466],[.848*s,.438],[.726*s,.382]],.011);
      const flank=(z,y,dx=.012)=>[(section(z)[1]+dx)*s,y,z];
      const segments=[RR+.013,RR,ex?2.04:2.097,1.919,1.858];
      grid('m',0x350b18,segments.map((z,j)=>[flank(z,.791),flank(z,[.584,.593,.622,.732,.774][j])]));
      line('t',0xfb0b19,[[s*.829,.76,RR+.026],...segments.slice(0,4).map(z=>flank(z,.761,.016))],.012);
    }
    if(gt){
      tail('m',dark,[[.389,.571],[.291,.404],[-.291,.404],[-.389,.571]],.016);
      for(const s of sideSign){
        tail('m',0x222937,[[s*.821,.367],[s*.481,.393],[s*.315,.417],[s*.367,.403]],.009);
      }
      tail('t',0xb00812,rect(.35,.605,.007),.019);
      for(const s of sideSign)for(const outer of [false,true]) {
        const x=s*(outer?.715:.438),y=outer?.69:.68,r=outer?.125:.103;
        const lens=(k,c,a,b,h)=>ring(k,c,x,y,RR+h,r*a,r*b,hero?32:16);
        lens('m',0x393747,1.096,.982,.022);
        lens('b',ruby,.992,0,.023);
        lens('t',0xd70822,.95,.57,.024);
        lens('t',bright,.832,.72,.025);
        lens('b',0x210614,.56,0,.026);
        lens('t',red,.479,.415,.027);
        lens('m',0x421327,.369,0,.028);
        if(hero)for(let j=0;j<12;j++){
          const a=j*PI/6;
          ring('t',0xffaca1,x+.782*r*cos(a),y+.782*r*sin(a),RR+.028,.0038,0,4);
        }
      }
      emblem(RR+.026,.728);
      // Swan-neck supports and a curved, cambered blade.
      for(const s of sideSign){
        const plate=[[1.728,.946],[1.891,.939],[2.122,1.189],[1.976,1.202]];
        const bracket=dx=>plate.map(([z,y])=>[s*(.525+dx),y,z]);
        prism('m',black,bracket(-.022),bracket(.022));
        box('m',0x252637,.52*s,.969,1.833,.106,.042,.241);
        const endcap=[[1.853,1.207],[1.898,1.259],[2.191,1.303],[2.217,1.158],[2.053,1.142]];
        const cap=dx=>endcap.map(([z,y])=>[s*(1.007+dx),y,z]);
        prism('m',black,cap(-.016),cap(.016));
        line('p',paint,[cap(.018)[1],cap(.018)[2],cap(.018)[3]],.01);
      }
      const airfoil=x=>{
        const y=1.211+.045*x*x;
        return [[x,y+.005,1.883],[x,y-.006,1.969],[x,y+.027,2.167],[x,y-.008,2.167],[x,y-.057,1.961],[x,y-.028,1.882],[x,y+.005,1.883]];
      };
      const wing=range(13,i=>airfoil(i/6-1));
      grid('m',dark,wing,false);
      line('m',black,wing.map(v=>v[2]),.012);
      line('t',0xe2151f,[[-.183,1.221,2.171],[.183,1.221,2.171]],.011);
      for(const s of sideSign)line('b',dark,interval(1.501,RR).map(z=>roof(z,.823*s,.002)),.0037);
      if(hero)for(let i=0;i<6;i++){
        const z=.83+i*.103;
        line('b',0x263344,[-.846,-.7,-.33,0,.33,.7,.846].map(t=>roof(z,t,.003)),.0015);
      }
    }else{
      tail('t',red,rect(.855,.747,.009),.019);
      for(const s of sideSign){
        const strip=[[.147,.705],[.839,.705],[.739,.598],[.572,.598]];
        line('t',red,strip.map(([x,y])=>[s*x,y,RR+.031]),.016);
        line('t',bright,strip.slice(0,3).map(([x,y])=>[s*x,y,RR+.048]),.006);
        line('t',0xb80f22,[[s*.248,.659,RR+.031],[s*.712,.659,RR+.031]],.009);
        for(let i=0;i<7;i++){
          const x=s*(.317+i*.048);
          line('m',0x403642,[[x,.657,RR+.024],[x+.048*s,.611,RR+.024]],.007);
        }
        const fin=interval(rw[0],rw[1]).map(z=>{
          const a=roof(z,.91*s,.013),b=roof(z,1.03*s,.023);
          b[1]+=.051*sin(PI*(z-.53)/.84);
          return [a,b,[section(z)[1]*s*.853,section(z)[2]+.001,z]];
        });
        grid('p',paint,fin);
      }
      emblem(RR+.023,.632);
      for(let i=0;i<7;i++){
        const z=.664+i*.104;
        grid('m',black,[-.856,-.51,0,.51,.856].map(v=>[roof(z-.019,v,.015),roof(z+.069,v,.054),roof(z+.072,v,.009)]),false);
      }
      const lip=range(11,i=>{const x=(i-5)*.185,y=.999-.036*x*x;return [[x,y-.07,2.032],[x,y,2.174],[x,y-.042,2.184],[x,y-.121,2.059]]});
      grid('m',black,lip,false);
    }
  }
  nozzles.forEach(exhaust);plate();
  // Front splitter and lamp clusters.
  const htop=retro?.703:ex?.506:.607;
  const mouth=retro?rect(.422,.548,.107):[[-.456,.467],[.456,.467],[.35,.192],[-.35,.192]];
  face('m',black,FF-.012,mouth,.022);
  if(hero)for(let j=0;j<5;j++){
    const y=retro?.46+j*.041:.217+j*.053;
    box('m',0x353c46,0,y,FF-.014,.69,.011,.012);
  }
  emblem(FF-.023,retro?.555:ex?.482:.542);
  for(const s of sideSign) {
    const front=(k,c,d,pts)=>face(k,c,FF-d,pts.map(([x,y])=>[x*s,y]),.027);
    if(retro){
      front('m',black,.024,[[.426,.677],[.822,.677],[.822,.447],[.426,.447]]);
      front('f',led,.027,[[.469,.639],[.791,.639],[.791,.49],[.469,.49]]);
      box('m',black,.61*s,.835,-1.982,.394,.17,.245);
      box('p',paint,.61*s,.926,-1.982,.394,.025,.245);
      box('f',led,.61*s,.84,-2.104,.343,.126,.016);
      box('m',dark,0,.331,FF-.017,1.777,.165,.147);
    }else{
      front('m',black,.012,[[.409,.206],[.53,.383],[.819,.434],[.769,.21]]);
      for(let j=0;j<3;j++)box('m',0x323847,.653*s,.25+.042*j,FF-.014,.191,.013,.009);
      const a=[s*.37,htop-.038,FF-.021],b=[s*.831,htop+.008,FF-.016];
      const lowA=[s*.475,htop-.126,FF-.021],lowB=[s*.813,htop-.053,FF-.022];
      q('m',dark,a,b,lowB,lowA);
      const lens=interval(FF,ex?-1.916:-1.891).map(z=>{
        const [,w,h,top]=section(z),u=(z-FF)/.33;
        return [[s*(.364+u*.465),max(top+.007,h+.015),z],[s*(w*.943),h+.033,z]];
      });
      grid('m',black,[[a,b],...lens]);
      line('f',led,[lowA,lowB,b,...lens.map(v=>v[1])],.014);
      for(let j=0;j<3;j++){
        const t=.199+j*.189;
        const start=mix(lens[0][0],lens[0][1],t),end=mix(lens[1][0],lens[1][1],t+.067);
        const left=mix(start,end,.158),right=mix(start,end,.809);
        line('m',0x667c89,[left,right],.023);
        line('f',0xbdeeff,[left,right].map(([x,y,z])=>[x,y+.014,z-.012]),.011);
      }
      line('f',0xb0dffc,[mix(a,lowA,.44),mix(b,lowB,.44)],.014);
      line('m',dark,interval(-1.891,fw[0]).map(z=>roof(z,.74*s,.002)),.003);
    }
  }
  const chin=[[-.728,FF-.054],[.728,FF-.054],[.889,FF+.011],[.941,FF+.27],[-.941,FF+.27],[-.889,FF+.011]];
  prism('m',black,chin.map(([x,z])=>[x,.132,z]),chin.map(([x,z])=>[x,.183,z]));
  // Alloy wheels built as a single instanced design with tires and rotors.
  materials.w=materials.m;
  const N=hero?32:16,R=radius;
  const lathe=(color,profile)=>{
    const rows=range(N+1,j=>profile.map(([x,r])=>[x,r*R*cos(j*TAU/N),r*R*sin(j*TAU/N)]));
    grid('w',color,rows,true);
  };
  const lip=retro?.655:.737;
  lathe(rubber,[[-.166,.61],[-.164,.868],[-.121,.983],[-.086,1],[.097,1],[.135,.985],[.158,.927],[.169,.821],[.163,lip]]);
  lathe(black,[[.164,lip],[.164,lip-.048],[.043,lip-.048],[.043,0]]);
  lathe(silver,[[.162,lip],[.169,lip-.017],[.167,lip-.051]]);
  lathe(0x676c77,[[.121,0],[.121,lip-.126]]);
  lathe(0x272933,[[.167,0],[.166,.194],[.148,.197]]);
  lathe(silver,[[.175,.074],[.174,.094]]);
  const spoke=(a,r,x)=>[x,r*R*cos(a),r*R*sin(a)];
  const count=retro?8:ex?5:6;
  for(let i=0;i<count;i++){
    const a=i*TAU/count;
    for(const b of retro?[0]:[-1,1]){
      const theta=a+b*.185+.083;
      const poly=x=>[spoke(a-.165,.128,x),spoke(a+.165,.128,x),spoke(theta+.046,lip-.035,x),spoke(theta-.046,lip-.035,x)];
      prism('w',retro?0x423c39:0x566070,poly(.138),poly(.164));
      if(hero)line('w',silver,[spoke(a+.138,.179,.166),spoke(theta+.041,lip-.05,.166)],.004);
    }
  }
  if(hero)for(const z of ends)for(const s of sideSign){
    box('m',0xef341d,s*((retro?.75:.83)+.136),R+.025,z+.146,.027,.161,.069);
  }
  const wheel=meshOf('w'), wheels=[];
  for(const z of ends)for(const s of sideSign){
    const pivot=new T.Group(),tire=wheel.clone();
    pivot.position.set(s*(retro?.751:z===fz?.832:.849),R,z);
    tire.scale.x=s; pivot.add(tire); root.add(pivot);
    wheels.push({pivot,tire,front:z===fz});
  }
  let fire;
  for(const key of Object.keys(bags)){
    if(key==='w')continue;
    const mesh=meshOf(key);
    if(key==='fire'){
      fire=mesh;mesh.geometry.translate(0,0,-RR-.086);mesh.position.z=RR+.086;
    }
    root.add(mesh);
  }
  const halo=new T.ShaderMaterial({
    uniforms:{intensity:{value:0}},transparent:true,side,blending:T.AdditiveBlending,depthWrite:false,
    vertexShader:'varying vec2 p; void main(){p=uv-.5;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:'uniform float intensity; varying vec2 p; void main(){float k=max(0.,1.-length(p)*2.); gl_FragColor=vec4(1.,.065,.01,pow(k,3.)*intensity);}'
  });
  const haloGeo=new T.PlaneGeometry(1.33,.617);
  for(const s of sideSign){
    const flash=new T.Mesh(haloGeo,halo);
    flash.position.set(.591*s,.685,RR+.071);root.add(flash);
  }
  root.userData.wheels=wheels;
  root.userData.update=(dist,turn,brake,boost,isNight)=>{
    for(const w of wheels){
      w.tire.rotation.x=-dist/R;
      if(w.front)w.pivot.rotation.y=-turn*.34;
    }
    fire.visible=!!boost;
    if(boost)fire.scale.z=.82+.133*sin(dist*5.1)+.052*sin(7.7*dist);
    night.value=isNight?1:0;
    materials.t.color.setRGB(brake?2.65:1,brake?2.43:1,brake?1.32:1);
    halo.uniforms.intensity.value=(isNight?.78:.27)+(brake?.86:0);
  };
  root.userData.update(0,0,false,false,false);
  return root;
}
