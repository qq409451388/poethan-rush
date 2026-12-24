function makeRoad(api){
  const R=track.half,L=track.length,theme=track.index,night=theme===0,beach=theme===1,hill=theme===2;
  const basic=(color)=>new T.MeshBasicMaterial({color}),solid=(color,map=null)=>new T.MeshLambertMaterial({color,map,side:T.DoubleSide});
  const ash=world.road;
  const asphalt=new T.MeshPhongMaterial({map:ash,color:night?0x777c91:beach?0xb4b9c2:0x9699a3,shininess:night?42:12,specular:night?0x25273a:0x19191b});
  asphalt.onBeforeCompile=shader=>{
    shader.uniforms.refMap={value:reflection.texture};
    shader.uniforms.sizePx={value:renderSize};
    shader.fragmentShader='uniform sampler2D refMap;uniform vec2 sizePx;\n'+shader.fragmentShader.replace('#include <opaque_fragment>',`
    float grain=texture2D(map,vMapUv).r;
    float pattern=texture2D(map,vMapUv*0.173).g;
    float dirt=clamp(grain*4.5+.36,0.,1.45);
    vec2 metre=vMapUv*3.3;
    float lanes=${(2*R/(hill?2:night?6:4)).toFixed(4)};
    float chalk=texture2D(map,vec2(metre.x*.71,metre.y*.021)).g;
    float lateral=(fract(metre.x/lanes)-.5)*lanes;
    float worn=1.-smoothstep(.08,.39,abs(abs(lateral)-.83+(chalk-.13)*.47));
    float widthChange=.3*(pattern-.13);
    float edge=1.-smoothstep(.04,.8, min(metre.x,${(2*R).toFixed(2)}-metre.x)+widthChange);
    outgoingLight*=.94+(.16*chalk-.16*worn-.25*edge);
    // Shallow transverse expansion seams, worn contact paths and patched
    // tarmac give the eye short-range cues at the same world speed as the car.
    float s=metre.y,roadX=metre.x-${R.toFixed(3)};
    float joint=abs(mod(s+.026*roadX+.18*pattern+6.25,24.8)-12.4);
    float crack=1.-smoothstep(.016,.045+fwidth(s)*.82,joint);
    float nearRoad=1.-smoothstep(10.,36.,vViewPosition.z);
    float repairs=texture2D(map,metre*vec2(.046,.094)).b;
    outgoingLight*=1.+nearRoad*((repairs-.14)*.83-.26*crack+.034*(1.-smoothstep(.0,.17,joint)));
    ${night?`
      vec2 coord=gl_FragCoord.xy/sizePx;coord.y=1.-coord.y;
      float jitter=(grain-.145)*.125+(pattern-.145)*.09;
      coord+=vec2(jitter*.12,jitter*.94);
      vec2 spread=vec2(.0003,.008);
      vec3 refl=texture2D(refMap,coord).rgb*.36+
        (texture2D(refMap,coord+spread).rgb+texture2D(refMap,coord-spread).rgb)*.2+
        (texture2D(refMap,coord+spread*2.85).rgb+texture2D(refMap,coord-spread*2.85).rgb)*.12;
      float viewFactor=1.-clamp(dot(normal,normalize(vViewPosition)),0.,1.);
      outgoingLight=outgoingLight*.84+refl*(.075+pow(viewFactor,3.)*.49)*dirt*(.84+.32*worn+chalk*.66);
    `:`
      outgoingLight=outgoingLight*(.81+pattern*.98);
    `}
    float studY=abs(mod(s+2.1,6.25)-3.125);
    float studX=min(abs(roadX),abs(abs(roadX)-${(R-.23).toFixed(2)}));
    float stud=(1.-smoothstep(.032,.058+fwidth(roadX),studX))*
      (1.-smoothstep(.053,.08+fwidth(s)*.3,studY))*(1.-smoothstep(17.,48.,length(vViewPosition)));
    outgoingLight=mix(outgoingLight,abs(roadX)<.2?vec3(1.,.62,.12):vec3(.87,.92,.96),stud*.84);
    #include <opaque_fragment>`)
  };
  asphalt.customProgramCacheKey=()=>night?'wet':'dry';
  function addGeo(p,u,i,mat,group=ground){
    let g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setAttribute('uv',new T.Float32BufferAttribute(u,2));g.setIndex(i);g.computeVertexNormals();
    const mesh=new T.Mesh(g,mat);mesh.receiveShadow=true;group.add(mesh);return mesh
  }
  // Sweep each strip along the same sampled centre line so seams meet on the gradients.
  function strip(a,b,h1,h2,mat,repeat=4,dash=0,span=.5,group=ground){
    let p=[],u=[],id=[],n=Math.ceil(L/(dash||1.45)),count=0;
    function pair(d){
      const q=track.at(d),c=Math.cos(q.yaw),s=Math.sin(q.yaw);
      p.push(q.x+c*a,q.y+h1,q.z-s*a,q.x+c*b,q.y+h2,q.z-s*b);
      u.push(0,d/repeat,(Math.abs(b-a)+Math.abs(h2-h1))/repeat,d/repeat);
    }
    const pad=Math.ceil(n*115/L),stride=Math.max(1,Math.round(425*n/L));
    for(let j=-pad;j<n+pad;j++){
      if(!count||dash)pair(L*j/n);pair(L*(j+(dash?span:1))/n);
      id.push(count,count+1,count+2,count+1,count+3,count+2);count+=dash?4:2;
      if(j%stride===0){addGeo(p,u,id,mat,group);p=[];u=[];id=[];count=0}
    }
    if(id.length)addGeo(p,u,id,mat,group)
  }
  strip(-R,R,0,0,asphalt,3.3);
  const line=solid(night?0xa2adba:0xe6e4d8),yellow=solid(night?0xe79b39:0xffb543);
  for(let sign of [-1,1]){
    let a=sign*.15;strip(a-.067,a+.067,.018,.018,yellow);
    a=sign*(R-.48);strip(a-.095,a+.095,.018,.018,line);
    if(!hill)for(let i=1;i<(night?3:2);i++){
      const d=sign*i*R/(night?3:2);strip(d-.076,d+.076,.016,.016,line,2,11,.42)
    }
    const side=beach?(sign<0?0xf3d8b0:0x5b803d):hill?0x59603c:0x363d47;
    const back=beach?(sign<0?26:31):hill?R+8:32;
    let level=hill?-1.68:-.04;
    strip(sign*R,sign*(R+2),0,-.01,solid(hill?0x575457:0x828689,ash));
    strip(sign*(R+2),sign*back,-.01,level,solid(side),4);
    if(beach&&sign<0)strip(-26,-30,-.04,-1.1,solid(0xf8ddaf));
    const edge=sign*(R+.07),curb=solid(night?0x838895:0xbaaca0);
    strip(edge,edge,0,.15,curb);strip(edge,edge+sign*.32,.15,.15,curb);
    strip(edge+sign*.32,edge+sign*.32,.15,0,curb);
    if(!night){
      const rail=solid(hill?0xb1b5bb:0xf6f3ed);
      for(let y of [.49,.73]){
        strip(edge,edge,y,y+.16,rail,1,0,.5,world.props);
        strip(edge,edge+sign*.12,y+.16,y+.18,solid(0xd2dcea),1,0,.5,world.props)
      }
      const post=new T.Mesh(new T.BoxGeometry(.13,.91,.15).translate(0,.47,0),solid(0x9fa6ad));
      for(let s=-72;s<L+70;s+=4)api.place(post,s,edge+sign*.13)
    }
  }
  if(beach)strip(30,122,-.058,-.18,solid(0x507c3f));
  let flat=new T.Mesh(new T.PlaneGeometry(34000,34000),solid(night?0x282936:hill?0x75646c:0x1bbfc4));
  flat.rotation.x=-PI/2;flat.position.set(370,beach?-.82:hill?-14:-.13,-100);if(!hill)ground.add(flat);waterUniform=null;
  if(beach){
    waterUniform={value:0};
    flat.material=new T.ShaderMaterial({
      uniforms:{clock:waterUniform,wave:{value:ash}},
      vertexShader:`varying vec3 p;void main(){p=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`,
      fragmentShader:`uniform sampler2D wave;uniform float clock;varying vec3 p;
      void main(){vec2 uv=p.xz*vec2(.032,.015);float d=length(p.xz-cameraPosition.xz);
        float f=texture2D(wave,uv+clock*.012).r+texture2D(wave,uv.yx*1.2-clock*.009).r;
        vec3 color=mix(vec3(.02,.72,.67),vec3(.003,.21,.47),smoothstep(18.,130.,d));
        color+=max(f-.44,0.)*1.4+f*.05;
        gl_FragColor=vec4(mix(color,vec3(.084,.35,.62),smoothstep(100.,520.,d)),1.);
        #include <colorspace_fragment>
      }`
    })
  }
  // Start line and overhead gantry.
  const group=new T.Group(),box=(x,y,z,w,h,d,c)=>{
    let o=new T.Mesh(new T.BoxGeometry(w,h,d),c.isMaterial?c:solid(c));o.position.set(x,y,z);group.add(o);return o;
  };
  const stripes=canvasMap(2048,192,(c,w,h)=>{
    c.fillStyle='#111627';c.fillRect(0,0,w,h);c.fillStyle='#e5f931';
    for(let k=0;k<2;k++)for(let x=0;x<15;x++)for(let y=0;y<4;y++){
      if((x+y)%2) c.fillRect((x+(k?28:0))*48,y*48,48,48)
    }
    c.font='italic 1000 146px Arial Black,Arial';c.textAlign='center';c.fillStyle='#fff';c.fillText('RUSH',w/2,149)
  });
  const front=mat=>new T.Mesh(new T.PlaneGeometry(R*2+.7,1.7),mat);
  let poster=front(new T.MeshBasicMaterial({map:stripes}));poster.position.set(0,6.35,.426);group.add(poster);
  box(0,6.35,0,2*R+.8,1.72,.84,0x141b25);
  for(let sign of [-1,1]){
    const post=sign*(R+.26);
    box(post,3,0,.56,6.1,.78,0x232835);box(post,3.1,.41,.205,4.65,.08,basic(0xefff50));
    for(let i=-1;i<=1;i++)box(post,1+i*.28,.434,.54,.1,.04,0xefff59);
  }
  box(0,5.43,0,2*R,.075,.32,basic(0xf4f5ff));api.place(group,0,0);
  const checker=canvasMap(1024,64,(c,w,h)=>{
    c.fillStyle='#eee';c.fillRect(0,0,w,h);c.fillStyle='#252a38';
    for(let i=0;i<32;i++)c.fillRect(i*32,i%2*32,32,32)
  });
  let lineMesh=new T.Mesh(new T.PlaneGeometry(2*R,2*R/16).rotateX(-PI/2),new T.MeshLambertMaterial({map:checker}));
  api.place(lineMesh,0,0,0,.029);
  poster.material=new T.MeshBasicMaterial({map:canvasMap(2048,192,(c,w,h)=>{
    c.fillStyle='#070e20';c.fillRect(0,0,w,h);c.fillStyle='#ffffff';
    for(let k=0;k<2;k++)for(let x=0;x<14;x++)for(let y=0;y<4;y++)if((x+y)%2)c.fillRect((x+(k?29:0))*48,y*48,48,48);
    c.fillStyle='#ddff38';c.font='italic 1000 144px Arial Black,Arial';c.textAlign='center';c.fillText('FINISH',1024,149)
  })});
  api.place(group,L,0);api.place(lineMesh,L,0,0,.029);
  for(let remaining of [1000,500,200,100]){
    let plate=new T.Mesh(new T.PlaneGeometry(3.25,1.37),new T.MeshBasicMaterial({map:canvasMap(384,160,(c,w,h)=>{
      c.fillStyle='#0c1126';c.fillRect(0,0,w,h);c.fillStyle='#ddff38';c.fillRect(0,0,14,h);
      c.fillStyle='#ffffff';c.font='italic bold 89px Arial';c.textAlign='center';c.fillText(remaining+' m',196,111)
    })}));
    api.place(plate,L-remaining,R+1.4,-.54,2.4)
  }
  // Reflective chevrons follow the outside of corners.
  const signBase=new T.Group(),board=new T.Mesh(new T.PlaneGeometry(1.82,1.9),new T.MeshBasicMaterial({map:canvasMap(128,128,(c,w,h)=>{
    c.fillStyle='#1a2130';c.fillRect(0,0,w,h);c.fillStyle='#ffcb35';c.beginPath();c.moveTo(21,8);c.lineTo(68,8);c.lineTo(111,64);c.lineTo(68,120);c.lineTo(21,120);c.lineTo(64,64);c.fill()
  }),side:T.DoubleSide}));
  board.position.y=2.04;signBase.add(board);
  const pole=new T.Mesh(new T.BoxGeometry(.11,2.17,.11).translate(0,1,-.09),solid(0x858892));signBase.add(pole);
  for(let s=9;s<L-14;s+=hill?9:15){
    const {curve}=track.at(s+5);
    if(Math.abs(curve)>(hill?.012:.0063)){
      let t=Math.sign(curve);
      board.scale.x=t;api.place(signBase,s,-t*(R+1.22),t*.66)
    }
  }
}

