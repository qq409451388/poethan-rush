// Reconstruct earlier standalone builds without storing the same binary assets four more times.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const base=fs.readFileSync(path.join(__dirname,'../../Web/Play/Rush-v5.html'),'utf8').split('\n');
for(let i=1;i<=4;i++){
 const {sha256,blocks}=JSON.parse(fs.readFileSync(path.join(__dirname,'v'+i+'.json'),'utf8'));
 const data=[];
 for(const b of blocks){
  if(typeof b==='string')data.push(b);
  else if('cut' in b)data.push(base[b.row].slice(0,b.cut)+base[b.row].slice(b.cut+b.skip));
  else data.push(...base.slice(b.from,b.from+b.lines));
 }
 const html=data.join('\n');
 if(crypto.createHash('sha256').update(html).digest('hex')!==sha256)throw new Error('Web v'+i+' failed verification');
 console.log('Verified v'+i,sha256);
 if(!process.argv.includes('--check')){
  const dest=path.join(__dirname,'Rebuilt');
  fs.mkdirSync(dest,{recursive:true});
  fs.writeFileSync(path.join(dest,'Rush-v'+i+'.html'),html);
 }
}
