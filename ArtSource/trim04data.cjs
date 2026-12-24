// Extract the existing relief surfaces of the CC BY 4.0 body model.
const {groups,position,idx,mat}=require('./trim04probe.cjs');
const all=groups(6,([x,y,z])=>x<-235&&Math.abs(y)<6&&z<106);
const lookup=new Map();
all.forEach((g,i)=>g.forEach(v=>lookup.set(v.join(','),i)));
const vs=[],tri=[],ids=new Map();
for(let j=0;j<idx.length;j+=3)if(mat[j/3]===6){
  const raw=[idx[j],idx[j+1],~idx[j+2]], [a,b,c]=raw.map(position);
  const k=lookup.get(a.join(','));
  if(k===undefined||k===9||k===0)continue;
  const x=(b[1]-a[1])*(c[2]-a[2])-(b[2]-a[2])*(c[1]-a[1]);
  if(x<.00035)continue;
  const finish=[0,1,3,2,3,3,2,3,3][k];
  const f=raw.map(id=>{
    if(!ids.has(id)){
      let [x,y,z]=position(id);
      ids.set(id,vs.length/3);
      vs.push(Math.round((x+242)*1000),Math.round(y*1000),Math.round((z-98)*1000));
    }
    return ids.get(id)
  });
  tri.push(finish,...f);
}
const rows=(a,n)=>Array.from({length:Math.ceil(a.length/n)},(_,k)=>'        '+a.slice(k*n,(k+1)*n).join(',')+',').join('\n');
const fs=require('node:fs');
const path=require('node:path');
const dest=path.resolve(__dirname,'../Source/Rush/Trim04.inl');
const source=fs.readFileSync(dest,'utf8');
const eol=source.includes('\r\n')?'\r\n':'\n';
let result=source;
for(const [name,values,stride] of [['Relief',vs,24],['Faces',tri,32]]){
  const marker=name+'[]={';
  const offset=result.indexOf(marker);
  const end=result.indexOf('    };',offset);
  if(offset<0||end<offset||!values.length)throw Error('Missing array '+name);
  result=result.slice(0,offset+marker.length)+eol+rows(values,stride).replaceAll('\n',eol)+eol+result.slice(end);
}
if(result!==source){
  if(!process.argv.includes('--write'))throw Error('Trim differs from the model. Run with --write to replace the two arrays.');
  fs.writeFileSync(dest,result);
}
console.log('Trim vertices and triangles',vs.length/3,tri.length/4);
