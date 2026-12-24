// Two narrow, connected rubber ribbons. Geometry stays fixed after deposition.
function makeSkids(scene,track){
  const T=THREE,L=track.length,R=track.half,lifetime=15,capacity=4352;
  const {sin,cos,abs,min,max,floor,ceil,round}=Math;
  const mix=(a,b,t)=>a+(b-a)*t,clamp01=x=>max(0,min(1,x));
  // Eight vertices per time slice (two quads). A repeated index list allows
  // one draw call even while the visible range wraps past the last slice.
  const stride=7,span=stride*8,data=new Float32Array(capacity*span);
  const vbo=new T.InterleavedBuffer(data,stride).setUsage(T.DynamicDrawUsage);
  const geometry=new T.BufferGeometry();
  geometry.setAttribute('position',new T.InterleavedBufferAttribute(vbo,3,0));
  geometry.setAttribute('rubber',new T.InterleavedBufferAttribute(vbo,4,3));
  const elements=new Uint16Array(capacity*24);
  for(let i=0;i<capacity*4;i++){
    const q=(i%(capacity*2))*4;
    elements.set([q,q+1,q+2,q+2,q+1,q+3],i*6);
  }
  geometry.setIndex(new T.BufferAttribute(elements,1));geometry.setDrawRange(0,0);
  const time={value:0};
  const material=new T.ShaderMaterial({
    transparent:true,depthWrite:false,side:T.DoubleSide,
    polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-1,
    uniforms:{skidTime:time,skidLifetime:{value:lifetime}},
    vertexShader:`
      attribute vec4 rubber;
      uniform float skidTime,skidLifetime;
      varying vec3 printUV;
      void main(){
        vec4 p=modelViewMatrix*vec4(position,1.);
        float fade=1.-smoothstep(0.65*skidLifetime,skidLifetime,skidTime-rubber.z);
        printUV=vec3(rubber.xy,rubber.w*fade*(1.-smoothstep(48.,118.,-p.z)));
        gl_Position=projectionMatrix*p;
      }`,
    fragmentShader:`
      varying vec3 printUV;
      float grain(vec2 p){
        vec3 t=fract(vec3(p.xyx)*vec3(.11369,.13787,.09987));
        t+=dot(t,t.yzx+19.19);
        return fract((t.x+t.y)*t.z);
      }
      void main(){
        float u=printUV.x, d=printUV.y;
        float speck=grain(floor(vec2(u*27.,d*74.)));
        float drag=grain(floor(vec2(u*15.,d*1.7)));
        float shoulder=1.-smoothstep(.34,.51,abs(u-.5)+.045*(speck-.5));
        float ribs=smoothstep(.012,.047,abs(abs(u-.5)-.218));
        float dark=(.55+.24*speck+.21*drag)*(.68+.32*ribs);
        gl_FragColor=vec4(.022,.019,.024,printUV.z*dark*shoulder);
      }`
  });
  material.forceSinglePass=true;
  const mesh=new T.Mesh(geometry,material);
  mesh.name='Rear tyre marks';mesh.frustumCulled=false;mesh.visible=false;
  mesh.renderOrder=-1;scene.add(mesh);

  // Reconstruct the road's 1.45 m cross sections on demand. Project each
  // edge onto the same triangle as the rendered asphalt, even at a hairpin.
  const cells=ceil(L/1.45),ds=L/cells,cache=new Array(cells);
  function row(j){
    if(!track.open)j=((j%cells)+cells)%cells;
    if(cache[j])return cache[j];
    const p=track.at(j*ds),cx=cos(p.yaw),cz=-sin(p.yaw);
    return cache[j]={x:p.x,y:p.y,z:p.z,cx,cz};
  }
  const longitudinal=(p,x,z)=>p.cz*(x-p.x)-p.cx*(z-p.z);
  function roadVertex(out,off,x,z,s,u,v,born,load){
    const j=floor(s/ds);
    let a=row(j),b=row(j+1),k=j;
    for(let i=0;i<4&&longitudinal(a,x,z)<-1e-6;i++){b=a;a=row(--k)}
    for(let i=0;i<4&&longitudinal(b,x,z)>1e-6;i++){a=b;b=row(++k+1)}
    const bx=b.x-R*b.cx,bz=b.z-R*b.cz;
    // Diagonal goes from the right edge of a to the left edge of b.
    let t=clamp01(longitudinal(a,x,z)/max(.05,longitudinal(a,bx,bz)));
    let lateral=(x-mix(a.x,bx,t))*a.cx+(z-mix(a.z,bz,t))*a.cz;
    if(lateral>R*(1-t)){
      const ax=a.x+R*a.cx,az=a.z+R*a.cz;
      t=1-clamp01(longitudinal(b,x,z)/min(-.05,longitudinal(b,ax,az)));
      lateral=R*(1-t)+(x-mix(ax,b.x,t))*b.cx+(z-mix(az,b.z,t))*b.cz;
    }else lateral-=R*t;
    if(abs(lateral)>R-.02){
      x=mix(a.x,b.x,t)+Math.sign(lateral)*(R-.02)*mix(a.cx,b.cx,t);
      z=mix(a.z,b.z,t)+Math.sign(lateral)*(R-.02)*mix(a.cz,b.cz,t);
      load*=clamp01((R+.13-abs(lateral))/.15);
    }
    out[off]=x;out[off+1]=mix(a.y,b.y,t)+(abs(s-round(s/L)*L)<.62?.033:.022);
    out[off+2]=z;out[off+3]=u;out[off+4]=v;out[off+5]=born;out[off+6]=load;
  }
  // Store the wheel line relative to the road heading. Interpolating in this
  // frame follows the bend when the renderer has skipped several physics ticks.
  function pose(out,player,rig){
    rig.updateWorldMatrix(true,false);
    const m=rig.matrixWorld.elements,p=track.at(player.s),C=cos(p.yaw),S=sin(p.yaw);
    const x=m[12]+1.5*m[8]-p.x,z=m[14]+1.5*m[10]-p.z;
    out.s=player.s;out.x=C*x-S*z;out.z=S*x+C*z;
    out.dx=C*m[0]-S*m[2];out.dz=S*m[0]+C*m[2];
    out.load=(.59+.25*clamp01(abs(player.angle||0)*2)+.08*clamp01((player.speed||0)/45))*pressure;
    out.time=time.value;
  }
  function sample(out,t,s,v,start){
    const p=track.at(s),C=cos(p.yaw),S=sin(p.yaw);
    const X=mix(last.x,now.x,t),Z=mix(last.z,now.z,t);
    const dx=mix(last.dx,now.dx,t),dz=mix(last.dz,now.dz,t);
    const birth=mix(last.time,now.time,t),load=start?.07:mix(last.load,now.load,t);
    for(let i=0;i<4;i++){
      const sign=i<2?-1:1,u=i%2;
      const arm=.86*sign+(u-.5)*.334;
      const x=X+arm*dx,z=Z+arm*dz;
      const along=s-z/max(.52,1-(p.curve||0)*x);
      roadVertex(out,i*stride,p.x+C*x+S*z,p.z-S*x+C*z,along,u,v+(sign>0?17:0),birth,load);
    }
  }
  const ends=new Float64Array(capacity);
  let head=0,count=0,pressure=0,previous=new Float32Array(4*stride),current=new Float32Array(4*stride);
  let now={},last={},connected=false,disposed=false,travel=0;
  function updateSkids(dt,player,rig){
    if(disposed)return;
    time.value+=max(0,dt);
    while(count&&time.value-ends[head]>=lifetime){head=(head+1)%capacity;count--}
    pressure=player.drift?1:max(0,pressure-dt/.78);
    if(pressure<=0||player.speed<5||!rig||!rig.visible){
      connected=false;last.s=undefined;
    }else{
      pose(now,player,rig);
      let delta=now.s-last.s;if(!track.open)delta-=L*round(delta/L);
      const distance=Math.hypot(delta,now.x-last.x);
      if(!Number.isFinite(distance)||delta<-.2||distance>max(4,118*(now.time-last.time)+1)){
        connected=false;travel=0;
        const copy=last;last=now;now=copy;
      }else if(distance>.345){
        if(!connected)sample(previous,0,last.s,travel,true);
        const n=min(capacity,ceil(distance/.69)),first=(head+count)%capacity;
        for(let j=1;j<=n;j++){
          const t=j/n;
          sample(current,t,last.s+t*delta,travel+t*distance,false);
          const index=(head+count)%capacity,pos=index*span;
          for(let wheel=0;wheel<2;wheel++){
            const a=wheel*2*stride,b=pos+wheel*4*stride;
            for(let k=0;k<2*stride;k++){
              data[b+k]=previous[a+k];data[b+2*stride+k]=current[a+k];
            }
          }
          ends[index]=current[5];
          if(count===capacity)head=(head+1)%capacity;else count++;
          const temp=previous;previous=current;current=temp;
        }
        const chunk=min(n,capacity-first);
        vbo.addUpdateRange(first*span,chunk*span);
        if(chunk<n)vbo.addUpdateRange(0,(n-chunk)*span);
        vbo.needsUpdate=true;
        travel+=distance;connected=true;
        const copy=last;last=now;now=copy;
      }
    }
    mesh.visible=count>0;geometry.setDrawRange(head*12,count*12);
  }
  updateSkids.destroy=()=>{
    if(disposed)return;
    disposed=true;mesh.removeFromParent();geometry.dispose();material.dispose();
  };
  return updateSkids;
}
