const T=THREE,PI=Math.PI,V=T.Vector3;
const clamp=(v,lo,hi)=>Math.max(lo,Math.min(hi,v)),lerp=(a,b,t)=>a+(b-a)*t;
const images={},models={},dom=id=>document.getElementById(id);
let world,track,renderer,camera,reflection,mirror,envRT,probe,pmrem,shadowSun,sky,ground,playerLight,waterUniform,scene,carRoot;
let renderSize=new T.Vector2(1,1),heroObjects=[],lightTexture;
function canvasMap(w,h,draw){
  let cv=document.createElement('canvas');cv.width=w;cv.height=h;
  draw(cv.getContext('2d'),w,h);
  let t=new T.CanvasTexture(cv);t.colorSpace=T.SRGBColorSpace;t.anisotropy=8;return t
}
function tex(src,repeat=false){
  let t=new T.Texture(images[src]);t.colorSpace=T.SRGBColorSpace;t.needsUpdate=true;t.anisotropy=8;
  if(repeat)t.wrapS=t.wrapT=T.RepeatWrapping;
  return t
}
function treePlane(type,w,h){
  let n=['palm','tree','fir'].indexOf(type),g=new T.PlaneGeometry(w,h).translate(0,h*.495,0),uv=g.attributes.uv;
  for(let i=0;i<4;i++)uv.setX(i,(n+.005+.99*uv.getX(i))/3);
  let m=new T.MeshLambertMaterial({map:world.foliage,alphaTest:.45,side:T.DoubleSide,color:track.index===0?0x657b79:track.index===2?0xaba392:0xe8edd8,emissive:track.index===1?0x101307:0x020203});
  return new T.Mesh(g,m)
}
function makeBatch(){
  const bins=new Map(),halos=[],matrix=new T.Matrix4(),norm=new T.Matrix3(),pos=new V(),dir=new V(),base=new T.Matrix4();
  function place(obj,s,off,rot=0,dy=0){
    const p=track.at(s,off);
    base.makeRotationY(p.yaw+rot).setPosition(p.x,p.y+dy,p.z);
    obj.updateMatrixWorld(true);
    obj.traverse(o=>{
      if(!o.isMesh || !o.visible)return;
      const g=o.geometry,m=o.material,att=g.attributes,lit=!m.isMeshBasicMaterial,uv=att.uv,src=att.position,ca=att.color;
      if(!src||!m.color)return;
      const key=[m.map?.id??0,m.side,lit,m.transparent,m.blending,m.opacity,m.alphaTest,m.depthWrite,m.emissive?.getHex()||0,Math.floor(s/(m.map?560:160))].join('.');
      let a=bins.get(key);
      if(!a){
        const mat=m.clone();mat.color.set(0xffffff);mat.vertexColors=true;
        a={mat,lit,p:[],n:[],c:[],u:[],i:[]};bins.set(key,a)
      }
      matrix.multiplyMatrices(base,o.matrixWorld);
      if(lit){if(!att.normal)g.computeVertexNormals();norm.getNormalMatrix(matrix)}
      let start=a.p.length/3,clr=m.color;
      for(let i=0;i<src.count;i++){
        pos.fromBufferAttribute(src,i).applyMatrix4(matrix);a.p.push(pos.x,pos.y,pos.z);
        if(lit){dir.fromBufferAttribute(att.normal,i).applyNormalMatrix(norm);a.n.push(dir.x,dir.y,dir.z)}
        if(m.map)a.u.push(uv?uv.getX(i):0,uv?uv.getY(i):0);
        if(ca)a.c.push(clr.r*ca.getX(i),clr.g*ca.getY(i),clr.b*ca.getZ(i));else a.c.push(clr.r,clr.g,clr.b)
      }
      const ind=g.index?.array;
      if(ind){for(let i=0;i<ind.length;i++)a.i.push(start+ind[i])}
      else{for(let i=0;i<src.count;i++)a.i.push(start+i)}
    })
  }
  function glow(s,x,y,size,c,a){const p=track.at(s,x);halos.push([p.x,p.y+y,p.z,size,new T.Color(c),a])}
  function finish(){
    for(const {mat,lit,p,n,c,u,i} of bins.values()){
      let g=new T.BufferGeometry();
      g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setAttribute('color',new T.Float32BufferAttribute(c,3));
      if(lit)g.setAttribute('normal',new T.Float32BufferAttribute(n,3));
      if(u.length)g.setAttribute('uv',new T.Float32BufferAttribute(u,2));g.setIndex(i);g.computeBoundingSphere();
      let mesh=new T.Mesh(g,mat);mesh.castShadow=!mat.transparent && track.index!==0;mesh.receiveShadow=lit;world.props.add(mesh)
    }
    bins.clear();
    if(!halos.length)return;
    const p=[],colors=[],offs=[],ind=[];
    for(let [x,y,z,size,c,a] of halos){
      let b=p.length/3;
      for(let [i,j] of [[-1,-1],[1,-1],[1,1],[-1,1]]){p.push(x,y,z);colors.push(c.r,c.g,c.b,a);offs.push(i,j,size)}
      ind.push(b,b+1,b+2,b,b+2,b+3)
    }
    let geom=new T.BufferGeometry();
    geom.setAttribute('position',new T.Float32BufferAttribute(p,3));geom.setAttribute('tint',new T.Float32BufferAttribute(colors,4));geom.setAttribute('corn',new T.Float32BufferAttribute(offs,3));geom.setIndex(ind);
    const fx=new T.Mesh(geom,new T.ShaderMaterial({transparent:true,blending:T.AdditiveBlending,depthWrite:false,
      vertexShader:`attribute vec4 tint;attribute vec3 corn;varying vec4 col;varying vec2 xy;
      void main(){vec4 v=modelViewMatrix*vec4(position,1.);v.xy+=corn.xy*corn.z*.5;v.z+=.23;xy=corn.xy;col=tint;col.a*=1.-smoothstep(90.,330.,-v.z);gl_Position=projectionMatrix*v;}`,
      fragmentShader:`varying vec4 col;varying vec2 xy;
      void main(){float d=length(xy);gl_FragColor=vec4(col.rgb,col.a*(exp(-d*4.9)*.92+exp(-d*18.)*1.5)*smoothstep(1.,.45,d));}`}));
    fx.renderOrder=5;world.props.add(fx)
  }
  return {...track,glow,place,finish}
}
function makeSky(){
  let map=tex(track.sky);map.wrapS=T.MirroredRepeatWrapping;map.anisotropy=1;
  sky=new T.Mesh(new T.SphereGeometry(660,48,24),new T.ShaderMaterial({
    uniforms:{pan:{value:map},k:{value:track.horizon},bright:{value:[.46,1,.93][track.index]},offset:{value:[.49,.42,.35][track.index]}},
    side:T.BackSide,depthWrite:false,
    vertexShader:`varying vec3 v;void main(){v=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader:`varying vec3 v;uniform sampler2D pan;uniform float k,bright,offset;
      void main(){vec3 n=normalize(v);float u=offset+atan(n.x,-n.z)*.318309886;
      float h=asin(n.y)*.95+k;vec3 c=texture2D(pan,vec2(u,clamp(h,.002,.997))).rgb;
      if(k>.2 && u<0.){
        // On the return hemisphere use the eastern ridge, keeping a single sun.
        float west=smoothstep(.005,.098,-u)*(1.-smoothstep(.39,.56,-u));
        c=mix(c,texture2D(pan,vec2(.98+u*.85,clamp(h,.002,.997))).rgb,west);
      }
      gl_FragColor=vec4(c*bright,1.);
      #include <colorspace_fragment>
    }`
  }));sky.renderOrder=-1000;scene.add(sky)
}
function releaseWorld(){
  if(!scene)return;
  scene.remove(carRoot);
  const disposed=new Set(),free=o=>{if(o&&!disposed.has(o)){disposed.add(o);o.dispose?.()}};
  scene.traverse(o=>{free(o.geometry);const m=o.material;if(m){free(m.map);free(m.uniforms?.pan?.value);free(m)}});
  free(world.road);free(world.foliage);free(shadowSun.shadow?.map);free(envRT);free(probe.renderTarget);
}
function createWorld(i,runway=false){
  releaseWorld();track=runway?makeRunway():tracks[i];i=track.index;scene=new T.Scene();ground=new T.Group();scene.add(ground);
  world={props:new T.Group(),road:tex('road',true),foliage:tex('trees')};scene.add(world.props);
  const night=i===0,coast=i===1;
  scene.background=new T.Color(track.fog);scene.fog=new T.FogExp2(track.fog,track.density);
  makeSky();
  const hemi=new T.HemisphereLight([0xb5c6ff,0xf1f8ff,0xffe6ec][i],[0x6c5576,0xadb8cc,0x957d85][i],[1.28,1.96,1.55][i]);scene.add(hemi);
  shadowSun=new T.DirectionalLight([0xffe6cb,0xffefd8,0xffbf84][i],[1.58,2.6,3.05][i]);
  shadowSun.castShadow=true;
  let span=night?18:48;
  Object.assign(shadowSun.shadow.camera,{left:-span,right:span,top:span,bottom:-span,near:1,far:260});shadowSun.shadow.camera.updateProjectionMatrix();
  shadowSun.shadow.mapSize.set(2048,2048);shadowSun.shadow.bias=-.00014;shadowSun.shadow.normalBias=.032;shadowSun.shadow.radius=2;
  scene.add(shadowSun,shadowSun.target);
  const rim=new T.DirectionalLight(night?0x719afa:0xcae2ff,night?1.3:.38);rim.position.set(7,3,-3);scene.add(rim);
  playerLight=new T.SpotLight(0xeeefff,night?370:coast?0:70,41,.61,.62,1.68);
  scene.add(playerLight,playerLight.target);
  if(night){
    world.roadLights=[new T.PointLight(0xffc492,0,28),new T.PointLight(0xc3d8ff,0,28)];
    scene.add(...world.roadLights);
  }
  const api=makeBatch();makeRoad(api);
  if(runway)buildRunway(api);else [buildCapital,buildCoast,buildPass][i](api);if(night)dressAvenue(api);api.finish();
  if(night){
    const done=new Set();
    for(const obj of world.props.children){
      const m=obj.material;
      if(!m||done.has(m)||m.isShaderMaterial||m.transparent)continue;
      done.add(m);
      m.onBeforeCompile=sh=>{
        sh.uniforms.nightHorizon=sky.material.uniforms.pan;
        sh.vertexShader='varying vec3 horizonRay;\n'+sh.vertexShader.replace('#include <project_vertex>',`
          #include <project_vertex>
          horizonRay=(modelMatrix*vec4(transformed,1.)).xyz-cameraPosition;`);
        sh.fragmentShader='uniform sampler2D nightHorizon; varying vec3 horizonRay;\n'+sh.fragmentShader.replace('#include <fog_fragment>',`
          #ifdef USE_FOG
          float haze=1.-exp(-.000009*vFogDepth*vFogDepth);
          gl_FragColor.rgb=mix(gl_FragColor.rgb,fogColor,haze*.76);
          if(vFogDepth>290.) {
            vec3 nSky=normalize(horizonRay);
            vec2 qSky=vec2(.49+atan(nSky.x,-nSky.z)*.318309886,clamp(asin(nSky.y)*.95+.123,.002,.997));
            vec3 bg=linearToOutputTexel(vec4(texture2D(nightHorizon,qSky).rgb*.46,1.)).rgb;
            gl_FragColor.rgb=mix(gl_FragColor.rgb,bg,smoothstep(290.,570.,vFogDepth));
          }
          #endif`);
      };
      m.customProgramCacheKey=()=>'avenue-skyline';
    }
  }
  if(i===2){
    // Fade the mountain into the photographed valley behind it. With the
    // regular constant-colour fog, distant slopes obscure the whole horizon.
    const changed=new Set();
    for(const group of [world.props,ground])group.traverse(obj=>{
      const m=obj.material;
      if(!m||m.isShaderMaterial||changed.has(m))return;
      changed.add(m);
      const original=m.onBeforeCompile.bind(m),key=m.customProgramCacheKey();
      m.customProgramCacheKey=()=>key+'-ridge';
      m.onBeforeCompile=(s,r)=>{
        original(s,r);
        s.fragmentShader=s.fragmentShader.replace('#include <fog_fragment>',`
          #ifdef USE_FOG
            float transition=smoothstep(160.,395.,vFogDepth);
            float grainFog=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
            if(transition>grainFog)discard;
            gl_FragColor.rgb=mix(gl_FragColor.rgb,vec3(.38,.39,.54),smoothstep(20.,405.,vFogDepth)*.75);
          #endif`)
      }
    })
  }
  carRoot=new T.Group();scene.add(carRoot);
  probe=new T.CubeCamera(.5,700,new T.WebGLCubeRenderTarget(128,{type:T.HalfFloatType,generateMipmaps:true,minFilter:T.LinearMipMapLinearFilter}));
  envRT=null;
}
function sunAt(p){
  const center=shadowSun.target.position;
  center.set(p.x,p.y,p.z);shadowSun.position.copy(center).add([new V(-40,72,34),new V(-58,80,42),new V(-58,46,-71)][track.index]);
  shadowSun.target.updateMatrixWorld()
}
function captureEnv(p){
  sunAt(p);probe.position.set(p.x,p.y+1.3,p.z);sky.position.copy(probe.position);carRoot.visible=false;
  scene.environment=null;ground.visible=false;
  let bg=scene.background;scene.background=new T.Color(0x292d36);
  let old=playerLight.intensity;playerLight.intensity=0;
  probe.update(renderer,scene);playerLight.intensity=old;ground.visible=true;scene.background=bg;carRoot.visible=true;
  const last=envRT;envRT=pmrem.fromCubemap(probe.renderTarget.texture);scene.environment=envRT.texture;last?.dispose();
}
