const b=require('fs').readFileSync(require('node:path').join(__dirname,'UECheck','Body.fbx')),z=require('zlib')
function read(name) {
 let i=b.indexOf(Buffer.from(name))+name.length
 let type=b[i],len=b.readUInt32LE(i+1),fl=b.readUInt32LE(i+5),cnt=b.readUInt32LE(i+9);
 console.log(name,i,String.fromCharCode(type),len,fl,cnt)
 const data=z.inflateSync(b.subarray(i+13,i+13+cnt))
 return type===100?new Float64Array(data.buffer,data.byteOffset,len):new Int32Array(data.buffer,data.byteOffset,len)
}
const a=read('Vertices'),idx=read('PolygonVertexIndex'),mat=read('Materials')
let tr=Array.from({length:14},()=>new Set());
for(let i=0;i<idx.length;i+=3)for(let k=0;k<3;k++){
 let j=idx[i+k];if(j<0)j=~j;
 tr[mat[i/3]].add(j)
}
const parts=tr.map(set=>[...set].map(i=>[a[3*i],-a[3*i+1],a[3*i+2]]))
const fmt=q=>q.map(n=>n.toFixed(3)).join(' ')
function show(name,p) {
 if(!p.length)return
 console.log(name,p.length,fmt([0,1,2].flatMap(k=>[Math.min(...p.map(q=>q[k])),Math.max(...p.map(q=>q[k]))])))
}
function summarize(g){parts.forEach((p,i)=>show(i,p.filter(g)))}
if(require.main===module){
 summarize(([x,y,z])=>x<-226&&Math.abs(y)<12&&z>89&&z<110)
 summarize(([x,y,z])=>x<-225&&Math.abs(y)<33&&z<45)
 summarize(([x,y,z])=>x<-225&&y>20&&z>80)
}
const position=j=>[a[3*j],-a[3*j+1],a[3*j+2]]
function groups(slot,test){
 const m=new Map()
 for(let i=0;i<idx.length;i+=3)if(mat[i/3]===slot){
   let t=[idx[i],idx[i+1],~idx[i+2]]
   if(!test(position(t[0])))continue
   let g=new Set(t)
   for(let k of t) if(m.has(k))for(let v of m.get(k))g.add(v)
   for(let k of g)m.set(k,g)
 }
 return [...new Set(m.values())].map(set=>[...set].map(position))
}
module.exports={parts,fmt,show,summarize,groups,position,idx,mat}
