// Exercise the canvas event handlers with a minimal DOM in Node.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const item=()=>({parentElement:{clientWidth:1000},style:{},children:[],append(...items){this.children.push(...items)},replaceChildren(...items){this.children=items},getBoundingClientRect:()=>({width:1000,height:800,left:0,top:0}),getContext:()=>new Proxy({},{get:()=>()=>{}})});
const elements=Object.fromEntries([...fs.readFileSync('frontend/index.html','utf8').matchAll(/id="(.*?)"/g)].map(m=>[m[1],item()]));
elements.pipeline.value='global';
let handler;const sandbox=vm.createContext({key:e=>handler(e),window:{addEventListener(t,fn){if(t==="keydown")handler=fn}},innerHeight:900,document:{getElementById:id=>elements[id],createElement:item},Option:function(){},console,assert,cancelAnimationFrame:clearTimeout,clearTimeout,setTimeout});
for(const f of ['snap','relief-view','app'])vm.runInContext(fs.readFileSync('frontend/'+f+'.js','utf8'),sandbox);
const shapes=vm.runInContext(`
im={width:1000,height:800};c.width=1000;c.height=800;
assert.equal(cfg.foreground,false);assert($('scene').hidden);
$('foreground').onchange({target:{checked:true}});assert(!$('scene').hidden);
$('foreground').onchange({target:{checked:false}});assert($('scene').hidden);
$('pipeline').value='individual';modeChange();
function click(id){assert(!$(id).disabled,id);$(id).onclick()}
function pt(x,y,altKey=false){c.onpointerdown({clientX:x,clientY:y,altKey})}
click('draw');pt(100,50);pt(500,50);pt(550,400);pt(500,750);pt(100,750);click('close');
assert.equal(contours.length,1);
click('draw');pt(900,225);pt(526,225);pt(526,575);
assert.equal(steps[2].arc.paths[0].length,3);assert.equal(draft.length,4);
click('flip');assert.equal(draft.length,7);
click('undo');assert.equal(draft.length,2);
pt(526,575);pt(900,575);click('close');
assert.equal(contours.length,2);assert.equal(contours[0].length,7);
assert.equal(contours[1].length,5);
assert.deepEqual(contours[0].slice(2,5),contours[1].slice(1,4));
assert.equal(paintedEdges.length,2);
click('draw');pt(7,80);pt(55,4);
assert.deepEqual(draft.map(p=>p.map(x=>+x.toFixed(8))),[[0,.1],[0,0],[.055,0]]);
key({key:'z',metaKey:true,preventDefault(){}});assert.equal(draft.length,1);
pt(55,4);pt(65,91);
key({key:'Backspace',preventDefault(){}});assert.equal(draft.length,3);
pt(60,86);click('close');assert.equal(contours.length,3);assert.equal(paintedEdges.length,4);
click('draw');pt(6,600,true);assert.equal(draft[0][0],.006);click('cancel');
click('draw');pt(4,700);pt(70,700);pt(70,797);assert(closing);click('close');
assert.deepEqual(contours.at(-1).at(-1),[0,1]);
click('draw');pt(998,1);pt(998,793);assert.deepEqual(draft,[[1,0],[1,1]]);click('cancel');
click('draw');pt(950,300);pt(900,300);pt(900,450);pt(990,450);pt(998,300);
assert(steps[2].arc);assert(steps[4].arc);click('close');assert.equal(contours.length,5);
click('remove');assert.equal(contours.length,4);

'OK · automatic snap, undo, frame, closing, highlight'`,sandbox);
console.log(shapes);
vm.runInContext(`
for(const [width,height] of [[640,480],[480,640],[640,40],[40,640]]){
 im={width,height};
 for(const zoom of [1,2,4,8]){
  $('zoom').value=zoom;fit();
  assert(Math.abs(parseFloat(c.style.width)/parseFloat(c.style.height)-width/height)<1e-8);
 }
}
`,sandbox);

vm.runInContext(`
{
 const values={amount:.29,cut:.22,contrast:.78,low:2,high:98,level:.66,background:.15,detail:0,bands:0,feather:8,offset:0,gain:.6};
 contours=contours.slice(0,2);cfg.people=[{gain:1.2,offset:.3},{gain:1,offset:.2}];
 idx=0;update();
 let total=0;
 for(const id of ['all','level','fade','scene','contrast','global','local']){
  for(const [caption,reset] of $(id).children.map(row=>row.children)){
   const [out,input]=caption.children,key=input.id.slice(7);
   const target=id==='local'?cfg.people[0]:cfg;
   input.value=values[key]===input.min?input.max:input.min;
   input.oninput();
   assert.equal(reset.disabled,false);
   reset.onclick();
   assert.equal(target[key],values[key]);
   assert.equal(out.textContent,values[key]);
   assert.equal(reset.disabled,true);
   total++;
  }
 }
 assert.equal(total,12);
 assert.equal(cfg.people[1].gain,1);
 assert.equal(cfg.people[1].offset,.2);
}
`,sandbox);

// Camera controls operate on the preview only. Crop and depth editing take priority.
vm.runInContext(`
preview=lit={};view='lit';tool='';cropBox=[2,2,12,16];
$('zoom').value='2';
assert(canRotate());
let queued;
globalThis.requestAnimationFrame=fn=>{queued=fn;return 1};
const pointer={pointerId:1,clientX:0,clientY:0,currentTarget:c,button:0};
c.setPointerCapture=()=>{};
c.onpointerdown(pointer);
c.onpointermove({...pointer,clientX:20,clientY:10});
assert(ReliefView.active());
$('resetView').onclick();
assert(!ReliefView.active());
assert.equal($('zoom').value,'1');
assert.deepEqual(cropBox,[2,2,12,16]);
cropDraft=cropBox.slice();assert(!canRotate());
cropDraft=null;view='source';assert(!canRotate());
view='result';assert(!canRotate());
`,sandbox);

// A pitch change at fixed yaw may clip corners but must not shrink the plate.
{
 const fake={
  drawImage(){},putImageData(){},
  getImageData:()=>({data:new Uint8ClampedArray(16)}),
  createImageData:(w,h)=>({data:new Uint8ClampedArray(w*h*4)})
 };
 const camera=vm.createContext({window:{devicePixelRatio:1},document:{
  createElement:()=>({getContext:()=>fake})},requestAnimationFrame:fn=>{fn();return 0}});
 vm.runInContext(fs.readFileSync('frontend/relief-view.js','utf8'),camera);
 let pixels;
 fake.putImageData=img=>{pixels=img.data};
 camera.target={canvas:{width:200,height:100,getBoundingClientRect:()=>({width:200,height:100})},
  clearRect(){},drawImage(){}};
 function span(yaw,pitch){
  vm.runInContext('ReliefView.rotate('+yaw+','+pitch+',()=>{});ReliefView.render(target,{width:2,height:2},200,100,2,6)',camera);
  const columns=new Set();
  for(let i=3;i<pixels.length;i+=4)if(pixels[i])columns.add((i>>2)%200);
  return columns.size;
 }
 assert.equal(span(0,0),200);
 const tilted=span(Math.PI/4,0);
 assert(Math.abs(tilted-202/Math.sqrt(2))<2);
 assert.equal(span(0,Math.PI/4),tilted);
}
