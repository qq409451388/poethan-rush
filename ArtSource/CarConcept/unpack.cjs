// Run: node unpack.cjs
// Retain the source CarConcept model and its complete attribution. Only its
// texture encoding changes, to enable offline use without a runtime transcoder.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const sharp = require('sharp');
const base = path.join(__dirname, 'node_modules/three/examples/jsm/libs/basis/basis_transcoder');
const source = path.join(__dirname, 'concept.glb');
const destination = path.join(__dirname, 'concept-web.glb');
const extension = 'KHR_texture_basisu';

function load(glb) {
  assert.equal(glb.toString('ascii',0,4),'glTF');
  assert.equal(glb.readUInt32LE(4),2);
  assert.equal(glb.readUInt32LE(8),glb.length);
  assert.equal(glb.toString('ascii',16,20),'JSON');
  const end=20+glb.readUInt32LE(12);
  assert.equal(glb.toString('ascii',end+4,end+8),'BIN\0');
  const doc=JSON.parse(glb.subarray(20,end));
  const bin=glb.subarray(end+8);
  assert.equal(bin.length,glb.readUInt32LE(end));
  assert.equal(doc.buffers.length,1);
  return {doc,bin};
}
function pack(doc,bin) {
  doc.buffers[0].byteLength=bin.length;
  const json=Buffer.from(JSON.stringify(doc));
  const size=(json.length+3)&~3;
  const header=Buffer.alloc(28+size,0x20);
  header.write('glTF',0);
  header.writeUInt32LE(2,4);
  header.writeUInt32LE(header.length+bin.length,8);
  header.writeUInt32LE(size,12);
  header.write('JSON',16);
  json.copy(header,20);
  header.writeUInt32LE(bin.length,20+size);
  header.write('BIN\0',24+size);
  return Buffer.concat([header,bin]);
}
async function run() {
  const script=fs.readFileSync(base+'.js','utf8');
  const mod={exports:{}};
  new Function('module','exports','require','__dirname','__filename',script)(
    mod,mod.exports,require,path.dirname(base),base+'.js');
  const basis=await mod.exports({wasmBinary:fs.readFileSync(base+'.wasm')});
  basis.initializeBasis();
  const {doc,bin}=load(fs.readFileSync(source));
  const original=structuredClone(doc);
  const images=new Set(doc.images.map(img=>img.bufferView));
  const start=Math.min(...doc.images.map(img=>doc.bufferViews[img.bufferView].byteOffset));
  doc.bufferViews.forEach((v,i)=>{
    if(!images.has(i))assert((v.byteOffset||0)+v.byteLength<=start);
  });
  const segments=[bin.subarray(0,start)];
  let offset=start;
  for(const [i,img] of doc.images.entries()) {
    const v=doc.bufferViews[img.bufferView];
    assert.equal(img.mimeType,'image/ktx2');
    const raw=bin.subarray(v.byteOffset,v.byteOffset+v.byteLength);
    const tex=new basis.KTX2File(new Uint8Array(raw));
    let rgba,width,height;
    try {
      assert(tex.isValid()&&tex.getFaces()===1&&tex.getLayers()<=1);
      width=tex.getWidth(); height=tex.getHeight();
      const RGBA32=13;
      assert(tex.startTranscoding());
      rgba=new Uint8Array(tex.getImageTranscodedSizeInBytes(0,0,0,RGBA32));
      assert.equal(rgba.length,width*height*4);
      assert(tex.transcodeImage(rgba,0,0,0,RGBA32,0,-1,-1));
    } finally {
      tex.close();tex.delete();
    }
    const teximage=sharp(rgba,{raw:{width,height,channels:4}});
    if(!rgba.some((v,j)=>j%4===3&&v!==255))teximage.removeAlpha();
    const png=await teximage.png({compressionLevel:9,adaptiveFiltering:true}).toBuffer();
    const check=await sharp(png).ensureAlpha().raw().toBuffer();
    assert(check.equals(Buffer.from(rgba.buffer)));
    const pad=Buffer.alloc((-png.length)&3);
    img.mimeType='image/png';
    v.byteOffset=offset;
    v.byteLength=png.length;
    segments.push(png,pad);
    offset+=png.length+pad.length;
    console.log('Image',i,width,height,png.length);
  }
  for (const t of doc.textures) {
    t.source=t.extensions[extension].source;
    delete t.extensions[extension];
    if(!Object.keys(t.extensions).length)delete t.extensions;
  }
  for(const role of ['extensionsUsed','extensionsRequired']){
    doc[role]=doc[role].filter(e=>e!==extension);
    if(!doc[role].length)delete doc[role];
  }
  doc.asset.generator+=' | Base-level KTX2 images decoded to PNG for offline rendering';
  const output=pack(doc,Buffer.concat(segments));
  const result=load(output);
  assert(result.bin.subarray(0,start).equals(bin.subarray(0,start)));
  for(const key of ['meshes','materials','nodes','accessors','scenes','extensions'])
    assert.deepEqual(result.doc[key],original[key]);
  assert.equal(result.doc.asset.copyright,original.asset.copyright);
  console.log('Total bytes',output.length);
  assert(output.length<16000000);
  fs.writeFileSync(destination,output);
}
run().catch(e=>{console.error(e);process.exitCode=1});
