const locations=[
  {name:"长安街",region:"北京",latin:"BEIJING",tag:"华灯夜赛",half:11,laps:5,fog:0x313751,density:.00385,sky:'beijing',horizon:.123,
    road:[[0,0],[0,-225],[0,-400],[5,-510],[60,-594],[183,-618],[361,-608],[456,-547],[476,-443],[415,-320],[423,-231],[535,-149],[724,-117],[807,-31],[805,74],[727,167],[605,184],[421,157],[332,190],[240,278],[102,283],[18,227],[0,141]]},
  {name:"椰梦长廊",region:"三亚",latin:"SANYA",tag:"晴日海湾",half:8,laps:5,fog:0xb1ddfa,density:.0026,sky:'sanya',horizon:.181,
    road:[[0,0],[0,-180],[0,-335],[39,-478],[159,-579],[290,-575],[407,-471],[548,-453],[667,-515],[757,-507],[813,-426],[757,-312],[708,-228],[748,-80],[719,26],[557,59],[447,112],[374,218],[272,288],[174,265],[127,172],[27,112]]},
  {name:"雾峰山",region:"群马",latin:"GUNMA",tag:"落日山道",half:6.3,laps:4,fog:0xa6979e,density:.0041,sky:'pass',horizon:.295,
    road:[[0,0,15],[0,-123,15],[41,-216,20],[41,-310,27],[111,-364,34],[226,-375,40],[276,-344,42],[259,-304,45],[168,-281,49],[112,-236,53],[134,-190,57],[211,-187,61],[296,-219,63],[371,-209,67],[441,-288,74],[464,-402,80],[557,-460,88],[655,-438,91],[676,-386,93],[601,-337,94],[543,-285,94],[551,-207,92],[636,-193,88],[721,-248,83],[782,-217,78],[787,-150,74],[703,-80,67],[601,-55,62],[525,-98,56],[460,-87,51],[455,-37,47],[557,35,42],[555,96,39],[494,117,36],[358,57,31],[245,73,25],[131,141,19],[39,113,15]]}
];
function makeTrack(index){
  const data=locations[index],path=new THREE.CatmullRomCurve3(data.road.map(([x,z,y])=>new THREE.Vector3(x,y||0,z)),true,'centripetal');
  path.arcLengthDivisions=9000;
  const length=path.getLength(),N=Math.ceil(length),pts=path.getSpacedPoints(N),table=[];
  const atI=i=>pts[(i+N)%N];
  const turn=(a,b)=>Math.atan2(Math.sin(b-a),Math.cos(b-a));
  for(let i=0;i<N;i++){
    const a=atI(i-1),b=atI(i+1),d=b.clone().sub(a).normalize();
    table.push({yaw:Math.atan2(-d.x,-d.z),pitch:Math.asin(d.y),curve:0});
  }
  for(let i=0;i<N;i++)table[i].curve=-turn(table[(i+N-5)%N].yaw,table[(i+5)%N].yaw)*N/(10*length);
  const at=(s,offset=0)=>{
    let f=(((s%length)+length)%length)*(N/length),a=Math.floor(f)%N,b=(a+1)%N,k=f-Math.floor(f),l=1-k,A=table[a],B=table[b];
    let yaw=A.yaw+turn(A.yaw,B.yaw)*k;
    return {x:pts[a].x*l+pts[b].x*k+Math.cos(yaw)*offset,y:pts[a].y*l+pts[b].y*k,z:pts[a].z*l+pts[b].z*k-Math.sin(yaw)*offset,yaw,pitch:A.pitch*l+B.pitch*k,curve:A.curve*l+B.curve*k};
  };
  function clear(s,off,r){const p=at(s,off);for(let i=0;i<N;i+=6){const q=pts[i];if((p.x-q.x)**2+(p.z-q.z)**2 < r*r)return false}return true}
  return {...data,index,length,at,pts,clear};
}

