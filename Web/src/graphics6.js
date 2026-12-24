let tracks,looking=0,previewAngle=0,previewS=0,previewX=0,cameraMode=0,quality=true,baseFov=56,tilt=0,boostFX=0,clock3=0;
let smoke=[],smokeTexture,shadowMat,headMat,tailMat,basemap,envFrame=0,skids,camYaw=0;
let camSide=0,camRise=0,camLoad=0,camPitch=0,viewpointS=-100,runningFace=0;
let trailHeat=0,trailDelay=0,trailSlot=0,trailTime=0;
let speedBlur=true,streakPass=null;
// Directional exposure, in screen coordinates. Reconstruct the screen motion
// from the velocity vanishing point, road plane and estimated verge distance.
// Protect the projected body bounds and central sight line, including in drifts.
function motionPass(){
  const postScene=new T.Scene(),eye=new T.OrthographicCamera(-1,1,1,-1,0,1);
  const origin=new T.Vector2(0,0),point=new V(),corners=new V();
  const u={frame:{value:null},focus:{value:new T.Vector2()},bounds:{value:new T.Vector4()},
    scale:{value:new T.Vector2()},shutter:{value:0}};
  const shader=new T.ShaderMaterial({uniforms:u,depthTest:false,depthWrite:false,toneMapped:false,
    vertexShader:`varying vec2 coords;void main(){coords=uv;gl_Position=vec4(position.xy,0.,1.);}`,
    fragmentShader:`uniform sampler2D frame;
      uniform vec2 focus,scale;
      uniform float shutter;
      uniform vec4 bounds;
      varying vec2 coords;
      void main(){
        vec2 pos=coords,ray=pos-focus;
        vec2 diff=max(bounds.xy-pos,pos-bounds.zw);
        float allow=smoothstep(.006,.074,max(diff.x,diff.y));
        float invDepth=max(-ray.y*scale.y,abs(ray.x)*scale.x);
        float edge=smoothstep(.14,.49,length(ray*vec2(1.,.84)));
        float blur=allow*edge*min(.118,shutter*invDepth);
        vec3 sharp=texture2D(frame,pos).rgb;
        if(blur<.001){gl_FragColor=vec4(sharp,1.);return;}
        vec2 span=ray*blur;
        vec3 sum=sharp*1.6;
        float noise=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
        for(int j=0;j<12;j++){
          float k=(float(j)+noise)/12.-.5;
          #if __VERSION__ >= 300
            sum+=textureLod(frame,clamp(pos+span*k,vec2(.0004),vec2(.9996)),0.).rgb;
          #else
            sum+=texture2D(frame,clamp(pos+span*k,vec2(.0004),vec2(.9996))).rgb;
          #endif
        }
        gl_FragColor=vec4(mix(sharp,sum/13.6,.89),1.);
      }`});
  const quad=new T.Mesh(new T.PlaneGeometry(2,2),shader);quad.frustumCulled=false;postScene.add(quad);
  let width=0,height=0,frame;
  return (c)=>{
    if(width!==renderSize.x||height!==renderSize.y){
      frame?.dispose();width=renderSize.x;height=renderSize.y;
      frame=new T.FramebufferTexture(width,height);frame.minFilter=frame.magFilter=T.LinearFilter;
      u.frame.value=frame;
    }
    const rig=heroObjects[0],p=track.at(c.s,c.x),a=p.yaw-c.heading;
    point.set(-Math.sin(a),Math.sin(p.pitch),-Math.cos(a)).multiplyScalar(200).add(camera.position).project(camera);
    u.focus.value.set(.5+.5*clamp(point.x,-.45,.45),.5+.5*point.y);
    let x0=1,y0=1,x1=0,y1=0;
    for(const x of [-1.05,1.05])for(const z of [-2.42,2.42])for(const y of [-.06,1.48]){
      corners.set(x,y,z).applyMatrix4(rig.matrixWorld).project(camera);
      x0=Math.min(x0,corners.x);x1=Math.max(x1,corners.x);
      y0=Math.min(y0,corners.y);y1=Math.max(y1,corners.y);
    }
    u.bounds.value.set(.5+.5*x0,.5+.5*y0,.5+.5*x1,.5+.5*y1);
    const vf=2*Math.tan(camera.fov*PI/360);
    u.scale.value.set(vf*camera.aspect/Math.max(4.3,track.half-Math.abs(c.x)*.62),vf/(cameraMode?3.58:1.9));
    u.shutter.value=c.speed*.0077*clamp((c.speed-20)/53,0,1)*(1+boostFX*.20);
    renderer.copyFramebufferToTexture(origin,frame);
    renderer.render(postScene,eye);
  }
}
function clearTrail(){
  trailHeat=trailDelay=trailSlot=trailTime=0;
  for(const q of smoke)q.visible=false;
}
function softenMist(shader){
  shader.vertexShader='varying float plumeY;\n'+shader.vertexShader.replace(
    'mvPosition.xy += rotatedPosition;',
    'plumeY = rotatedPosition.y; mvPosition.xy += rotatedPosition;');
  shader.fragmentShader='varying float plumeY;\n'+shader.fragmentShader.replace(
    '#include <map_fragment>',
    '#include <map_fragment>\n diffuseColor.a *= smoothstep(-.22,.14,plumeY);');
}
function wheelMist(dt,c,rig){
  // Fresh smoke tapers off after the tyres regain grip. Already released puffs
  // move with the wake for a moment, then disperse in world space.
  const sliding=c.drift&&c.speed>8;
  if(sliding){
    trailTime+=dt;
    trailHeat=Math.max(trailHeat,.83+.17*clamp(trailTime/.84,0,1));
  }else{
    trailTime=0;
    trailHeat=Math.max(0,trailHeat-dt/2.24);
  }
  for(const q of smoke)if(q.visible){
    const m=q.userData;
    m.age+=dt;
    if(m.age>=m.span){q.visible=false;continue}
    const u=m.age/m.span;
    q.position.addScaledVector(m.drift,dt);
    m.drift.multiplyScalar(Math.exp(-3.75*dt));
    q.position.y+=dt*(m.rise+.32*u);
    const size=m.size+2.35*Math.sqrt(m.age)+.8*m.age;
    q.scale.set(size*1.19,size,1);
    q.material.rotation+=m.spin*dt;
    q.material.opacity=m.alpha*(1-u)*(1-u);
  }
  if(trailHeat<=0||c.speed<5){trailDelay=0;return}
  const interval=1/clamp(c.speed*1.03,22,58);
  trailDelay-=dt;
  const intensity=trailHeat*trailHeat*(3-2*trailHeat);
  rig.updateWorldMatrix(true,false);
  const p=track.at(c.s),yaw=p.yaw-c.heading;
  const sin=Math.sin(yaw),cos=Math.cos(yaw);
  while(trailDelay<=0){
    const age=Math.min(-trailDelay,Math.max(0,dt));
    for(const side of [-1,1]){
      const q=smoke[trailSlot++%smoke.length],m=q.userData;
      const spread=side*(.75+Math.random()*.7),push=c.speed*(.28+Math.random()*.09);
      m.age=age;m.span=2.1+Math.random()*.45;m.size=.77+Math.random()*.42;
      m.rise=.43+Math.random()*.36;m.spin=(Math.random()-.5)*1.5;
      m.alpha=(.30+Math.random()*.14)*intensity*clamp(c.speed/30,.52,1);
      m.drift.set(cos*spread-sin*push,push*Math.sin(p.pitch),-sin*spread-cos*push);
      q.position.set(side*(.87+Math.random()*.13),.24+.1*Math.random(),1.68+Math.random()*.18).applyMatrix4(rig.matrixWorld);
      const slipDist=(c.speed-push)*age;
      q.position.x+=sin*slipDist;q.position.z+=cos*slipDist;q.position.y-=Math.sin(p.pitch)*slipDist;
      q.material.rotation=Math.random()*6.28;q.material.opacity=m.alpha;
      const size=m.size+2.35*Math.sqrt(age);
      q.scale.set(size*1.19,size,1);q.visible=true
    }
    trailDelay+=interval;
  }
}
function newRenderer(){
  renderer=new T.WebGLRenderer({canvas:dom('screen'),antialias:true,powerPreference:'high-performance',alpha:false});
  renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;
  renderer.outputColorSpace=T.SRGBColorSpace;
  camera=new T.PerspectiveCamera(50,innerWidth/innerHeight,.12,850);mirror=new T.PerspectiveCamera();
  reflection=new T.WebGLRenderTarget(512,320,{type:T.UnsignedByteType,depthBuffer:true,generateMipmaps:false});
  pmrem=new T.PMREMGenerator(renderer);
  addEventListener('resize',resize);resize();
  const shade=canvasMap(256,512,(ctx,w,h)=>{
    for(const [r,x,y,a] of [[19,24,39,.80],[9,48,61,.82],[3,56,81,.77]]){
      ctx.filter='blur('+r+'px)';ctx.fillStyle='rgba(2,3,7,'+a+')';
      ctx.beginPath();ctx.roundRect(x,y,w-2*x,h-2*y,32);ctx.fill();
    }
  });
  shadowMat=new T.MeshBasicMaterial({map:shade,transparent:true,opacity:.92,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-2});
  smokeTexture=canvasMap(128,128,(ctx,w,h)=>{
    const gr=ctx.createRadialGradient(64,64,0,64,64,64);
    gr.addColorStop(0,'#fff');gr.addColorStop(.32,'#ffffff9e');gr.addColorStop(.7,'#ffffff28');gr.addColorStop(1,'#fff0');ctx.fillStyle=gr;ctx.fillRect(0,0,w,h)
  });
  tailMat=new T.MeshBasicMaterial({map:smokeTexture,transparent:true,color:0xf92311,depthWrite:false,opacity:.24,blending:T.AdditiveBlending});
  headMat=new T.MeshBasicMaterial({map:smokeTexture,transparent:true,color:0x91c5ff,depthWrite:false,opacity:.28,blending:T.AdditiveBlending});
  const mistTexture=canvasMap(128,128,(ctx,w,h)=>{
    // Layer a soft cloud core and wispy edges. Use a fixed seed for the atlas.
    let seed=519;
    const rnd=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
    for(let j=0;j<63;j++){
      let a=rnd()*6.283,r=Math.sqrt(rnd())*38,x=64+Math.cos(a)*r,y=64+Math.sin(a)*r;
      if(!j)x=y=64;
      const grad=ctx.createRadialGradient(x,y,0,x,y,j?8+rnd()*18:61);
      grad.addColorStop(0,j?'rgba(255,255,255,.33)':'rgba(255,255,255,.85)');
      grad.addColorStop(1,'rgba(255,255,255,0)');ctx.fillStyle=grad;ctx.fillRect(0,0,w,h)
    }
  });
  for(let i=0;i<304;i++){
    const q=new T.Sprite(new T.SpriteMaterial({map:mistTexture,transparent:true,color:0xe1e4ec,depthWrite:false}));
    q.material.onBeforeCompile=softenMist;
    q.visible=false;q.userData.drift=new T.Vector3();smoke.push(q)
  }
}
function resize(){
  const k=Math.min(devicePixelRatio||1,2,(quality?2400:1320)/innerWidth);
  renderer.setPixelRatio(k);renderer.setSize(innerWidth,innerHeight,false);renderer.getDrawingBufferSize(renderSize);
  reflection.setSize(Math.ceil(renderSize.x*(quality?.64:.37)),Math.ceil(renderSize.y*(quality?.64:.37)));
  camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();
  dom('speedlines').width=innerWidth;dom('speedlines').height=innerHeight
}
function clearCars(){
  clearTrail();
  if(skids){skids.destroy();skids=null}
  const exceptions=new Set([shadowMat,headMat,tailMat]);
  for(const model of Object.values(models))model.traverse(o=>{if(o.isMesh){exceptions.add(o.material);exceptions.add(o.geometry)}});
  for(const item of heroObjects){
    item.traverse(o=>{
      if(o.geometry&&!exceptions.has(o.geometry))o.geometry.dispose();
      if(o.material&&!exceptions.has(o.material))o.material.dispose()
    });
    item.removeFromParent()
  }
  heroObjects=[];smoke.forEach(q=>{q.visible=false;q.removeFromParent()})
}
function spawnModel(type,color,hero=true){
  const rig=new T.Group(),car=hero&&models[type]?prepareHD(models[type].clone(true),type,color):createCar(type,color,hero);
  const wheels=car.userData.wheels,body=new T.Group();
  for(const child of [...car.children])if(!wheels.some(w=>w.pivot===child))body.add(child);
  car.add(body);rig.body=body;rig.wheels=wheels;
  const shade=new T.Mesh(new T.PlaneGeometry(3.4,6.28).rotateX(-PI/2),shadowMat);
  shade.position.y=.022;rig.add(shade,car);rig.visual=car;
  for(const w of wheels){
    w.side=w.pivot.position.x>0?1:-1;
    w.radius=w.radius||w.pivot.position.y;
    w.rest=w.pivot.position.y;
    w.patch=new T.Mesh(new T.PlaneGeometry(.57,.91).rotateX(-PI/2),shadowMat);
    w.patch.position.set(w.pivot.position.x,.019,w.pivot.position.z);
    w.patch.renderOrder=1;rig.add(w.patch);
  }
  car.traverse(o=>{if(o.isMesh&&o.name==='p'||o.isMesh&&o.name==='g'){o.material.envMap=probe.renderTarget.texture;o.material.combine=T.MixOperation;o.material.reflectivity=o.name==='p'?.165:.4;o.material.needsUpdate=true}});
  if(track.index!==1){
    for(const side of [-1,1])for(const front of [false,true]){
      let spill=new T.Mesh(new T.PlaneGeometry(front?3.7:1.6,front?8.8:3.8).rotateX(-PI/2),front?headMat:tailMat);
      spill.position.set(side*.72,.04,front?-4.7:2.5);rig.add(spill)
    }
  }
  carRoot.add(rig);heroObjects.push(rig);return rig
}
function placeCar(rig,c){
  const p=track.at(c.s,c.x);
  const b=c.body;
  rig.position.set(p.x,p.y+.002,p.z);
  rig.rotation.set(p.pitch,p.yaw,0,'YXZ');
  rig.rotateY(-c.angle);
  if(b){
    rig.body.rotation.set(b.pitch,0,b.roll,'ZXY');
    rig.body.position.set(-b.roll*.34,b.y+Math.abs(b.roll)*.011,-b.pitch*.29);
  }
  const cs=Math.cos(c.angle),sn=Math.sin(c.angle);
  for(const w of rig.wheels){
    // Road tangency is evaluated at each hub, separately from sprung mass.
    const j=(w.front?0:2)+(w.side>0?1:0),a=w.pivot.position;
    const along=-a.z*cs-a.x*sn;
    const ds=along/clamp(1-p.curve*(c.x+a.x),.72,1.32);
    const pavement=track.at(c.s+ds).y-p.y-along*Math.sin(p.pitch);
    const bump=c.springs?c.springs[j].road:0;
    w.pivot.position.y=w.radius-.005+pavement+bump*.26;
    w.patch.position.y=.021+pavement;w.patch.rotation.y=w.front?-c.steer*.22:0;
  }
  rig.visual.userData.update(c.odo??c.s,c.steer,c.braking,c.boost>0,track.index===0);
  return p
}
function showroom(){
  clearCars();previewS=[7914,63,29][track.index];previewX=track.index===0?2.25:1.7;previewAngle=0;
  const p=track.at(previewS,previewX);captureEnv(p);
  let rig=spawnModel(garage[ci].type,colors[paints[ci]]);
  placeCar(rig,{s:previewS,x:previewX,angle:0,steer:-.16,braking:false,speed:0,boost:0});
  previewCam();camera.updateProjectionMatrix()
}
function previewCam(){
  const p=track.at(previewS,previewX),a=p.yaw+previewAngle+[.51,.86,.72][track.index]+Math.sin(clock3*.23)*.024;
  let w=camera.aspect;
  const dist=(track.index===0?6.57:7.15)*Math.max(1,1.7/w);
  camera.position.set(p.x+dist*Math.sin(a),p.y+1.44+.14*Math.sin(clock3*.31),p.z+dist*Math.cos(a));
  camera.fov=37;
  camera.clearViewOffset();camera.lookAt(p.x,p.y+(track.index===0?1.19:1.03),p.z);
  camera.setViewOffset(innerWidth,innerHeight,-innerWidth*(w<1.35?.196:.158),0,innerWidth,innerHeight);
  const nose=track.at(previewS+1.7,previewX),focus=track.at(previewS+16,previewX);
  playerLight.position.set(nose.x,nose.y+.78,nose.z);playerLight.target.position.set(focus.x,focus.y,focus.z);
  lightStreet(previewS);
}
function startingGrid(){
  clearCars();camera.clearViewOffset();camera.aspect=innerWidth/innerHeight;
  const p=track.at(race.player.s,race.player.x);captureEnv(p);
  spawnModel(garage[ci].type,colors[paints[ci]]);
  const types=['gt','ex','retro','gt','ex'],swatches=['#df2a26','#4bd3d3','#ecece5','#3a66eb','#e0981c'];
  for(let i=0;i<race.cars.length-1;i++)spawnModel(types[i],swatches[i],false);
  skids=makeSkids(scene,track);smoke.forEach(q=>scene.add(q));tilt=0;boostFX=0;envFrame=0;camYaw=0;updateCars(0)
}
function updateCars(dt){
  let c=race.player;
  for(let i=0;i<race.cars.length;i++){
    let d=race.cars[i],rig=heroObjects[i],gap=d.s-c.s;
    rig.visible=gap>-13&&gap<330;
    if(rig.visible)placeCar(rig,d)
  }
  let p=track.at(c.s,c.x),fac=clamp(c.speed/83.333,0,1.2),pro=clamp(c.speed/32,.1,1);
  const smooth=(v,val,k)=>lerp(v,val,1-Math.exp(-k*dt));
  boostFX=smooth(boostFX,c.nitro>0?1:c.mini>0?.4:0,c.boost>0?6.2:3.55);
  const load=clamp(c.body.lat/42,-1,1);
  if(dt===0||c.s<viewpointS-12){
    camSide=0;camLoad=0;camPitch=0;camRise=0;camYaw=0;viewpointS=c.s;runningFace=0;
  }
  camLoad=smooth(camLoad,load,5.3);
  camPitch=smooth(camPitch,clamp(c.body.accel/12,-1,1),5.2);
  const speedLens=fac*fac*(2.22-1.22*fac);
  let reach=(cameraMode?9.16:6.48)-(cameraMode?.06:.63)*speedLens+boostFX*.11+camPitch*.12;
  const suspensionY=c.body.y+.64*c.body.pitch;
  camRise=smooth(camRise,suspensionY,12);
  let h=(cameraMode?3.85:2.28)-(cameraMode?.19:.43)*speedLens+camRise-.1*camPitch;
  const ahead=track.at(c.s+15,c.x*.72);
  // The chase rig trails the driver's velocity rather than rotating instantly
  // with each metre of road. Leave room to see the outside rear wheel step out.
  camYaw=smooth(camYaw,(c.heading*.81+c.slip*.23)*pro,7.9);
  camSide=smooth(camSide,clamp(c.vx*.018,-.36,.36),6.5);
  let swing=clamp(Math.sin(camYaw)*reach+camSide-camLoad*.22,-track.half+.52+c.x,track.half-.52+c.x);
  const rearDist=Math.sqrt(Math.max(4,reach*reach-swing*swing));
  const back=track.at(c.s-rearDist,c.x-swing);
  camera.position.set(back.x,back.y+h,back.z);
  let shake=c.hit*.18;
  if(shake>0){camera.position.y+=shake*Math.sin(clock3*92);camera.position.x+=shake*Math.sin(clock3*118)}
  const target=track.at(c.s+6.9,c.x+swing*.86+camLoad*.43);
  camera.lookAt(target.x,p.y+(ahead.y-p.y)*.46+.43-.075*speedLens,target.z);
  tilt=smooth(tilt,clamp(.009*camLoad+c.body.roll*.115+c.slip*.014,-.026,.026)*pro,5.2);
  camera.rotateZ(tilt);
  camera.fov=50.5+(cameraMode?11.8:15.5)*speedLens+boostFX*4.3;camera.updateProjectionMatrix();
  sunAt(p);lightStreet(c.s);
  const a=track.at(c.s+1.9,c.x),b=track.at(c.s+15,c.x);
  if(quality&&dt>0&&Math.abs(c.s-viewpointS)>4.2&&mode==='run'){
    viewpointS=c.s;refreshReflections(p);
  }
  playerLight.position.set(a.x,a.y+.83,a.z);playerLight.target.position.set(b.x,b.y-.1,b.z);
  skids(dt,c,heroObjects[0]);
  wheelMist(dt,c,heroObjects[0])
}
function lightStreet(s){
  if(!world.roadLights)return;
  const warm=s>4600&&s<9300, tunnel=s>330&&s<600||s>14100&&s<14500||s>21465&&s<22335;
  const step=tunnel?19:34.5;
  for(let i=0;i<2;i++){
    const lamp=world.roadLights[i];
    const slot=2*Math.round((s/step-.42-i)/2)+.42+i;
    const loc=track.at(slot*step,(i?1:-1)*(tunnel?4.2:9.1));
    lamp.position.set(loc.x,loc.y+(tunnel?5.7:8.2),loc.z);
    lamp.color.set(warm?0xffbf7c:tunnel?0x6ecdff:0xb7ddff);
    lamp.intensity=tunnel?220:410;
  }
}
function refreshReflections(p){
  // Stagger six side views instead of rendering six extra scenes per frame.
  const face=[0,1,4,5,2,3][runningFace++%6],view=probe.children[face];
  probe.position.set(p.x,p.y+1.26,p.z);probe.updateMatrixWorld(true);
  sky.position.copy(probe.position);
  const before=scene.background,enabled=renderer.shadowMap.autoUpdate;
  renderer.shadowMap.autoUpdate=false;carRoot.visible=false;ground.visible=false;
  scene.background=new T.Color(0x191e2a);
  renderer.setRenderTarget(probe.renderTarget,face);
  renderer.render(scene,view);renderer.setRenderTarget(null);
  scene.background=before;ground.visible=true;carRoot.visible=true;renderer.shadowMap.autoUpdate=enabled;
}
function renderFrame(){
  sky.position.copy(camera.position);
  if(track.index===0){
    mirror.copy(camera);mirror.position.y=-camera.position.y;
    let q=camera.quaternion;mirror.quaternion.set(-q.x,q.y,-q.z,q.w);
    if(mirror.view&&mirror.view.enabled){mirror.view.offsetY*=-1;mirror.updateProjectionMatrix()}
    ground.visible=false;sky.position.copy(mirror.position);
    renderer.shadowMap.autoUpdate=false;renderer.setRenderTarget(reflection);renderer.render(scene,mirror);renderer.setRenderTarget(null);renderer.shadowMap.autoUpdate=true;
    ground.visible=true;sky.position.copy(camera.position)
  }
  if(waterUniform)waterUniform.value=clock3;
  renderer.render(scene,camera);
  if(speedBlur&&quality&&mode==='run'&&race.player.speed>21){
    if(!streakPass)streakPass=motionPass();
    streakPass(race.player)
  }
}
function mapTrack(id){
  let cn=dom(id),ctx=cn.getContext('2d'),w=cn.width,h=cn.height,menu=id==='course';
  ctx.clearRect(0,0,w,h);
  if(!menu){
    const s0=race.player.s,q=track.at(s0),cx=Math.cos(q.yaw),cz=-Math.sin(q.yaw);
    const zoom=clamp(95/Math.max(1,race.player.speed),.97,1.68);
    const to=p=>[w/2+((p.x-q.x)*cx+(p.z-q.z)*cz)*zoom,h*.75+((p.z-q.z)*cx-(p.x-q.x)*cz)*zoom];
    ctx.save();ctx.beginPath();ctx.roundRect(0,0,w,h,65);ctx.clip();
    ctx.lineCap=ctx.lineJoin='round';ctx.beginPath();
    for(let s=Math.max(-42,s0-90);s<=Math.min(track.length,s0+345);s+=1.7)ctx.lineTo(...to(track.at(s)));
    ctx.strokeStyle='#060e21ae';ctx.lineWidth=25;ctx.stroke();ctx.lineWidth=11;ctx.strokeStyle='#fff';ctx.stroke();
    for(let c of [...race.cars].reverse()){
      if(c.s>s0+345||c.s<s0-90)continue;
      let [x,y]=to(track.at(c.s,c.x));ctx.save();ctx.translate(x,y);ctx.beginPath();
      if(c.id===0){ctx.rotate(c.angle);ctx.moveTo(0,-18);ctx.lineTo(12,14);ctx.lineTo(0,8);ctx.lineTo(-12,14);ctx.closePath()}
      else ctx.arc(0,0,7,0,PI*2);
      ctx.lineWidth=4;ctx.strokeStyle='#151d30';ctx.stroke();ctx.fillStyle=c.id===0?'#ddff38':'#ff8143';ctx.fill();ctx.restore()
    }
    ctx.restore();return
  }
  let pts=track.pts.filter((x,i)=>i%8===0),xs=pts.map(p=>p.x),zs=pts.map(p=>p.z);
  let minx=Math.min(...xs),minz=Math.min(...zs),dx=Math.max(...xs)-minx,dz=Math.max(...zs)-minz;
  const scale=Math.min((w-56)/dx,(h-42)/dz);
  const xy=p=>[(p.x-minx-dx/2)*scale+w/2,(p.z-minz-dz/2)*scale+h/2];
  ctx.beginPath();for(let p of pts)ctx.lineTo(...xy(p));
  ctx.lineCap=ctx.lineJoin='round';ctx.strokeStyle='#060e21a1';ctx.lineWidth=menu?13:22;ctx.stroke();
  ctx.lineWidth=menu?6:9;ctx.strokeStyle='#ffffffda';ctx.stroke();
  let start=xy(pts[0]);ctx.fillStyle='#ddff38';ctx.fillRect(start[0]-14,start[1]-5,28,10);
  let end=xy(pts.at(-1));ctx.beginPath();ctx.arc(...end,11,0,2*PI);ctx.fillStyle='#ff6338';ctx.fill();
}
function drawBoost(){
  let cn=dom('speedlines'),ctx=cn.getContext('2d'),w=cn.width,h=cn.height;
  ctx.clearRect(0,0,w,h);if(boostFX<.04||!speedBlur)return;
  ctx.save();ctx.translate(w*.5,h*.4);ctx.scale(w,h);
  for(let j=0;j<42;j++){
    const a=j*2.399,r=.31+((clock3*1.7+j*.439)%1)*.44;
    const grad=ctx.createLinearGradient(r,0,r+.105,0);grad.addColorStop(0,'#8edfff00');grad.addColorStop(1,'#c3f4ff77');
    ctx.save();ctx.rotate(a);ctx.globalAlpha=boostFX*.54;ctx.fillStyle=grad;ctx.fillRect(r,0,.105,.0011);ctx.restore()
  }
  ctx.restore()
}
