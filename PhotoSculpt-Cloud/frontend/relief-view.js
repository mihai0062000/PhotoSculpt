// Orthographic mesh preview. A software depth buffer also works without WebGL.
// World coordinates are millimetres. +Y points up and +Z faces the viewer.
const ReliefView=(()=>{
 const surface=document.createElement('canvas'),g=surface.getContext('2d');
 let yaw=0,pitch=0,drag=null,frame=0,source=null,meshes=[],pixels,depth;
 function reset(){
  cancelAnimationFrame(frame);
  frame=0;drag=null;yaw=pitch=0;source=null;meshes=[];
 }
 function build(image,width,height,base,relief,limit){
  const k=Math.min(1,limit/Math.max(image.width,image.height));
  const nx=Math.max(2,Math.round(image.width*k)),ny=Math.max(2,Math.round(image.height*k));
  const sample=document.createElement('canvas');
  sample.width=nx;sample.height=ny;
  const ctx=sample.getContext('2d');
  ctx.imageSmoothingQuality='high';
  ctx.drawImage(image,0,0,nx,ny);
  const data=ctx.getImageData(0,0,nx,ny).data;
  const count=nx*ny,dx=width/(nx-1),dy=height/(ny-1);
  // XYZ plus unit normal. Duplicate the rim so the vertical walls shade separately.
  const points=new Float32Array(6*(count+4*(nx+ny)+4));
  const faces=new Uint32Array(6*((nx-1)*(ny-1)+2*(nx+ny-2)+1));
  let n=0,f=0;
  function vertex(x,y,z,a,b,c){
   const m=1/Math.sqrt(a*a+b*b+c*c);
   points[n++]=x;points[n++]=y;points[n++]=z;
   points[n++]=a*m;points[n++]=b*m;points[n++]=c*m;
  }
  function quad(a,b,c,d){
   faces[f++]=a;faces[f++]=b;faces[f++]=c;
   faces[f++]=c;faces[f++]=b;faces[f++]=d;
  }
  const scale=relief/255;
  for(let y=0;y<ny;y++)for(let x=0;x<nx;x++){
   const i=y*nx+x,j=i*4;
   const l=x?4:0,r=x<nx-1?4:0,t=y?4*nx:0,b=y<ny-1?4*nx:0;
   const sx=(data[j-l]-data[j+r])*scale/(dx*(l&&r?2:1));
   const sy=(data[j+b]-data[j-t])*scale/(dy*(t&&b?2:1));
   const z=base+data[j]*scale;
   vertex(x*dx-width/2,height/2-y*dy,z,sx,sy,1);
   if(x&&y)quad(i-nx-1,i-nx,i-1,i);
  }
  function wall(first,stride,len,a,b){
   for(let i=0;i<len;i++){
    const j=6*(first+stride*i),v=n/6;
    vertex(points[j],points[j+1],points[j+2],a,b,0);
    vertex(points[j],points[j+1],0,a,b,0);
    if(i)quad(v-2,v-1,v,v+1);
   }
  }
  wall(0,1,nx,0,1);wall(count-nx,1,nx,0,-1);
  wall(0,nx,ny,-1,0);wall(nx-1,nx,ny,1,0);
  const v=n/6;
  for(const y of [-height/2,height/2])for(const x of [-width/2,width/2])vertex(x,y,0,0,0,-1);
  quad(v,v+1,v+2,v+3);
  return {points,faces,projected:new Float32Array(4*n/6)};
 }
 // Use pixel centres and barycentric interpolation for visibility and light.
 function triangle(p,a,b,c,w,h){
  const x=p[a],y=p[a+1],ux=p[b]-x,uy=p[b+1]-y,vx=p[c]-x,vy=p[c+1]-y;
  const area=ux*vy-uy*vx;
  if(Math.abs(area)<1e-7)return;
  const x0=Math.max(0,Math.ceil(Math.min(x,p[b],p[c])-.5));
  const x1=Math.min(w-1,Math.floor(Math.max(x,p[b],p[c])-.5));
  const y0=Math.max(0,Math.ceil(Math.min(y,p[b+1],p[c+1])-.5));
  const y1=Math.min(h-1,Math.floor(Math.max(y,p[b+1],p[c+1])-.5));
  const du=vy/area,dv=-uy/area,z=p[a+2],light=p[a+3];
  for(let row=y0;row<=y1;row++){
   let u=((x0+.5-x)*vy-(row+.5-y)*vx)/area;
   let v=((row+.5-y)*ux-(x0+.5-x)*uy)/area;
   for(let col=x0;col<=x1;col++,u+=du,v+=dv){
    if(u<-.00001||v<-.00001||u+v>1.00001)continue;
    const i=row*w+col,d=z+u*(p[b+2]-z)+v*(p[c+2]-z);
    if(d<=depth[i])continue;
    depth[i]=d;
    const value=light+u*(p[b+3]-light)+v*(p[c+3]-light);
    const j=i*4;
    pixels.data[j]=pixels.data[j+1]=pixels.data[j+2]=value;pixels.data[j+3]=255;
   }
  }
 }
 function render(ctx,image,width,height,base,relief,light='studio'){
  const canvas=ctx.canvas;
  const size=canvas.getBoundingClientRect();
  if(!size.width||!size.height)return;
  const level=drag?0:1;
  const scale=Math.min(window.devicePixelRatio||1,(drag?640:1350)/Math.max(size.width,size.height));
  const w=Math.max(1,Math.round(size.width*scale)),h=Math.max(1,Math.round(size.height*scale));
  if(!pixels||surface.width!==w||surface.height!==h){
   surface.width=w;surface.height=h;pixels=g.createImageData(w,h);depth=new Float32Array(w*h);
  }
  pixels.data.fill(0);depth.fill(-Infinity);
  if(source!==image){source=image;meshes=[]}
  const {points,faces,projected:p}=image.points?image:(meshes[level]??=build(image,width,height,base,relief,drag?180:640));
  const a=Math.cos(yaw),b=Math.sin(yaw),c=Math.cos(pitch),d=Math.sin(pitch);
  // Keep the front view's physical scale. Raster bounds clip rotated corners.
  // Separate buffer ratios cancel pixel rounding when the canvas is drawn back.
  const scaleX=w/width,scaleY=h/height,centerZ=(base+relief)/2;
  for(let i=0,j=0;i<points.length;i+=6,j+=4){
   const x=points[i],y=points[i+1],z=points[i+2]-centerZ;
   const rz=a*z-b*x;
   p[j]=w/2+scaleX*(a*x+b*z);
   p[j+1]=h/2-scaleY*(c*y-d*rz);
   p[j+2]=d*y+c*rz;
   const nx=points[i+3],ny=points[i+4],nz=points[i+5];
   const q=a*nz-b*nx;
   // Soft studio fill keeps the surface readable when tilted away from the key.
   const ax=a*nx+b*nz,ay=c*ny-d*q,az=d*ny+c*q;
   // Inspection lights operate in camera space with no baked object-space light.
   if(light!=='studio'){
    const side=light==='left'?-1:light==='right'?1:0;
    const diffuse=side?side*.78*ax+.16*ay+.604*az:az;
    p[j+3]=49+179*Math.max(0,diffuse)+22*Math.max(0,az);
    continue;
   }
   const key=-.69*ax+.52*ay+.50*az;
   const fill=.45*ax-.26*ay+.78*az;
   const detail=-.69*nx+.52*ny+.50*nz;
   p[j+3]=36+95*Math.max(0,key)+60*Math.max(0,fill)+87*Math.max(0,detail);
  }
  for(let i=0;i<faces.length;i+=3)triangle(p,4*faces[i],4*faces[i+1],4*faces[i+2],w,h);
  g.putImageData(pixels,0,0);
  ctx.clearRect(0,0,canvas.width,canvas.height);
  ctx.drawImage(surface,0,0,canvas.width,canvas.height);
 }
 function rotate(dx,dy,paint){
  yaw=(yaw+dx)%(2*Math.PI);
  pitch=(pitch+dy)%(2*Math.PI);
  if(!frame)frame=requestAnimationFrame(()=>{frame=0;paint()});
 }
 function start(e){
  if(drag)return;
  drag={id:e.pointerId,x:e.clientX,y:e.clientY};
  e.currentTarget.setPointerCapture(e.pointerId);
 }
 function move(e,paint){
  if(!drag||drag.id!==e.pointerId)return;
  const rect=e.currentTarget.getBoundingClientRect();
  const speed=Math.PI/Math.max(180,Math.min(rect.width,rect.height));
  rotate((e.clientX-drag.x)*speed,(e.clientY-drag.y)*speed,paint);
  drag.x=e.clientX;drag.y=e.clientY;
 }
 function end(e,paint){
  if(!drag||drag.id!==e.pointerId)return;
  if(e.type==='pointerup')move(e,paint);
  drag=null;paint();
 }
 // Convert upright STL axes to viewer coordinates and average vertex normals.
 function portrait(data,height){
  function decode(str,Type){
   return new Type(Uint8Array.from(atob(str),ch=>ch.charCodeAt(0)).buffer);
  }
  const v=decode(data.vertices,Float32Array),faces=decode(data.triangles,Uint32Array);
  const points=new Float32Array(v.length*2);
  for(let i=0;i<v.length;i+=3){
   points[i*2]=v[i];points[i*2+1]=v[i+2]-height/2;points[i*2+2]=-v[i+1];
  }
  for(let i=0;i<faces.length;i+=3){
   const a=6*faces[i],b=6*faces[i+1],c=6*faces[i+2];
   const x=points[b]-points[a],y=points[b+1]-points[a+1],z=points[b+2]-points[a+2];
   const u=points[c]-points[a],w=points[c+1]-points[a+1],t=points[c+2]-points[a+2];
   for(const j of [a,b,c]){
    points[j+3]+=y*t-z*w;points[j+4]+=z*u-x*t;points[j+5]+=x*w-y*u;
   }
  }
  for(let j=3;j<points.length;j+=6){
   const n=Math.hypot(points[j],points[j+1],points[j+2])||1;
   points[j]/=n;points[j+1]/=n;points[j+2]/=n;
  }
  return {points,faces,projected:new Float32Array(4*v.length/3)};
 }
 return {portrait,start,move,end,rotate,render,reset,active:()=>!!(yaw||pitch)};
})();
