async function sendJob(body) {
  const api=window.RELIEF_API;
  if (!api) throw Error('Backend not configured. Finish running deploy.command.');
  const response=await fetch(api+'/api',{
    method:'POST',credentials:'omit',cache:'no-store',
    headers:{'Content-Type':'application/json','X-Relief':'1'},
    body:JSON.stringify(body)
  });
  if(!response.ok){
    const error=await response.json().catch(()=>({}));
    throw Error(error.detail || 'Server unavailable ('+response.status+').');
  }
  return response;
}
async function requestCloud(body,id){
  if(body.action!=='infer') return sendJob(body);
  const job=await (await sendJob(body)).json();
  delete body.subjects; delete body.image; delete body.rgb; delete body.contours;
  let delay=1100;
  while(id===serial){
    await new Promise(resolve=>setTimeout(resolve,delay));
    if(id!==serial)return null;
    const state=await (await sendJob({action:'status',token:job.token,settings:{people:[]}})).json();
    if(id!==serial)return null;
    if(state.status==='failed')throw Error(state.detail);
    if(state.status==='ready'){
      token=job.token;
      msg('Composing relief on CPU…');
      return sendJob({...body,action:'preview',token});
    }
    msg((state.label||'Queued')+(state.total?' · '+state.done+' / '+state.total:'…'));
    delay=Math.min(3000,delay+250);
  }
  return null;
}
