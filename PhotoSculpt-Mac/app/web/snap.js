const Snap=(()=>{
 function nearest(poly,p,w,h,vertex=3){
  let best=null;
  poly.forEach(([x,y],i)=>{
   const [u,v]=poly[(i+1)%poly.length],dx=(u-x)*w,dy=(v-y)*h;
   const t=Math.max(0,Math.min(1,((p[0]-x)*w*dx+(p[1]-y)*h*dy)/(dx*dx+dy*dy||1)));
   const q=[x+t*(u-x),y+t*(v-y)];
   let pt=q,pos=i+t;
   if(t*Math.hypot(dx,dy)<=vertex+1e-8){pt=poly[i];pos=i}
   else if((1-t)*Math.hypot(dx,dy)<=vertex+1e-8){pos=(i+1)%poly.length;pt=poly[pos]}
   const distance=Math.hypot((pt[0]-p[0])*w,(pt[1]-p[1])*h);
   if(!best||distance<best.distance)best={pt,pos,distance};
  });
  return best
 }
 function split(poly,a,b,w,h){
  const nodes=poly.map((pt,pos)=>({pt,pos}));
  for(const item of [a,b])if(!Number.isInteger(item.pos))nodes.push(item);
  const parent=nodes.sort((u,v)=>u.pos-v.pos).map(n=>n.pt);
  const start=parent.indexOf(a.pt),end=parent.indexOf(b.pt);
  function arc(step){
   const path=[parent[start]];let length=0;
   for(let i=start;i!==end;){
    const j=(i+step+parent.length)%parent.length;
    length+=Math.hypot((parent[i][0]-parent[j][0])*w,(parent[i][1]-parent[j][1])*h);
    path.push(parent[j]);i=j;
   }
   return {path,length}
  }
  return {parent,arcs:[arc(1),arc(-1)].sort((u,v)=>u.length-v.length).map(x=>x.path)}
 }
 function simple(poly){
  const side=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]);
  const n=poly.length;
  let area=0;
  for(let i=0;i<n;i++){
   const a=poly[i],b=poly[(i+1)%n];area+=side([0,0],a,b);
   for(let j=i+2;j<n;j++){
    if(i===0&&j===n-1)continue;
    const c=poly[j],d=poly[(j+1)%n];
    if([0,1].some(k=>Math.max(a[k],b[k])<Math.min(c[k],d[k])||Math.min(a[k],b[k])>Math.max(c[k],d[k])))continue;
    if(side(a,b,c)*side(a,b,d)<=0&&side(c,d,a)*side(c,d,b)<=0)return false
   }
  }
  return Math.abs(area)>1e-10
 }
 return {nearest,split,simple}
})();
