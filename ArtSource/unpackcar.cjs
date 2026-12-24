// Lossless repacking for desktop import. All mesh attributes, material names
// and original compressed WebP textures are preserved.
const fs=require('node:fs'),path=require('node:path');
process.chdir(__dirname);
const run=async()=>{
 const {MeshoptDecoder:d}=await import('data:text/javascript;base64,'+fs.readFileSync('package/examples/jsm/libs/meshopt_decoder.module.js').toString('base64'));
 await d.ready;
 const src=fs.readFileSync('m4.glb'),size=src.readUInt32LE(12),gltf=JSON.parse(src.toString('utf8',20,20+size)),bin=src.subarray(28+size);
 const chunks=[];
 let pos=0;
 for(const view of gltf.bufferViews){
   const ext=view.extensions?.EXT_meshopt_compression;
   let block;
   if(ext){
     const bytes=bin.subarray(ext.byteOffset||0,(ext.byteOffset||0)+ext.byteLength);
     block=Buffer.alloc(ext.count*ext.byteStride);
     d.decodeGltfBuffer(block,ext.count,ext.byteStride,bytes,ext.mode,ext.filter);
     if(block.length!==view.byteLength)throw Error('bad vertex buffer');
     delete view.extensions.EXT_meshopt_compression;
     if(!Object.keys(view.extensions).length)delete view.extensions;
   }else{
     if(view.buffer!==0)throw Error('unexpected buffer');
     block=bin.subarray(view.byteOffset||0,(view.byteOffset||0)+view.byteLength);
   }
   view.buffer=0;view.byteOffset=pos;
   const pad=(4-(block.length%4))%4;
   chunks.push(block,Buffer.alloc(pad));pos+=block.length+pad;
 }
 for(const texture of gltf.textures)texture.source=texture.extensions.EXT_texture_webp.source;
 gltf.extensionsRequired=gltf.extensionsRequired.filter(n=>!['EXT_meshopt_compression','EXT_texture_webp'].includes(n));
 gltf.extensionsUsed=gltf.extensionsUsed.filter(n=>n!=='EXT_meshopt_compression');
 gltf.buffers=[{byteLength:pos}];const raw=Buffer.from(JSON.stringify(gltf));
 const json=Buffer.concat([raw,Buffer.alloc((4-raw.length%4)%4,32)]);
 const total=28+pos+json.length;
 const hdr=(...d)=>Buffer.from(new Uint32Array(d).buffer);
 const output=Buffer.concat([hdr(0x46546c67,2,total,json.length,0x4e4f534a),json,hdr(pos,0x004e4942),...chunks]);
 fs.writeFileSync('m4-desktop.glb',output);
 console.log('Repacked size',output.length,'views',gltf.bufferViews.length);
};run().catch(e=>{console.error(e);process.exitCode=1});
