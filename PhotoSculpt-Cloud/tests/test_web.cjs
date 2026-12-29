const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const calls=[];
const env=vm.createContext({window:{RELIEF_API:"https://test.modal.run"},serial:1,token:'',msg(){},
  setTimeout:f=>f(),fetch:async(url,params)=>{
    const data=JSON.parse(params.body);calls.push(data);
    return {ok:true,json:async()=>({token:'abc',status:calls.length===2?'running':'ready'})};
  }});
vm.runInContext(fs.readFileSync('frontend/cloud.js','utf8'),env);
(async()=>{
 await env.requestCloud({image:'test',subjects:[{refs:[]}],action:'infer',settings:{}},1);
 for(const action of ['preview','stl','png'])await env.requestCloud({action,token:env.token},1);
 assert.deepEqual(calls.map(c=>c.action),['infer','status','status','preview','preview','stl','png']);
 assert(calls.slice(1).every(c=>!c.image&&!c.subjects&&c.token==='abc'));
})().catch(err=>{console.error(err);process.exitCode=1});
