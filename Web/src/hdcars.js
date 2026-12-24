// GLB instances use a common coordinate system: metres, Y up, nose along -Z.
function prepareHD(modelScene,type,color){
  const T=THREE, root=new T.Group(), chassis=new T.Group(), bmw=type==='m4';
  const wheels=[],tails=[],headlamps=[],baseColor=new T.Color(color??(bmw?0xffb716:0xe42315));
  const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
  root.name=type;root.add(chassis);chassis.add(modelScene);
  chassis.rotation.y=Math.PI;
  const boxes=()=>new T.Box3().setFromObject(chassis,true);
  root.updateMatrixWorld(true);
  // The concept car is delivered with full left steering lock. Align both axles first.
  if(!bmw)for(const side of ['L','R']){
    const wheel=modelScene.getObjectByName('WheelFront'+side);
    if(!wheel)continue;
    const localAxis=V(1,0,0).applyQuaternion(wheel.quaternion).normalize();
    const straight=V(-1,0,0).applyQuaternion(wheel.parent.getWorldQuaternion(new T.Quaternion()).invert()).normalize();
    if(localAxis.dot(straight)<0)straight.negate();
    wheel.quaternion.premultiply(new T.Quaternion().setFromUnitVectors(localAxis,straight));
  }
  const size=boxes().getSize(V());
  const u=4.7/size.z;
  chassis.scale.set(bmw?u:Math.min(u,2.22/size.x),u,u);
  const bounds=boxes(),centre=bounds.getCenter(V());
  chassis.position.set(-centre.x,-bounds.min.y,-centre.z);
  root.updateMatrixWorld(true);
  // Separate the paint, carbon trim, tinted glass and light assemblies on each instance.
  const paint=new T.MeshPhysicalMaterial({
    color:baseColor,roughness:.184,metalness:.489,clearcoat:.93,clearcoatRoughness:.089,
    envMapIntensity:1.08,emissive:baseColor,emissiveIntensity:.03
  });
  paint.name='Pearlescent paint';
  const carbon=new T.MeshPhysicalMaterial({color:0x242832,metalness:.47,roughness:.255,clearcoat:.78,clearcoatRoughness:.14,envMapIntensity:.89});
  const glass=new T.MeshPhysicalMaterial({
    color:0x071521,metalness:.25,roughness:.077,clearcoat:1,clearcoatRoughness:.077,
    opacity:.827,transparent:true,envMapIntensity:1.66,depthWrite:false,side:T.FrontSide
  });
  const finish=(src,c,rough,metal)=>{
    const m=src.clone();
    if(c!=null)m.color.set(c);
    if(rough!=null)m.roughness=rough;
    if(metal!=null)m.metalness=metal;
    return m;
  };
  function taillight(m){
    const k=finish(m,0x8b0005,.216,.18);
    k.emissive.set(0xff0812);k.emissiveIntensity=1.45;tails.push(k);
    return k;
  }
  function headlight(m){
    const k=m.clone();k.emissiveMap=k.map||k.emissiveMap;
    k.emissive.set(0xcceaff);k.emissiveIntensity=1;headlamps.push(k);return k;
  }
  function recolor(m,id){
    if(bmw){
      switch(id){
        case 'Object_6':case 'Object_7':case 'Object_28':return paint;
        case 'Object_23':return carbon;
        case 'Object_25':return glass;
        case 'Object_17':return taillight(m);
        case 'Object_27':return headlight(m);
        case 'Object_13':{
          const k=finish(m,0x0b131b,.146,.162);k.opacity=.389;k.depthWrite=false;k.envMapIntensity=.694;
          return k;
        }
        case 'Object_29':return finish(m,0xc80009,.25,.08);
        case 'Object_4':return finish(m,0x464950,.232,.79);
        case 'Object_14':case 'Object_26':return finish(m,null,.3,.22);
        case 'Object_5':case 'Object_20':case 'Object_24':case 'Object_30':return finish(m,0x727883,.307,.25);
        case 'Object_32':return finish(m,0xf02718,.297,.48);
        case 'Object_33':return finish(m,0xdde2e8,.247,.876);
        case 'Object_34':return finish(m,0x191b1e,.797,.045);
      }
    }else{
      if(m.name==='Paint 1 Carmine')return paint;
      if(m.name==='Paint 2 Carmine')return carbon;
      if(m.name==='Glass')return glass;
      if(m.name==='Brakelight')return taillight(m);
      if(m.name==='Headlight')return headlight(m);
      if(m.name==='Rim2')return finish(m,0xadb7c8,.226,.854);
      if(m.name==='Rim1')return finish(m,0x424752,.232,.655);
      if(m.name==='Signallight'){
        const k=m.clone();k.emissiveIntensity=.385;return k;
      }
    }
    return m;
  }
  modelScene.traverse(o=>{
    if(!o.isMesh)return;
    o.material=recolor(o.material,o.name);
    o.castShadow=!o.material.transparent&&!/^Interior/.test(o.name);
    o.receiveShadow=!o.material.transparent;
    if(o.material===glass)o.renderOrder=1;
  });
  function wheelPivot(mid,radius){
    const pivot=new T.Group(),spin=new T.Group();
    pivot.position.copy(mid);root.add(pivot);pivot.add(spin);
    wheels.push({pivot,spin,radius,front:mid.z<0});
    return {pivot,spin};
  }
  if(bmw){
    // Disc, alloy and tyre data in this GLB are batched. Remap triangles to each corner
    // while retaining the original, quantised attribute buffers shared by the cloned scenes.
    const corners=[null,null,null,null],p=V();
    for(const name of ['Object_34','Object_33','Object_32']){
      const source=modelScene.getObjectByName(name);
      if(!source)continue;
      const g=source.geometry,attr=g.getAttribute('position'),idx=g.index;
      const areas=Array.from({length:4},()=>new T.Box3()),parts=[[],[],[],[]];
      const labels=new Uint8Array(attr.count);
      const machined=name==='Object_33'?new T.BufferAttribute(new Float32Array(attr.count*3),3):null;
      if(machined)source.material.vertexColors=true;
      for(let i=0;i<attr.count;i++){
        p.fromBufferAttribute(attr,i).applyMatrix4(source.matrixWorld);
        const n=(p.x<0?2:0)+(p.z<0?1:0);labels[i]=n;areas[n].expandByPoint(p);
      }
      if(machined)for(let i=0;i<attr.count;i++){
        p.fromBufferAttribute(attr,i).applyMatrix4(source.matrixWorld);
        const area=areas[labels[i]];
        const depth=Math.max(Math.abs(area.min.x),Math.abs(area.max.x))-Math.abs(p.x);
        const value=.054+.575*(1-T.MathUtils.smoothstep(depth,0,.036));
        machined.setXYZ(i,value*.937,value*.961,value);
      }
      for(let i=0,n=idx?idx.count:attr.count;i<n;i+=3){
        const a=idx?idx.getX(i):i;
        parts[labels[a]].push(a,idx?idx.getX(i+1):i+1,idx?idx.getX(i+2):i+2);
      }
      for(let i=0;i<4;i++){
        if(!parts[i].length)continue;
        const corner=corners[i]||(corners[i]=wheelPivot(areas[i].getCenter(V()),areas[i].getSize(V()).y*.5));
        const geo=new T.BufferGeometry();
        for(const key in g.attributes)geo.setAttribute(key,g.attributes[key]);
        if(machined)geo.setAttribute('color',machined);
        geo.setIndex(parts[i]);
        const part=new T.Mesh(geo,source.material);
        part.name='Axle'+i+name;part.castShadow=true;part.receiveShadow=true;
        source.matrixWorld.decompose(part.position,part.quaternion,part.scale);
        root.add(part);
        (name==='Object_32'?corner.pivot:corner.spin).attach(part);
      }
      source.removeFromParent();
    }
    // A dark plate follows the factory recess and keeps its registration fictional.
    const cv=document.createElement('canvas');cv.width=768;cv.height=194;
    const ctx=cv.getContext('2d');
    ctx.fillStyle='#0b1018';ctx.fillRect(0,0,768,194);
    ctx.strokeStyle='#9aaec1';ctx.lineWidth=5;ctx.strokeRect(9,9,750,176);
    ctx.fillStyle='#ecf5ff';ctx.textBaseline='middle';ctx.textAlign='center';
    ctx.font='italic 900 137px Arial';ctx.fillText('R U S H',382,108);
    for(const x of [44,724]){ctx.beginPath();ctx.arc(x,98,9,0,2*Math.PI);ctx.fillStyle='#b6bfcb';ctx.fill();}
    const tex=new T.CanvasTexture(cv);tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=4;
    const plate=new T.Mesh(new T.PlaneGeometry(.464,.117),new T.MeshStandardMaterial({map:tex,roughness:.47,metalness:.14,emissiveMap:tex,emissive:0xffffff,emissiveIntensity:.37}));
    plate.position.set(0,.768,2.229);plate.rotation.x=-.172;
    root.add(plate);
  }else{
    for(const key of ['FrontL','FrontR','RearL','RearR']){
      const node=modelScene.getObjectByName('Wheel'+key);
      if(!node)continue;
      const mid=node.getWorldPosition(V()),{pivot,spin}=wheelPivot(mid,mid.y);
      for(const child of [...node.children]){
        const target=child.name.includes('BrakePad')?pivot:spin;
        target.attach(child);
      }
    }
  }
  // Soft light spill on the outer lens, controlled independently of the tail light mesh.
  const glowMat=new T.ShaderMaterial({
    uniforms:{power:{value:0}},depthWrite:false,transparent:true,blending:T.AdditiveBlending,
    vertexShader:'varying vec2 p;void main(){p=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:'varying vec2 p; uniform float power; void main(){float d=dot(p,p); float a=.62*exp(-d*5.)+.38*exp(-d*21.);gl_FragColor=vec4(1.,.039,.018,a*power);}'
  });
  const plane=new T.PlaneGeometry(bmw?.806:.77,bmw?.392:.297);
  for(const sign of [-1,1]){
    const mesh=new T.Mesh(plane,glowMat);mesh.renderOrder=3;mesh.name='Brake glow';
    mesh.position.set(sign*(bmw?.593:.434),bmw?.857:1.037,bmw?2.194:1.998);
    mesh.rotation.y=sign*(bmw?.32:.18);
    root.add(mesh);
  }
  root.userData.wheels=wheels;
  // The rough coat uses the prefiltered environment, with the nearest lit
  // signs and building silhouettes passing over the clear coat as we drive.
  for(const mat of [paint,glass,carbon]){
    mat.onBeforeCompile=sh=>{
      sh.uniforms.localViews={value:probe.renderTarget.texture};
      sh.fragmentShader='uniform samplerCube localViews;\n'+sh.fragmentShader.replace('#include <opaque_fragment>',`
        vec3 localRay=inverseTransformDirection(reflect(-normalize(vViewPosition),normal),viewMatrix);
        float coat=pow(1.-clamp(dot(normal,normalize(vViewPosition)),0.,1.),3.);
        vec3 localReflection=textureCube(localViews,localRay,1.25).rgb;
        outgoingLight=mix(outgoingLight,localReflection,(.085+.38*coat)*smoothstep(-.31,.17,localRay.y));
        #include <opaque_fragment>`);
    };
    mat.customProgramCacheKey=()=>'rolling-clearcoat';
  }
  root.userData.update=(dist=0,turn=0,brake=false,boost=false,night=false)=>{
    for(const w of wheels){
      if(w.front)w.pivot.rotation.y=-turn*(bmw?.297:.234);
      w.spin.rotation.x=-dist/w.radius;
    }
    for(const m of tails){
      m.emissive.setRGB(1,brake?.067:.004,brake?.037:.011);
      m.emissiveIntensity=brake?3.65:night?1.52:1.18;
    }
    for(const m of headlamps)m.emissiveIntensity=night?3.1:1.21;
    paint.emissiveIntensity=night?.049:.019;
    glowMat.uniforms.power.value=(night?.55:.224)+(brake?.833:0);
  };
  root.userData.update();return root;
}
