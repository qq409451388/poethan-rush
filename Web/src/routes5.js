// Three one-way race stages. Survey points use metres east and north followed
// by preferred bend radius. Each initial approach runs straight towards -Z.
function makeRoute(index, lengths = [22500,22500,21500]){
  const layouts=[
    [
      // Beijing. Airport approach, boulevard grid, elevated ring and riverside finish.
      [0,0],[0,530,315],[186,760,200],[186,1080,122],[518,1080,142],
      [705,1240,160],[715,1500,124],[568,1760,150],[340,1860,112],
      [184,2050,102],[184,2350,103],[596,2350,96],[786,2180,110],
      [1104,2180,131],[1260,2350,105],[1260,2680,112],[1600,2680,119],
      [1750,2500,142],[1750,1580,124],[2680,1580,160],[2805,1810,225],
      [2730,2200,190],[2690,2670,171],[2940,2840,168],[3350,2850,126],
      [3350,2530,103],[3140,2470,121],[3000,2260,139],[3030,2010,103],
      [3300,1820,147],[3650,1820,117],[3650,1460,114],[3440,1300,121],
      [3100,1300,85],[3100,985,89],[2730,985,134],[2560,1230,140],
      [2330,1360,92],[2060,1220,113],[2060,880,92],[1800,880,118],
      [1580,1070,107],[1300,1070,97],[1300,730,114],[1500,555,225],
      [2640,310,310],[2830,455,132],[3220,455,109],[3380,226,156],
      [3720,226,151],[3940,432,163],[3940,854,155],[4220,1100,240],
      [5280,1100]
    ],
    [
      // Sanya. Coastal road tracing three bays, with two long sea-wall causeways.
      [0,0],[0,512,306],[172,705,242],[485,796,179],[660,942,148],
      [710,1170,213],[915,1358,214],[1800,1260,291],[1920,1460,176],
      [1890,1750,189],[2110,1970,176],[2450,1880,181],[2690,1960,140],
      [2860,2190,190],[3120,2360,167],[3470,2370,160],[3670,2510,146],
      [3690,2700,102],[3550,2870,129],[3300,2920,135],[3070,2870,184],
      [2810,3010,132],[2690,3250,184],[1750,3900,246],[1470,3860,123],
      [1250,3950,132],[1190,4160,117],[1260,4380,141],[1490,4530,116],
      [1690,4510,133],[1900,4320,144],[2140,4260,123],[2360,4380,152],
      [2450,4590,160],[2680,4740,115],[2950,4720,181],[3220,4840,146],
      [3450,5070,124],[3680,5110,147],[3980,5000,165],[4240,5080,143],
      [4430,5330,194],[4450,5680,167],[4660,5860,262],[4990,5900,342],
      [5740,6540,236],[5860,6800,159],[6060,6880,196],[6930,6820]
    ],
    [
      // Kirimine. Valley approach, switchbacks, a ridge road, then the descent.
      [0,0],[0,521,198],[104,652,112],[275,712,80],[381,827,97],
      [367,951,64],[240,1010,85],[130,1144,76],[157,1289,58],
      [323,1350,81],[471,1269,62],[633,1314,120],[790,1511,103],
      [961,1550,65],[1124,1434,62],[1124,1260,64],[934,1204,83],
      [774,1036,68],[790,898,59],[955,851,64],[1128,967,101],
      [1288,925,63],[1332,735,65],[1551,655,123],[1670,771,74],
      [1680,972,85],[1542,1171,102],[1545,1346,69],[1710,1518,91],
      [1800,1712,116],[822,1995,191],[758,2126,108],[896,2270,62],
      [1051,2328,91],[1264,2231,145],[1420,2277,73],[1519,2460,71],
      [1730,2508,95],[1927,2365,92],[1952,2160,77],[2127,2085,94],
      [2294,2181,67],[2478,2110,86],[2579,1941,66],[2464,1784,78],
      [2240,1750,71],[2098,1554,114],[2154,1362,81],[2340,1331,80],
      [2511,1487,84],[2685,1470,74],[2762,1294,95],[2650,1115,84],
      [2450,1060,98],[2355,890,103],[2194,810,65],[2110,612,60],
      [2208,455,63],[2410,417,101],[2650,568,182],[3440,1245,258],
      [3435,1552,119],[3580,1660,87],[3800,1590,100],[4010,1770,137],
      [4230,1810,95],[4370,1640,88],[4340,1440,79],[4525,1240,155],
      [5355,1180]
    ]
  ];
  const data=locations[index],goal=Math.round(lengths[index]);
  const lead=[610,505,635][index];
  const way=layouts[index].map(([x,n,r],i)=>[x,i?n+lead:0,r]);
  const {cos,sin,atan2,abs,min,max,hypot,floor,ceil}=Math;
  const turn=(a,b)=>atan2(sin(b-a),cos(b-a));
  // Join surveyed straights with tangent circular arcs, then soften the
  // steering transition by averaging a short interval of the centre line.
  const legs=way.slice(1).map(([x,n],i)=>{
    const dx=x-way[i][0],dz=way[i][1]-n;
    return {a:atan2(dz,dx),length:hypot(dx,dz)}
  });
  const bends=way.map((p,i)=>{
    if(!i||i===way.length-1)return {trim:0,angle:0,r:0};
    const a=legs[i-1],b=legs[i],angle=turn(a.a,b.a),tan=Math.tan(abs(angle)*.5);
    const trim=min(tan*p[2]*(index===1 ? .815 : 1),.485*a.length,.485*b.length);
    return {angle,trim,r:trim/tan};
  });
  const rough=legs.reduce((d,e,i)=>d+e.length-2*bends[i].trim+abs(bends[i].angle)*bends[i].r,0);
  const scale=goal/rough,parts=[];
  let distance=0;
  for(let i=0;i<legs.length;i++){
    const {a,length}=legs[i],corner=bends[i+1],X=way[i][0]*scale,Z=-way[i][1]*scale;
    const t=bends[i].trim*scale,run=(length-bends[i].trim-corner.trim)*scale;
    parts.push({s:distance,x:X+t*cos(a),z:Z+t*sin(a),a,k:0});
    distance+=run;
    if(corner.angle){
      parts.push({s:distance,x:X+(t+run)*cos(a),z:Z+(t+run)*sin(a),a,k:Math.sign(corner.angle)/(corner.r*scale)});
      distance+=abs(corner.angle)*corner.r*scale
    }
  }
  const heights=[[0,17],[365,17],[1320,64],[1800,50],[2950,110],[3700,136],
    [4640,106],[5750,166],[6630,194],[7240,176],[7790,188],[8950,128],
    [9540,111],[10190,130],[11150,82],[11830,58],[12080,58]];
  function elevation(s){
    if(index!==2)return 0;
    s*=12080/goal;
    let i=1;while(i<heights.length-1&&s>heights[i][0])i++;
    const [u,y]=heights[i-1],[v,w]=heights[i];
    return y+(w-y)*(.5-.5*cos(Math.PI*(s-u)/(v-u)));
  }
  const samples=[],arc=[0],V=THREE.Vector3;
  let j=0;
  for(let i=0;i<=goal;i++){
    while(j+1<parts.length&&parts[j+1].s<=i)j++;
    const {s,x,z,a,k}=parts[j],t=i-s;
    samples.push(new V(x+(k?(sin(a+k*t)-sin(a))/k:t*cos(a)),elevation(i),
      z+(k?(cos(a)-cos(a+k*t))/k:t*sin(a))));
  }
  const blend=[22,24,17][index],windowSum=new V(),smooth=[];
  for(let i=0;i<=goal;i++){
    if(i<blend||i>goal-blend){smooth.push(samples[i]);continue}
    if(i===blend)for(let k=0;k<=2*blend;k++)windowSum.add(samples[k]);
    else windowSum.add(samples[i+blend]).sub(samples[i-blend-1]);
    smooth.push(windowSum.clone().multiplyScalar(1/(blend*2+1)));
  }
  // Smoothing shortens the corners slightly. Match the requested horizontal
  // distance while leaving the surveyed mountain elevations unchanged.
  let measured=0;
  for(let i=1;i<=goal;i++)measured+=smooth[i].distanceTo(smooth[i-1]);
  const correction=goal/measured;
  for(let i=1;i<=goal;i++){
    smooth[i].x*=correction;smooth[i].z*=correction;
    arc.push(arc[i-1]+smooth[i].distanceTo(smooth[i-1]));
  }
  const length=arc[goal],N=ceil(length),ds=length/N,pts=[],table=[];
  j=0;
  for(let i=0;i<=N;i++){
    const s=ds*i;
    while(j<goal-1&&arc[j+1]<s)j++;
    pts.push(smooth[j].clone().lerp(smooth[j+1],(s-arc[j])/(arc[j+1]-arc[j])))
  }
  for(let i=0;i<=N;i++){
    const dir=pts[min(i+1,N)].clone().sub(pts[max(0,i-1)]).normalize();
    table.push({yaw:atan2(-dir.x,-dir.z),pitch:Math.asin(dir.y),curve:0})
  }
  for(let i=3;i<=N-3;i++)table[i].curve=-turn(table[i-3].yaw,table[i+3].yaw)/(6*ds);
  function at(s,offset=0){
    const u=max(0,min(N,s/ds)),i=min(N-1,floor(u)),t=u-i,p=pts[i],q=pts[i+1],a=table[i],b=table[i+1];
    const yaw=a.yaw+turn(a.yaw,b.yaw)*t,pitch=a.pitch+(b.pitch-a.pitch)*t;
    const out=s<0?s:s>length?s-length:0,advance=cos(pitch)*out;
    return {x:p.x+(q.x-p.x)*t+cos(yaw)*offset-sin(yaw)*advance,
      y:p.y+(q.y-p.y)*t+sin(pitch)*out,
      z:p.z+(q.z-p.z)*t-sin(yaw)*offset-cos(yaw)*advance,
      yaw,pitch,curve:out?0:a.curve+(b.curve-a.curve)*t}
  }
  const bins=new Map(),cell=(x,z)=>x*65536+z;
  for(let s=-150;s<=length+122;s+=3){
    const p=at(s),key=cell(floor(p.x/64),floor(p.z/64));
    if(!bins.has(key))bins.set(key,[]);
    bins.get(key).push(p)
  }
  function clear(s,off,r){
    if(abs(off)<r)return false;
    const p=at(s,off);
    for(let i=floor((p.x-r)/64);i<=floor((p.x+r)/64);i++)
      for(let j=floor((p.z-r)/64);j<=floor((p.z+r)/64);j++){
        const list=bins.get(cell(i,j));
        if(list)for(const q of list)if((q.x-p.x)**2+(q.z-p.z)**2<r*r)return false
      }
    return true;
  }
  return {...data,index,length,at,pts,clear,open:true,laps:1,road:way.map(([x,n])=>[x*scale*correction,-n*scale*correction])}
}
