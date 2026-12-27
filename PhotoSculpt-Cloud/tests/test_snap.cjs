// Exercise the canvas event handlers with a minimal DOM in Node.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const item=()=>({parentElement:{clientWidth:1000},style:{},append(){},replaceChildren(){},getBoundingClientRect:()=>({width:1000,height:800,left:0,top:0}),getContext:()=>new Proxy({},{get:()=>()=>{}})});
const elements=Object.fromEntries([...fs.readFileSync('frontend/index.html','utf8').matchAll(/id="(.*?)"/g)].map(m=>[m[1],item()]));
elements.pipeline.value='global';
let handler;const sandbox=vm.createContext({key:e=>handler(e),window:{addEventListener(t,fn){if(t==="keydown")handler=fn}},innerHeight:900,document:{getElementById:id=>elements[id],createElement:item},Option:function(){},console,assert,clearTimeout,setTimeout});
for(const f of ['snap','app'])vm.runInContext(fs.readFileSync('frontend/'+f+'.js','utf8'),sandbox);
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
