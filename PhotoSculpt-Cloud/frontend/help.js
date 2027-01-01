// Display-only help. Keep descriptions separate from control values and requests.
(()=>{
const tips={
 photoModel:"Trim the background and build behind the finished relief. Multi-photo landmarks guide the head and shoulder shapes.",
 inspectionLight:"Rotate the light without changing geometry. Compare left and right for recessed details. This is a shading check, not a slicer simulation.",
 solidHeads:"Build closed head and neck volumes with an undercut below each chin. Facial detail comes from the projected relief. Turn off to restore the previous sculpture.",
 contourFit:"Estimate neck direction from the silhouette below each chin, blend into the shoulders and soften the side seam. Active with face projection above zero.",
 shadowGuard:"Reduce photo contrast that looks like a directional shadow. Disable to compare. It can also mute real edges.",
 joinNearby:"Connect side-by-side people across small gaps below the chin. Off by default. The link adds material inside the frame.",
 definition:"Recover crease detail from the main photo and fit central landmarks more closely. Reduce if shadows become grooves. Requires face projection.",
 handStrength:"Round the connected colour patch at each tap. Missing fingers are not inferred.",
 undoHand:"Remove the last hand mark.",
 clearHands:"Remove all hand lifts.",
 anatomy:"Blend the original relief with a separate 3D depth fit for each marked face. Compare at 0% and 80% from the side. The estimate can exaggerate features.",
 rearScale:"Change estimated thickness behind the relief. The crop stays fixed.",
 figures:"Make a freestanding pair using two marked faces. The pose below the face is a sculpted approximation.",
 figurePose:"Standing pair adds legs and shoes. Waist up brings both faces closer at the same print height.",
 figureArm:"Choose which person reaches behind the other, as seen in the main photo.",
 figureHair:"Toggle a stylized hairstyle. It is not inferred from the photograph.",
 figureRatio:"Shorten or lengthen the right body while keeping the projected face size. Try 84% for a shorter figure.",
 bust:"Make a single freestanding group from the current relief. Use Individual contours for a manual cutout.",
 groupCut:"Depth cutoff for the connected foreground. Zero keeps the full frame. Background and distant hands may share similar depths.",
 bustHeight:"Overall height in millimetres including the base. Relief depth stays in millimetres.",
 resetBust:"Show the front of the group again.",
 saveBust:"Download the upright STL. Check overhangs in your slicer.",
 changes:"Compare the final relief with reference influence set to zero. Shown over the full original image, including cropped areas. Colors never enter your STL or PNG.",
 volume:"Raises the visible faces above the global depth. Zero restores Global. Try 0.84 for the previous strength or up to 2 for more projection.",
 influence:"Blends in depth corrections from aligned references. Zero keeps only primary landmark depth.",
 multiTab:"Mark noses and add photos for each person. Uses Small and an 18 mm starting relief.",
 singleTab:"Return to the standard editor and restore the previous print depth.",
 crop:"Trim the shaded relief without running depth estimation again. Drag edges or enter pixel margins.",
 resetCrop:"Restore the full relief and both exports. Your settings and contours stay in place.",
 applyCrop:"Keep the selected area in Depth, Shaded relief, PNG and STL. Print height follows the new aspect ratio.",
 cancelCrop:"Discard the current edits to the crop frame.",
 mode:"RGB photo estimates depth from a color image. PNG depth map uses a grayscale height map you already have and skips the AI model.",
 file:"Choose a JPG or PNG up to 24 MB and 25 megapixels. Loading another image clears the current contours.",
 network:"Small runs faster. Base may preserve more detail around eyes and hair. Try Base at 518 px for portraits. Base is licensed for noncommercial use.",
 resolution:"Sets the target short side for each model input. Start at 518 px. Higher values use more memory and time. The long side is capped at 2044 px. Print size stays the same.",
 pipeline:"Global estimates the whole scene once. Individual lets you align people at different distances. Classic gives you manual depth clipping and background control.",
 zoom:"Magnifies the editor so you can place points accurately. It does not change model resolution or print dimensions.",
 layers:"Select the person whose reference, offset and amplitude you want to edit. The latest outline owns overlapping areas.",
 rgb:"Optional color photo for engraving fine detail on an imported depth map. Match the map width and align the features. Skip this if the map already includes texture.",
 top:"Number of original pixels to skip from the top of the color photo. Leave at 0 when both images line up. Increase if the eyes in the photo sit below the eyes in the depth map.",
 amount:"Adds fine surface detail from color and brightness, up to this many millimeters in either direction. Try 0 for depth alone or 0.29 for hair. Reduce if teeth or glare stand out.",
 level:"Target height for the reference area of every person, as a fraction of the relief above the base. At 0.66 with 6 mm relief, the target is about 4 mm. Leave room for raised noses.",
 offset:"Move only this person forward (+) or back (−). At 6 mm relief, +0.05 raises the reference by 0.3 mm. Start at 0.",
 gain:"Controls how far features rise or sink around this person's reference height. Start at 0.6. Reduce if the nose sticks out too far. Increase if the face looks flat.",
 feather:()=>cfg.pipeline==='classic'?
  "Softens each outline toward the surface underneath. Set 0 for a hard edge. Large values can create a halo.":
  "Blends touching people on both sides of their shared edge. Use 0 for an exact cut, 8 to start, or 20 for a wider blend. Gaps and isolated outlines stay unchanged.",
 foreground:"Turn on to flatten distant parts of the scene. Leave off to retain the full background. You can compare both without running the model again.",
 cut:"Raise this threshold to flatten more distant areas. Start at 0.22. Lower it if shoulders disappear. This uses distance and cannot identify people.",
 contrast:"Strengthens medium and fine depth features inside outlines. Start at 0.78. Increase slightly for soft faces or reduce if wrinkles and shadows look exaggerated.",
 keep:"Keep the scene outside your contours. Turn off to leave a flat base around the people. The plate stays rectangular.",
 background:"Sets how high the background can rise relative to the relief. At 0.15 and 6 mm relief it reaches about 0.9 mm before texture. Requires Keep background.",
 low:"Clips the lowest depth values before rescaling. At 2, the lowest 2% of values in each region share a floor. Raise to suppress deep spikes. Too high flattens distant detail.",
 high:"Clips the highest depth values before rescaling. At 98, the top 2% share a ceiling. Lower to tame tall spikes. Too low flattens noses and other raised details.",
 bands:"Mixes filtered depth detail into each selection. Start at 0 and increase gradually for smooth or stepped maps. It treats the whole selection together.",
 detail:"Sharpens small changes in depth. Start at 0 and increase slowly. Reduce if you see noise or stair steps.",
 width:"Final plate width in millimeters. The original photo proportions determine height. Enter 100 for a 10 cm print.",
 base:"Thickness of the solid backing in millimeters. A 2 mm base plus 6 mm relief gives up to 8 mm total thickness.",
 relief:"Maximum height above the backing in millimeters. Start at 6. More height creates stronger shadows and steeper slopes. Actual peaks can be lower.",
 pitch:"Distance between mesh samples in millimeters. Smaller values make larger STL files. Try 0.20 for a 100 mm plate. This is separate from slicer layer height. Very large grids are capped.",
 draw:"Trace one whole person, including shoulders. Click twice on the same outline or photo edge to follow it. Hold Option or Alt to place a free point.",
 undo:"Undo a single click, including any points added by snapping. You can also use Command+Z, Ctrl+Z or Backspace.",
 flip:"Follow the opposite path between the last two snapped points.",
 flipClose:"Use the other path between the last point and the start of your outline.",
 close:"Finish the outline after at least three clicks. The pink line shows shared edges.",
 cancel:"Discard this unfinished drawing. Previously closed outlines stay intact.",
 anchor:"Drag a circle over a representative part of the face to set the reference height. Avoid glasses and glare. Click once to clear it.",
 remove:"Delete the selected closed outline and its settings. This cannot be undone.",
 source:"Return to the source image to draw or adjust references.",
 result:"Inspect the height map. Light areas protrude and dark areas recede.",
 lit:"Drag the shaded relief to inspect its surface and base in 3D. Rotation changes only the preview.",
 resetView:"Restore the original front lighting, viewing angle and Fit zoom. Keep the crop and print settings.",
 run:"Compute the depth maps. Recalculate after changing the model, resolution, mode or outlines. Sliders reuse the existing maps.",
 png:"Download the current height map as a 16-bit grayscale PNG. Base thickness is excluded.",
 stl:"Download a closed rectangular solid. Import it in millimeters and check its size in the slicer."
};
const pop=document.createElement('div');
pop.className='tipBox';pop.hidden=true;pop.setAttribute('role','tooltip');
document.body.append(pop);
let active=null, pinned=false;
function hide(){
 if(active)active.setAttribute('aria-expanded','false');
 active=null;pinned=false;pop.hidden=true;
}
function show(target,key,sticky=false){
 if(pinned&&!sticky)return;
 hide();active=target;pinned=sticky;
 const rect=target.getBoundingClientRect();
 pop.textContent=typeof tips[key]==='function'?tips[key]():tips[key];
 pop.hidden=false;
 target.setAttribute('aria-expanded','true');
 const x=Math.max(8,Math.min(innerWidth-pop.offsetWidth-8,rect.left+rect.width/2-pop.offsetWidth/2));
 const above=rect.top-pop.offsetHeight-9;
 pop.style.left=x+'px';
 pop.style.top=Math.max(5,above>=6?above:Math.min(rect.bottom+8,innerHeight-pop.offsetHeight-6))+'px';
}
function bind(el){
 if(el.dataset.helpReady)return;
 const key=el.dataset.setting||el.id;
 if(!tips[key])return;
 el.dataset.helpReady='yes';
 const parent=el.closest('label');
 const host=parent||el;
 const text=typeof tips[key]==='function'?tips[key]():tips[key];
 el.setAttribute('aria-description',text);
 const hover=(node)=>{
  node.addEventListener('pointerenter',e=>{if(e.pointerType==='mouse')show(node,key)});
  node.addEventListener('pointerleave',()=>{if(!pinned&&active===node)hide()});
  node.addEventListener('focus',()=>show(node,key));
  node.addEventListener('blur',()=>{if(active===node)hide()});
 };
 hover(host);
 if(el.tagName==='BUTTON'||key==='file')return;
 const btn=document.createElement('button');
 btn.className='helpDot';btn.type='button';btn.textContent='?';
 const name=parent?.firstChild?.textContent.trim()||el.getAttribute('aria-label')||key;
 btn.setAttribute('aria-label','Help for '+name);
 btn.setAttribute('aria-expanded','false');
 btn.setAttribute('aria-description',text);
 const wrapper=document.createElement('div');
 wrapper.className='withHelp';
 host.before(wrapper);wrapper.append(host,btn);
 hover(btn);
 btn.onclick=()=>{if(active===btn&&pinned)hide();else show(btn,key,true)};
}
function scan(root){root.querySelectorAll('input,select,button[id]').forEach(bind)}
scan(document);
new MutationObserver(()=>{if(active&&!active.isConnected)hide();scan($('local'))})
 .observe($('local'),{childList:true});
document.addEventListener('pointerdown',e=>{if(e.target!==active)hide()},true);
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&active){hide();e.stopPropagation();e.preventDefault()}},true);
document.addEventListener('input',hide,true);
window.addEventListener('scroll',hide,true);
window.addEventListener('resize',hide);
})();
