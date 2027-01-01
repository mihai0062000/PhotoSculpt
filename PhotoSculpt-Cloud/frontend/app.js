const $=id=>document.getElementById(id),c=$('canvas'),ctx=c.getContext('2d');
const personDefaults={gain:.6,offset:0,anchor:null};
const defaults={volume:1.25,influence:.75,pipeline:'global',foreground:false,amount:.29,cut:.22,contrast:.78,low:2,high:98,level:.66,background:.15,detail:0,bands:0,feather:8,keep:true};
const cfg={...defaults,people:[]};
let handMarks=[];
let overlay=null,im=null,data='',contours=[],draft=[],tool='',token='',view='source',preview=null,lit=null,idx=0,drag=null,serial=0,timer,busy=false;
const msg=s=>$('msg').textContent=s;
const colors=['#73f5c2','#f7a16d','#81c9ff','#eb92f5','#ffe35d'];
const frame=[[0,0],[1,0],[1,1],[0,1]];
const pink='#ff299b';
let hover=null, closing=null, paintedEdges=[], steps=[];
function resetDraw(){
 tool='';draft=[];steps=[];drag=null;hover=closing=null;
}
function syncDraw(){
 const locked=tool==='polygon';
 $('draw').disabled=locked;
 $('layers').disabled=locked;
 $('anchor').disabled=$('remove').disabled=locked||!contours.length;
 $('flip').hidden=!locked;$('flip').disabled=!steps.at(-1)?.arc;
 $('flipClose').hidden=!locked;$('flipClose').disabled=!closing;
 $('close').disabled=!locked||steps.length<3;
 $('undo').disabled=!steps.length;
 $('cancel').disabled=!locked&&tool!=='ref';
 $('drawTip').hidden=!locked;
 $('count').textContent=locked?steps.length+(steps.length===1?' click':' clicks'):'';
}
function startDraw(){
 if(!im)return msg('Load an image first.');
 if(contours.length>=12)return msg('You can add up to 12 people.');
 resetDraw();view='source';fit();tool='polygon';clearTimeout(timer);serial++;
 paint();msg('Click to add points. Two clicks on the same outline trace the edge between them.');
}
const same=(a,b)=>Math.abs(a[0]-b[0])+Math.abs(a[1]-b[1])<1e-9;
const boundary=i=>i===-1?frame:contours[i];
function pick(e){
 const p=point(e),{width:w,height:h}=c.getBoundingClientRect();
 const radius=(e.pointerType==="touch"?18:10)+1e-7;
 if(e.altKey)return {pt:p,hits:[]};
 if(steps.length>=3&&Math.hypot((p[0]-steps[0].pt[0])*w,(p[1]-steps[0].pt[1])*h)<6)
  return {pt:steps[0].pt,hits:steps[0].hits};
 const options=[...contours,frame].map((poly,k)=>({...Snap.nearest(poly,p,w,h),id:k===contours.length?-1:k}));
 const edge=options.at(-1);
 const corner=frame.find(([x,y])=>Math.abs(p[0]-x)*w<=radius&&Math.abs(p[1]-y)*h<=radius);
 if(corner)edge.pt=corner;
 else if(edge.distance<=radius){
  // Let one click simultaneously land on the frame and a person's endpoint.
  let nearest=radius;
  for(const poly of contours)for(const v of poly){
   if(v[0]!==edge.pt[0]&&v[1]!==edge.pt[1])continue;
   if(!v.some((x,k)=>(x===0||x===1)&&x===edge.pt[k]))continue;
   const d=Math.hypot((v[0]-p[0])*w,(v[1]-p[1])*h);
   if(d<nearest){nearest=d;edge.pt=v}
  }
 }
 const best=edge.distance<=radius?edge:options.sort((a,b)=>a.distance-b.distance)[0];
 if(best.distance>radius)return {pt:p,hits:[]};
 // An endpoint can belong to the photo and to several people at once.
 const hits=[];
 for(const {id} of options){
  const hit=Snap.nearest(boundary(id),best.pt,w,h,0);
  if(hit.distance<1e-5)hits.push({...hit,id,pt:Number.isInteger(hit.pos)?hit.pt:best.pt});
 }
 return {pt:best.pt,hits};
}
function arcBetween(a,b){
 if(!a||!b||same(a.pt,b.pt))return null;
 const arcs=[];
 for(const first of a.hits){
  const last=b.hits.find(t=>t.id===first.id);
  if(!last)continue;
  const paths=Snap.split(boundary(first.id),first,last,c.width,c.height).arcs;
  arcs.push({paths,id:first.id,side:0});
 }
 // Prefer the photo for a run along one side. Else prefer the existing outline.
 const border=arcs.find(o=>o.id===-1);
 return (border?.paths[0].length===2?border:arcs.find(o=>o.id!==-1))||border||null;
}
const pathOf=arc=>arc.paths[arc.side];
function rebuild(){
 draft=[];
 for(const s of steps){
  if(s.arc)draft.push(...pathOf(s.arc).slice(1));else draft.push(s.pt);
 }
 closing=steps.length>=3?arcBetween(steps.at(-1),steps[0]):null;
 hover=null;paint();
}
function addPoint(e){
 const s=pick(e),last=steps.at(-1);
 if(last&&same(last.pt,s.pt))return;
 if(steps.length>=3&&same(steps[0].pt,s.pt))return finishContour();
 s.arc=arcBetween(last,s);
 steps.push(s);rebuild();
 msg(s.arc?'The shared path is pink. Switch arcs or click away from the edge to continue.':
     s.hits.length?'Snapped. Click the same edge again to trace it.':'Keep drawing or press Enter to close the contour.');
}
function undoPoint(){
 if(!steps.length)return;
 steps.pop();rebuild();msg('Last click undone.');
}
function finishContour(){
 if(steps.length<3)return msg('Add at least three points.');
 const next=closing?[...draft,...pathOf(closing).slice(1,-1)]:draft.slice();
 if(next.length>2000||!Snap.simple(next))return msg('Path too long or self-intersecting. Switch arcs, undo the last click or hold Option to skip snapping.');
 // Split the old edges only on commit. This keeps both rasterized sides identical.
 const parents=contours.map((poly,id)=>{
  const add=steps.flatMap(s=>s.hits.filter(t=>t.id===id&&!Number.isInteger(t.pos)));
  return poly.map((pt,pos)=>({pt,pos})).concat(add).sort((a,b)=>a.pos-b.pos).map(t=>t.pt);
 });
 if(parents.some(p=>p.length>2000))return msg('A contour would exceed 2,000 points.');
 contours=[...parents,next];markShared();
 resetDraw();cfg.people.push({...personDefaults});idx=contours.length-1;
 invalidate();update();msg('Contour closed. Shared edges stay pink.');
}
function markShared(){
 const seen=new Set(), marked=new Map();
 for(const poly of contours)poly.forEach((a,i)=>{
  const b=poly[(i+1)%poly.length];
  const key=[a,b].map(p=>p.map(x=>Math.round(x*1e9)).join(',')).sort().join('/');
  if(seen.has(key)||[0,1].some(k=>a[k]===b[k]&&(a[k]===0||a[k]===1)))marked.set(key,[a,b]);
  seen.add(key);
 });
 paintedEdges=[...marked.values()];
}
// Crop coordinates are pixel boundaries in the full processed height map.
let cropBox=null, cropDraft=null, cropDrag=null, fullShape=null, fullLit=null;
const cropKeys=['Left','Top','Right','Bottom'];
function wholeBox(){return [0,0,fullShape[1],fullShape[0]]}
function cropRatio(box){
 return box ? (box[3]-box[1])/(box[2]-box[0]) : im.height/im.width;
}
function cropControls(){
 const editing=!!cropDraft;
 $('applyCrop').disabled=$('resetCrop').disabled=$('cancelCrop').disabled=busy;
 $('crop').disabled=busy||!!tool;
 $('cropPanel').hidden=!editing;
 $('viewTools').hidden=editing;
 for(const key of cropKeys)$('trim'+key).disabled=editing&&busy;
 $('crop').hidden=editing||!preview||!fullShape||Math.min(...fullShape)<2;
 $('crop').textContent=cropBox?'Edit crop':'Crop';
 $('resetCrop').hidden=editing||!cropBox;
 for(const id of ['source','lit','result','run','png','stl','draw','anchor','layers','remove']){
  if(editing)$(id).disabled=true;
  else if(['source','lit','result','run','png','stl'].includes(id))$(id).disabled=id==='run'&&busy;
 }
}
function refreshCrop(){
 const [l,t,r,b]=cropDraft,[h,w]=fullShape;
 const margins=[l,t,w-r,h-b];
 cropKeys.forEach((key,i)=>{
  const field=$('trim'+key);
  field.max=(i%2?h:w)-margins[(i+2)%4]-2;
  field.value=margins[i];
 });
 $('cropSize').textContent=(r-l)+' × '+(b-t)+' px · '+$('width').value+' × '+($('width').value*cropRatio(cropDraft)).toFixed(2)+' mm';
 paint();
}
function drawCrop(){
 const [h,w]=fullShape,[l,t,r,b]=cropDraft;
 const box=c.getBoundingClientRect(),sx=box.width/w,sy=box.height/h;
 ctx.save();
 ctx.scale(c.width/box.width,c.height/box.height);
 ctx.fillStyle='rgba(6,23,26,.68)';
 ctx.beginPath();ctx.rect(0,0,box.width,box.height);ctx.rect(l*sx,t*sy,(r-l)*sx,(b-t)*sy);ctx.fill('evenodd');
 ctx.strokeStyle='#78ffcd';ctx.lineWidth=2;
 ctx.strokeRect(l*sx,t*sy,(r-l)*sx,(b-t)*sy);
 ctx.fillStyle='#78ffcd';ctx.strokeStyle='#104238';ctx.lineWidth=1;
 for(const x of [l,(l+r)/2,r])for(const y of [t,(t+b)/2,b]){
  if(x===(l+r)/2&&y===(t+b)/2)continue;
  ctx.beginPath();ctx.arc(x*sx,y*sy,6,0,2*Math.PI);ctx.fill();ctx.stroke();
 }
 ctx.restore();
}
function cropPoint(e){
 const [x,y]=point(e);
 return [Math.round(x*fullShape[1]),Math.round(y*fullShape[0])];
}
function startCropDrag(e){
 if(cropDrag||busy)return;
 const [x,y]=cropPoint(e),[l,t,r,b]=cropDraft;
 const rect=c.getBoundingClientRect(),hit=e.pointerType==='touch'?22:12;
 const dx=hit*fullShape[1]/rect.width,dy=hit*fullShape[0]/rect.height;
 const horizontal=Math.min(Math.abs(x-l),Math.abs(x-r))<=dx&&y>=t-dy&&y<=b+dy;
 const vertical=Math.min(Math.abs(y-t),Math.abs(y-b))<=dy&&x>=l-dx&&x<=r+dx;
 if(!horizontal&&!vertical&&(x<l||x>r||y<t||y>b))return;
 cropDrag={id:e.pointerId,x,y,box:cropDraft.slice(),horizontal,vertical,left:x<(l+r)/2,top:y<(t+b)/2};
 c.setPointerCapture(e.pointerId);
}
function moveCrop(e){
 const d=cropDrag;
 if(busy||!d||d.id!==e.pointerId)return;
 const [x,y]=cropPoint(e),[h,w]=fullShape,[l,t,r,b]=d.box;
 const clamp=(n,min,max)=>Math.max(min,Math.min(max,n));
 let dx=x-d.x,dy=y-d.y;
 if(!d.horizontal&&!d.vertical){
  dx=clamp(dx,-l,w-r);dy=clamp(dy,-t,h-b);
  cropDraft=[l+dx,t+dy,r+dx,b+dy];
 }else{
  if(d.horizontal)cropDraft[d.left?0:2]=d.left?clamp(l+dx,0,r-2):clamp(r+dx,l+2,w);
  if(d.vertical)cropDraft[d.top?1:3]=d.top?clamp(t+dy,0,b-2):clamp(b+dy,t+2,h);
 }
 refreshCrop();
}
cropKeys.forEach((key,i)=>{
 const field=$('trim'+key);
 field.oninput=()=>{
  if(!cropDraft||field.value==='')return;
  const n=Math.max(0,Math.min(+field.max,Math.round(+field.value)));
  cropDraft[i]=i<2?n:wholeBox()[i]-n;
  refreshCrop();
 };
 field.onchange=()=>{if(cropDraft){if(field.value===''){field.value='0';field.oninput()}else refreshCrop()}};
});
$('crop').onclick=()=>{
 if(!preview||tool||busy)return msg('Finish the current operation before cropping.');
 ReliefView.reset();
 cropDraft=cropBox?cropBox.slice():wholeBox();
 view='lit';$('zoom').value='1';fit();refreshCrop();
 msg('Drag an edge or corner to trim. Drag inside to move the frame.');
};
function leaveCrop(){
 cropDraft=cropDrag=null;fit();estimate();
}
$('cancelCrop').onclick=()=>{leaveCrop();msg('Crop cancelled.')};
$('applyCrop').onclick=()=>{
 const full=wholeBox();
 call('preview',cropDraft.every((v,i)=>v===full[i])?null:cropDraft.slice());
};
$('resetCrop').onclick=()=>call('preview',null);

function canRotate(){
 return view==='lit'&&!!preview&&!cropDraft&&!tool;
}
$('resetView').onclick=()=>{
 ReliefView.reset();
 $('zoom').value='1';
 fit();
 stage.scrollLeft=stage.scrollTop=0;
};
c.onkeydown=e=>{
 if(!canRotate())return;
 const step={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
 if(!step)return;
 e.preventDefault();
 ReliefView.rotate(step[0]*Math.PI/36,step[1]*Math.PI/36,paint);
};
function paint(){
 syncDraw();cropControls();
 $('changes').hidden=!overlay;
 $('photoModel').hidden=!preview;
 $('bust').hidden=!preview;
 $('figures').hidden=!overlay||subjects.length!==2;
 $('legend').hidden=view!=='changes'||!!cropDraft;
 if(view==='changes'&&overlay&&!cropDraft){
  $('orbitBar').hidden=true;
  c.style.cursor='default';c.ariaLabel='Reference effect on original photo';
  ctx.drawImage(im,0,0,c.width,c.height);ctx.drawImage(overlay,0,0,c.width,c.height);return;
 }
 const orbit=canRotate();
 $('orbitBar').hidden=!orbit;
 c.tabIndex=orbit?0:-1;
 c.ariaLabel=orbit?'Shaded relief. Drag or use arrow keys to rotate.':'PhotoSculpt preview';
 c.style.cursor=orbit?'grab':'crosshair';
 if(!im)return;
 if(cropDraft){ctx.drawImage(fullLit,0,0,c.width,c.height);drawCrop();return}
 if(orbit&&ReliefView.active()){
  const width=+$('width').value||160;
  ReliefView.render(ctx,preview,width,width*cropRatio(cropBox),+$('base').value||2,+$('relief').value||6);
  return;
 }
 ctx.drawImage(view==='source'||!preview?im:view==='lit'?lit:preview,0,0,c.width,c.height);
 if(multi&&view==='source')return drawSubjects();
 if(view!=='source'||cfg.pipeline==='global')return;
 const u=c.width/c.getBoundingClientRect().width;
 function line(path,color,size,dash=[]){
  ctx.strokeStyle=color;ctx.lineWidth=size*u;ctx.lineJoin='round';ctx.lineCap='round';
  ctx.setLineDash(dash.map(d=>d*u));ctx.beginPath();
  path.forEach(([x,y])=>ctx.lineTo(x*c.width,y*c.height));ctx.stroke();ctx.setLineDash([]);
 }
 function dot([x,y],color,r){
  ctx.beginPath();ctx.arc(x*c.width,y*c.height,r*u,0,Math.PI*2);ctx.fillStyle=color;ctx.fill();
 }
 function highlight(path,dash=[]){
  line(path,'#32162a',7,dash);line(path,pink,4,dash);
 }
 if(tool==='polygon')line([...frame,frame[0]],'#f7fffc',2,[5,6]);
 contours.forEach((poly,i)=>{
  const color=colors[i%5];
  line([...poly,poly[0]],color,i===idx?3:2);ctx.fillStyle=color+'29';ctx.fill();
  for(const p of poly)dot(p,color,2.6);
  const ref=cfg.people[i].anchor;
  if(ref){ctx.beginPath();ctx.arc(ref[0]*c.width,ref[1]*c.height,ref[2]*Math.min(c.width,c.height),0,Math.PI*2);ctx.setLineDash([6*u,5*u]);ctx.stroke();ctx.setLineDash([])}
 });
 paintedEdges.forEach(path=>highlight(path));
 if(tool!=='polygon')return;
 if(draft.length){
  line(draft,'#142d37',5);line(draft,'#fff291',2.5);
  for(const step of steps)if(step.arc)highlight(pathOf(step.arc));
  if(closing)highlight(pathOf(closing),[6,6]);
  else if(steps.length>=3)line([draft.at(-1),draft[0]],'#fff',1.5,[4,5]);
  for(const s of steps){dot(s.pt,'#162b31',5);dot(s.pt,s.hits.length?pink:'#fff291',3.3)}
 }
 if(hover){
  const arc=arcBetween(steps.at(-1),hover);
  if(arc)highlight(pathOf(arc),[3,6]);
  else if(draft.length)line([draft.at(-1),hover.pt],'#fff291',1.7,[5,5]);
  dot(hover.pt,'#142d37',6);dot(hover.pt,hover.hits.length?pink:'#fff',4);
 }
}
function invalidate(){
 ReliefView.reset();
 const hadCrop=!!cropBox;
 overlay=null;serial++;token='';preview=lit=fullLit=fullShape=cropBox=cropDraft=cropDrag=null;
 view='source';clearTimeout(timer);fit();if(hadCrop)estimate();
}
function range(group,obj,key,label,min,max,step){
 const initial=(group==='local'?personDefaults:defaults)[key];
 const row=document.createElement('div'),caption=document.createElement('label');
 const out=document.createElement('output'),input=document.createElement('input');
 const reset=document.createElement('button');
 row.className='sliderRow';
 caption.textContent=label;
 if(input.dataset)input.dataset.setting=key;
 Object.assign(input,{id:'slider-'+key,type:'range',min,max,step,value:obj[key]});
 caption.htmlFor=input.id;
 Object.assign(reset,{type:'button',className:'sliderReset',textContent:'Default',
  title:'Reset '+label+' to '+initial,ariaLabel:'Reset '+label+' to default ('+initial+')'});
 function display(){
  out.textContent=key==='feather' && +input.value===0?'0 · exact':input.value;
  reset.disabled=+input.value===initial;
 }
 input.oninput=()=>{obj[key]=+input.value;display();schedule()};
 reset.onclick=()=>{input.value=initial;input.oninput()};
 display();
 caption.append(out,input);
 row.append(caption,reset);
 $(group).append(row)
}
function update(){
 $('layers').replaceChildren(...contours.map((_,i)=>new Option('Person '+(i+1),i)));
 $('layers').selectedIndex=idx;$('local').replaceChildren();
 $('remove').disabled=$('anchor').disabled=!contours.length;
 if(cfg.people[idx]){range('local',cfg.people[idx],'offset','Offset',-.7,.7,.01);range('local',cfg.people[idx],'gain','Amplitude',0,1.5,.01)}
 paint()
}
for(const a of [['low','Clip min · percentile',0,49,.1],['high','Clip max · percentile',51,100,.1],['bands','Filtered depth detail',0,2,.05],['detail','Local detail',0,2,.05],['background','Background height',0,1,.01]])range('global',cfg,...a);
for(const [id,title,value,min,max] of [['width','Width · mm',160,10,500],['base','Base · mm',2,.5,20],['relief','Relief · mm',6,.1,35],['pitch','XY pitch · mm',.2,.08,1]]){
 let label=document.createElement('label');label.textContent=title;
 let input=document.createElement('input');Object.assign(input,{type:'number',id,min,max,step:'any',value,oninput:()=>{estimate();schedule()}});label.append(input);$('dims').append(label)
}
const stage=c.parentElement;
function fit(){
 if(!im){paint();return}
 const cropped=view!=='source'&&view!=='changes'&&!cropDraft&&cropBox;
 const ratio=cropped?1/cropRatio(cropBox):im.width/im.height;
 if(fullShape){
  const w=cropped?cropBox[2]-cropBox[0]:fullShape[1],h=cropped?cropBox[3]-cropBox[1]:fullShape[0];
  if(c.width!==w||c.height!==h){c.width=w;c.height=h}
 }
 const width=Math.min(stage.clientWidth,innerHeight*.62*ratio)*Number($('zoom').value);
 c.style.width=width+'px';c.style.height=width/ratio+'px';paint();
}
$('zoom').onchange=fit;
window.addEventListener('resize',fit);
function estimate(){
 if(!im)return;
 if(cropDraft)refreshCrop();
 const w=+$('width').value,h=w*cropRatio(cropBox),p=+$('pitch').value;
 if(!(w>0&&p>0))return;
 const count=q=>Math.max(3,Math.ceil(w/q)+1)*Math.max(3,Math.ceil(h/q)+1);
 let step=p,warning='';
 if(count(p)>1600000){
   let lo=p,hi=Math.max(w,h);
   for(let i=0;i<48;i++){let mid=(lo+hi)/2;if(count(mid)>1600000)lo=mid;else hi=mid}
   step=hi;warning=' · XY pitch automatically adjusted to ≈ '+step.toFixed(3)+' mm to fit the memory limit.';
 }
 $('estimate').textContent=w+' × '+h.toFixed(2)+' mm · ≈ '+(2*count(step)/1e6).toFixed(2)+' million triangles'+warning;
}
$('file').onchange=async e=>{
 const file=e.target.files[0];if(!file)return;if(file.size>24e6)return msg('Maximum 24 MB.');
 const reader=new FileReader();reader.onload=async()=>{
 const img=new Image();img.src=reader.result;await img.decode();
 handMarks=[];$('joinNearby').checked=false;subjects=[];refreshSubjects();resetDraw();im=img;data=reader.result.split(',')[1];cfg.people=[];contours=[];markShared();draft=[];idx=0;tool='';
 const s=Math.min(1,2048/Math.max(im.width,im.height));c.width=Math.max(1,Math.round(im.width*s));c.height=Math.max(1,Math.round(im.height*s));
 $('zoomBar').hidden=false;$('zoom').value='1';$('aspect').textContent=im.width+' × '+im.height+' px';
 $('tip').hidden=true;c.hidden=false;invalidate();update();fit();estimate();msg($('guide').textContent);};reader.readAsDataURL(file)
};
function changeModel(){
 const base=$('network').value==='base';
 $('modelHint').textContent=(base?'Base · noncommercial use · CC BY-NC 4.0':'Small · fast · Apache 2.0')+(+$('resolution').value===1036?' · High memory use':'');
 invalidate();
 msg(im?'Selection changed. Click Calculate depth.':'Load a photo.');
}
$('network').onchange=$('resolution').onchange=changeModel;$('mode').onchange=()=>{$('mapTools').hidden=$('mode').value!=='map';$('resGroup').hidden=$('mode').value==='map';invalidate()};
$('draw').onclick=startDraw;
$('flip').onclick=()=>{const a=steps.at(-1)?.arc;if(a){a.side=1-a.side;rebuild()}};
$('flipClose').onclick=()=>{if(closing){closing.side=1-closing.side;paint()}};
$('close').onclick=finishContour;
$('undo').onclick=undoPoint;
window.addEventListener('keydown',e=>{
 if(cropDraft&&!busy&&e.key==='Escape'){e.preventDefault();$('cancelCrop').onclick();return}
 if(tool!=='polygon'||e.target?.matches?.('input,textarea,select,[contenteditable=true]'))return;
 if(e.key==='Backspace'||e.key==='Delete'||((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='z'&&!e.shiftKey)){
  e.preventDefault();undoPoint();
 }else if(e.key==='Escape'){e.preventDefault();$('cancel').onclick()}
 else if(e.key==='Enter'&&e.target?.tagName!=='BUTTON'){e.preventDefault();finishContour()}
});
$('cancel').onclick=()=>{resetDraw();paint();msg($('guide').textContent)};
$('layers').onchange=e=>{idx=+e.target.value;view='source';fit();update()};
$('remove').onclick=()=>{contours.splice(idx,1);markShared();cfg.people.splice(idx,1);idx=0;invalidate();update()};
$('anchor').onclick=()=>{view='source';tool='ref';fit();msg('Drag out from the center of the face. Click once to clear the reference.')};
function point(e){let r=c.getBoundingClientRect();return [(e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height].map(x=>Math.max(0,Math.min(1,x)))}
c.onpointerdown=e=>{if(e.button>0)return;if(canRotate())return ReliefView.start(e);if(cropDraft)return startCropDrag(e);
 if(multi&&view==='source'){
  if(subjects.length>=4)return msg('Four people maximum.');
  subjects.push({mark:point(e),refs:[]});refreshSubjects();invalidate();
  return msg('Add references for Person '+subjects.length+' under People & references.');
 }
 if(view!=='source'||cfg.pipeline==='global')return;if(tool==='polygon'){addPoint(e)}else if(tool==='ref'){drag=point(e);c.setPointerCapture(e.pointerId)}};
c.onpointerleave=()=>{if(hover){hover=null;paint()}};
c.onpointermove=e=>{
 if(canRotate())return ReliefView.move(e,paint);
 if(cropDraft)return moveCrop(e);
 if(tool==='polygon'&&e.pointerType!=='touch'){hover=pick(e);paint();return}
 if(!drag)return;let [x,y]=point(e);let rad=Math.min(1,Math.hypot((x-drag[0])*c.width,(y-drag[1])*c.height)/Math.min(c.width,c.height));cfg.people[idx].anchor=rad>.008?[...drag,rad]:null;paint()};
c.onpointerup=e=>{if(canRotate())return ReliefView.end(e,paint);if(cropDrag?.id===e.pointerId){moveCrop(e);cropDrag=null;return}if(drag){c.onpointermove(e);drag=null;tool='';schedule()}};
c.onpointercancel=e=>{drag=cropDrag=null;ReliefView.end(e,paint)};
c.onlostpointercapture=e=>ReliefView.end(e,paint);
$('keep').onchange=e=>{cfg.keep=e.target.checked;schedule()};
function schedule(){clearTimeout(timer);if(token)timer=setTimeout(()=>call('preview'),220)}
function shade(img){let canvas=document.createElement('canvas');canvas.width=img.width;canvas.height=img.height;
 let g=canvas.getContext('2d');g.drawImage(img,0,0);let frame=g.getImageData(0,0,img.width,img.height),v=frame.data,old=v.slice(),stride=4*img.width;
 for(let i=stride+4;i<v.length-stride-4;i+=4){let dx=(old[i+4]-old[i-4])*.07,dy=(old[i+stride]-old[i-stride])*.07;
 let l=35+185*Math.max(0,(.72+.48*dx+.5*dy)/Math.hypot(dx,dy,1));v[i]=l;v[i+1]=l*.95;v[i+2]=l*.86}
 g.putImageData(frame,0,0);return canvas}
async function call(action,nextCrop=undefined){
 const applying=nextCrop!==undefined;
 if(applying&&busy)return msg('Please wait for the preview and try again.');
 if(cropDraft&&action!=='preview')return msg('Apply or cancel the crop first.');
 if(tool==='polygon')return msg('Finish or cancel the drawing.');
 if(!im||(cfg.pipeline!=='global'&&(!contours.length||draft.length)))return msg('Load an image and close the contours.');
 if(!token&&action!=='infer')return msg('Calculate depth first.');
 if(busy){if(action==='preview')schedule();else msg('Wait for the current operation to finish.');return}
 clearTimeout(timer);busy=true;cropControls();$('run').disabled=true;const id=++serial;
 try{
 msg(action==='infer'?'Calculating depth for the scene and selections…':'Processing…');
 let body={action,token,network:$('network').value,resolution:+$('resolution').value,mode:$('mode').value,settings:cfg};
 const selected=applying?nextCrop:cropBox;
 if(selected)body.crop_box=selected;
 if(action==='infer'){
 if(multi){
  if(loadingRefs||!subjects.length||subjects.some(p=>!p.refs.length))throw Error('Mark each nose and add at least one photo per person.');
  body.subjects=subjects;
 }
 Object.assign(body,{image:data,contours:cfg.pipeline==='global'?[]:contours});
 const rgb=$('rgb').files[0];
 if(rgb&&body.mode==='map'){
 if(rgb.size>24e6)throw Error('Maximum 24 MB RGB.');
 body.top=+$('top').value;
 body.rgb=await new Promise((resolve,reject)=>{let r=new FileReader();r.onload=()=>resolve(r.result.split(',')[1]);r.onerror=reject;r.readAsDataURL(rgb)})
 }
 }
 for(let k of ['width','base','relief','pitch'])body[k]=+$(k).value;
 let r=await requestCloud(body,id);
 if(id!==serial)return;
 if(['png','stl'].includes(action)){const a=document.createElement('a');a.href=URL.createObjectURL(await r.blob());a.download='relief.'+action;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);msg('Export ready.');return}
 let j=await r.json(),img=new Image();img.src='data:image/png;base64,'+j.png;await img.decode();if(id!==serial)return;
 const shaded=new Image();shaded.src='data:image/png;base64,'+j.lit;await shaded.decode();if(id!==serial)return;
 let overview=shaded;
 if(j.full_lit){
  overview=new Image();overview.src='data:image/png;base64,'+j.full_lit;
  await overview.decode();if(id!==serial)return;
 }
 let map=null;
 if(j.overlay){map=new Image();map.src='data:image/png;base64,'+j.overlay;await map.decode();if(id!==serial)return}
 overlay=map;
 fullShape=j.full_shape;fullLit=overview;
 if(applying){handMarks=[];ReliefView.reset();cropBox=nextCrop;cropDraft=cropDrag=null;view='lit'}
 token=j.token;preview=img;lit=shaded;view=view==='changes'&&overlay?'changes':((multi&&action==='infer')||view==='lit'?'lit':'result');fit();estimate();msg([j.info,j.shape.slice().reverse().join(' × ')+' px',...j.warnings].join(' · '));
 }catch(e){if(id===serial)msg(e.message)}finally{busy=false;cropControls()}
}
$('run').onclick=()=>call('infer');for(let k of ['png','stl'])$(k).onclick=()=>call(k);
for(let k of ['source','lit','result','changes'])$(k).onclick=()=>{if(k!=='source'&&tool==='polygon')return msg('Close or cancel the contour.');if(k!=='source'&&!preview)return msg('Calculate depth.');view=k;fit()};
update()


range('all',cfg,'amount','RGB texture · mm',0,.6,.01)
range('level',cfg,'level','Shared level',0,1,.01)
range('fade',cfg,'feather','Transition radius · px',0,100,1)
range('scene',cfg,'cut','Background threshold',0,1,.01)
range('contrast',cfg,'contrast','Local contrast',0,2,.01)
$('top').oninput=$('rgb').onchange=invalidate
$('foreground').onchange=e=>{
 cfg.foreground=e.target.checked;
 $('scene').hidden=!cfg.foreground;
 schedule();
};
function modeChange(){
 if(tool==='polygon'&&draft.length){$('pipeline').value=cfg.pipeline;return msg('Close or cancel the contour before switching modes.')}
 const p=cfg.pipeline=$('pipeline').value,fast=p==='global';
 for(const key of ['persons','drawing','level'])$(key).hidden=fast;
 $('drawing').style.display=fast?'none':'flex';
 $('fade').hidden=fast;$('filterRow').hidden=!fast;$('scene').hidden=p==='classic'||(fast&&!cfg.foreground);
 $('classic').hidden=p!=='classic';$('contrast').hidden=fast||p==='classic';
 $('guide').textContent={
 global:'Uses the whole photo. Enable background filtering under Scene and texture if needed.',
 individual:'Draw one outline per person. Click twice on the same edge to follow it.',
 classic:'Draw outlines and adjust depth clipping and background height.'
 }[p];
 resetDraw();invalidate();update();msg($('guide').textContent);
}
// The two workspaces share a primary photo. Reference pixels only travel on infer.
let multi=false, subjects=[], previous={}, loadingRefs=false;
function refreshSubjects(){
 const list=$('subjects');
 list.replaceChildren();
 subjects.forEach((person,i)=>{
  const card=document.createElement('div');
  card.className='subject';
  const label=document.createElement('strong');
  label.textContent='Person '+(i+1)+' · '+person.refs.length+'/6';
  const remove=document.createElement('button');
  remove.textContent='Remove';
  remove.onclick=()=>{subjects.splice(i,1);refreshSubjects();invalidate()};
  const row=document.createElement('div');row.className='line';row.append(label,remove);
  const grid=document.createElement('div');grid.className='refGrid';
  person.refs.forEach((ref,n)=>{
   const item=document.createElement('div'),photo=document.createElement('button');
   photo.className='refPhoto';photo.title='Tap the nose to select a face';
   const image=new Image();image.src='data:image/jpeg;base64,'+ref.image;
   image.alt='Reference '+(n+1)+' for person '+(i+1);
   photo.append(image);
   if(ref.mark){
    const pin=document.createElement('span');
    pin.style.left=ref.mark[0]*100+'%';pin.style.top=ref.mark[1]*100+'%';photo.append(pin);
   }
   photo.onclick=e=>{
    const r=image.getBoundingClientRect();
    if(!e.detail)return;
    ref.mark=[(e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height].map(v=>Math.max(0,Math.min(1,v)));
    refreshSubjects();invalidate();
   };
   const clear=document.createElement('button');clear.textContent='× Remove '+(n+1);
   clear.onclick=()=>{person.refs.splice(n,1);refreshSubjects();invalidate()};
   item.append(photo,clear);grid.append(item);
  });
  const add=document.createElement('button');add.className='primary';add.textContent='+ Add photos';
  add.disabled=loadingRefs||person.refs.length>=6;
  add.onclick=()=>{
   const files=document.createElement('input');files.type='file';files.accept='image/jpeg,image/png';files.multiple=true;
   files.onchange=async()=>{
    if(!files.files.length||!subjects.includes(person))return;
    if(files.files.length+person.refs.length>6)return msg('Choose up to six photos per person.');
    loadingRefs=true;refreshSubjects();invalidate();
    try{
     const batch=[];
     for(const file of files.files){
      if(file.size>24e6)throw Error('Use JPG or PNG up to 24 MB.');
      const img=new Image(),url=URL.createObjectURL(file);
      try{
       img.src=url;await img.decode();
       const tmp=document.createElement('canvas'),s=Math.min(1,1280/Math.max(img.width,img.height));
       tmp.width=Math.max(1,Math.round(img.width*s));tmp.height=Math.max(1,Math.round(img.height*s));
       tmp.getContext('2d').drawImage(img,0,0,tmp.width,tmp.height);
       batch.push({image:tmp.toDataURL('image/jpeg',.9).split(',')[1]});
      }finally{URL.revokeObjectURL(url)}
     }
     if(subjects.includes(person)){person.refs.push(...batch);invalidate();msg('For group photos, tap the correct nose in each thumbnail.')}
    }catch(e){msg('Cannot load references. Choose JPG or PNG up to 24 MB each.')}
    finally{loadingRefs=false;refreshSubjects()}
   };
   files.click();
  };
  card.append(row,grid,add);list.append(card);
 });
 $('emptyPeople').hidden=!!subjects.length;
}
function drawSubjects(){
 const r=15*c.width/Math.max(1,c.getBoundingClientRect().width);
 ctx.save();ctx.textAlign='center';ctx.textBaseline='middle';ctx.font='bold '+r+'px system-ui';
 subjects.forEach(({mark:[x,y]},i)=>{
  ctx.fillStyle=colors[i];ctx.strokeStyle='#143433';ctx.lineWidth=r*.13;
  ctx.beginPath();ctx.arc(x*c.width,y*c.height,r,0,Math.PI*2);ctx.fill();ctx.stroke();
  ctx.fillStyle='#143433';ctx.fillText(String(i+1),x*c.width,y*c.height);
 });
 ctx.restore();
}
function workspace(next){
 if(next===multi)return;
 if(busy||loadingRefs||cropDraft||tool)return msg('Finish the current operation first.');
 multi=next;
 const fields=['mode','pipeline','network','relief'];
 if(next){
  previous=Object.fromEntries(fields.map(k=>[k,$(k).value]));
  $('mode').value='photo';$('network').value='small';$('pipeline').value='global';
  $('relief').value=18;
 }else for(const k of fields)$(k).value=previous[k];
 for(const k of ['mode','pipeline','network'])$(k).disabled=multi;
 $('mapTools').hidden=$('mode').value!=='map';$('resGroup').hidden=!$('mapTools').hidden;
 $('singleTab').setAttribute('aria-pressed',String(!multi));
 $('multiTab').setAttribute('aria-pressed',String(multi));
 $('multiPanel').hidden=!multi;
 $('tip').textContent=multi?'Load your main photo, then tap each nose.':'Load a photo or a depth map.';
 changeModel();modeChange();estimate();refreshSubjects();
 if(multi){
  $('guide').textContent='Tap each nose once, then add photos under People & references. Up to four people.';
  msg($('guide').textContent);
 }
}
$('singleTab').onclick=()=>workspace(false);
$('multiTab').onclick=()=>workspace(true);
range('faceControls',cfg,'volume','Face volume',0,2,.01);
range('faceControls',cfg,'influence','Reference influence',0,1,.01);

$('pipeline').onchange=modeChange;modeChange()

// One group uses the same relief settings and crop as the active session.
const bustDialog=$('bustDialog'), sculpture=$('sculpture');
let statue=null, bustRequest=0, figuresMode=false, photoMode=false;
const heights=[110,160];
function drawStatue(){
 if(!statue||!bustDialog.open)return;
 const span=statue.span;
 ReliefView.render(sculpture.getContext('2d'),statue.mesh,span,span,0,0,photoMode?$('inspectionLight').value:'studio');
}
let detailSource=null,detailRGB='';
function sculpturePhoto(){
 if(im!==detailSource){
  if(Math.max(im.width,im.height)<=1536)detailRGB=data;
  else{
   const temp=document.createElement('canvas'),s=1536/Math.max(im.width,im.height);
   temp.width=Math.max(1,Math.round(im.width*s));temp.height=Math.max(1,Math.round(im.height*s));
   temp.getContext('2d').drawImage(im,0,0,temp.width,temp.height);
   detailRGB=temp.toDataURL('image/jpeg',.95).split(',')[1];
  }
  detailSource=im;
 }
 return detailRGB;
}
function bustInputs(){
 if(photoMode)return {rgb:overlay?sculpturePhoto():'',definition:+$('definition').value/100,
  solid_heads:!!overlay&&$('solidHeads').checked,contour_fit:$('contourFit').checked,shadow_guard:$('shadowGuard').checked,join_nearby:!!overlay&&$('joinNearby').checked,hand_marks:overlay?handMarks:[],hand_strength:+$('handStrength').value/100,token,settings:cfg,crop_box:cropBox,width:+$('width').value,base:+$('base').value,
  relief:+$('relief').value,pitch:+$('pitch').value,group_cut:+$('groupCut').value,anatomy:overlay?+$('anatomy').value/100:0,rear_scale:+$('rearScale').value/100};
 if(figuresMode)return {token,settings:cfg,relief:+$('relief').value,bust_height:+$('bustHeight').value,
  figure_pose:$('figurePose').value,figure_arm:$('figureArm').value,
  figure_ratio:+$('figureRatio').value/100,figure_hair:$('figureHair').checked};
 return {token,settings:cfg,crop_box:cropBox,relief:+$('relief').value,group_cut:+$('groupCut').value,bust_height:+$('bustHeight').value};
}
async function requestBust(download=false){
 const key=++bustRequest;
 const args=bustInputs();
 const message=$('bustMessage');
 $('saveBust').disabled=true;
 if(!download){
  statue=null;if(!photoMode)ReliefView.reset();sculpture.getContext('2d').clearRect(0,0,900,900);
 }
 if(!photoMode&&!$('bustHeight').checkValidity())return message.textContent='Choose a height from 50 to 240 mm.';
 message.textContent=download?'Building closed STL…':'Building group…';
 try{
  const kind=photoMode?'sculpture':figuresMode?'figures':'bust';
  const response=await sendJob({...args,action:kind+(download?'':'_preview')});
  if(download){
   const blob=await response.blob();if(key!==bustRequest)return;
   const a=document.createElement('a');a.href=URL.createObjectURL(blob);
   a.download=photoMode?'PhotoSculpt-sculpture.stl':'PhotoSculpt-'+(args.figure_pose||'group')+'-'+args.bust_height+'mm.stl';
   a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
   message.textContent='STL ready. Check chin and shoulder supports in your slicer.';
  }else{
   const data=await response.json();if(key!==bustRequest)return;
   const height=photoMode?data.height:args.bust_height;
   statue={mesh:ReliefView.portrait(data,height),span:photoMode?Math.max(height,Math.hypot(data.width,data.depth))*1.07:figuresMode?Math.max(args.bust_height,Math.hypot(data.width,data.depth))*1.09:Math.hypot(data.width,args.bust_height,data.depth)*1.02};
   drawStatue();
   message.textContent=[data.width,data.depth,height].map(n=>n.toFixed(1)).join(' × ')+' mm · Drag to rotate.'+
    (data.discarded?' Separate regions were removed. Check all subjects.':'');
  }
 }catch(e){if(key===bustRequest)message.textContent=e.message}
 finally{if(key===bustRequest)$('saveBust').disabled=!statue}
}
$('bust').onclick=()=>openModel(false);
$('figures').onclick=()=>openModel(true);
$('photoModel').onclick=()=>openModel(false,true);
function openModel(pair,photo=false){
 if(!token||!preview||busy||tool)return msg('Finish calculating the relief first.');
 figuresMode=pair;
 photoMode=photo;
 $('lightRow').hidden=!photo;
 $('modelHeight').hidden=photo;
 $('rearControls').hidden=!photo;
 $('sculptureFaceControls').hidden=!overlay;
 $('faceHint').hidden=!!overlay;
 $('bustTitle').textContent=photo?'Photo sculpture':pair?'Stylized pair · Beta':'Group relief';
 $('groupIntro').hidden=pair||photo;
 $('figureControls').hidden=!pair;
 $('cutControls').hidden=pair||cfg.pipeline!=='global';
 $('bustHeight').value=heights[+pair];
 $('saveBust').textContent=photo?'Export sculpture STL':pair?'Export figures STL':'Export group STL';
 if(photo&&overlay)drawHands();
 ReliefView.reset();bustDialog.showModal();requestBust();
};
function bustChanged(){
 if(bustDialog.open&&$('bustHeight').checkValidity())heights[+figuresMode]=+$('bustHeight').value;
 $('ratioValue').textContent=$('figureRatio').value+'%';
 $('ratioReset').disabled=+$('figureRatio').value===100;
 bustRequest++;$('saveBust').disabled=true;
 for(const id of ['definition','handStrength']){
  $(id+'Value').textContent=$(id).value+'%';
  $(id+'Reset').disabled=$(id).value===$(id).defaultValue;
 }
 $('anatomyValue').textContent=$('anatomy').value+'%';
 $('anatomyReset').disabled=+$('anatomy').value===80;
 $('rearValue').textContent=$('rearScale').value+'%';
 $('rearReset').disabled=+$('rearScale').value===100;
 $('groupValue').textContent=(+$('groupCut').value).toFixed(2);
 $('groupReset').disabled=+$('groupCut').value===.30;
}
function drawHands(){
 const [l,t,r,b]=cropBox||wholeBox(), [h,w]=fullShape;
 const canvas=$('handCanvas'),g=canvas.getContext('2d');
 canvas.width=r-l;canvas.height=b-t;
 g.drawImage(im,l*im.width/w,t*im.height/h,(r-l)*im.width/w,(b-t)*im.height/h,0,0,r-l,b-t);
 for(const [x,y] of handMarks){
  g.beginPath();g.arc(x*canvas.width,y*canvas.height,canvas.width*.018,0,2*Math.PI);
  g.lineWidth=canvas.width*.009;g.strokeStyle='#123';g.stroke();
  g.lineWidth=canvas.width*.005;g.strokeStyle='#65ffcf';g.stroke();
 }
 $('handCount').textContent=handMarks.length;
 $('undoHand').disabled=$('clearHands').disabled=!handMarks.length;
}
function updateHands(){drawHands();requestBust()}
$('handCanvas').onclick=e=>{
 if(handMarks.length>=8){$('bustMessage').textContent='Eight marks maximum. Undo one to move it.';return}
 const box=e.currentTarget.getBoundingClientRect();
 handMarks.push([(e.clientX-box.left)/box.width,(e.clientY-box.top)/box.height]);
 updateHands();
};
$('undoHand').onclick=()=>{handMarks.pop();updateHands()};
$('clearHands').onclick=()=>{handMarks=[];updateHands()};
for(const id of ['definition','handStrength']){
 $(id).oninput=bustChanged;
 $(id).onchange=()=>requestBust();
 $(id+'Reset').onclick=()=>{$(id).value=$(id).defaultValue;bustChanged();requestBust()};
}
$('inspectionLight').onchange=drawStatue;
$('solidHeads').onchange=$('contourFit').onchange=$('shadowGuard').onchange=$('joinNearby').onchange=()=>requestBust();
$('anatomy').oninput=bustChanged;
$('anatomy').onchange=()=>requestBust();
$('anatomyReset').onclick=()=>{$('anatomy').value=80;bustChanged();requestBust()};
$('rearScale').oninput=bustChanged;
$('rearScale').onchange=()=>requestBust();
$('rearReset').onclick=()=>{$('rearScale').value=100;bustChanged();requestBust()};
$('ratioReset').onclick=()=>{$('figureRatio').value=100;bustChanged();requestBust()};
for(const k of ['figurePose','figureArm','figureHair','figureRatio'])$(k).onchange=()=>requestBust();
$('figureRatio').oninput=$('groupCut').oninput=$('bustHeight').oninput=bustChanged;
$('groupCut').onchange=$('bustHeight').onchange=()=>requestBust();
$('groupReset').onclick=()=>{$('groupCut').value=.30;bustChanged();requestBust()};
bustChanged();
$('saveBust').onclick=()=>requestBust(true);
$('closeBust').onclick=()=>bustDialog.close();
bustDialog.onclose=()=>{bustRequest++;statue=null;ReliefView.reset();paint()};
$('resetBust').onclick=()=>{ReliefView.reset();drawStatue()};
sculpture.onpointerdown=e=>{if(statue)ReliefView.start(e)};
sculpture.onpointermove=e=>ReliefView.move(e,drawStatue);
sculpture.onpointerup=sculpture.onpointercancel=e=>ReliefView.end(e,drawStatue);
sculpture.onkeydown=e=>{
 const a={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
 if(a){e.preventDefault();ReliefView.rotate(a[0]*.1,a[1]*.1,drawStatue)}
};
