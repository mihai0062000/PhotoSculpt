"""One freestanding photo sculpture. Front samples come from the finished relief."""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi


def join_nearby(labels, marks, start_row):
    """Connect only marked components along a narrow horizontal torso gap."""
    h,w=labels.shape
    groups=sorted(set(labels[int(y),int(x)] for x,y in marks))
    if 0 in groups:
        raise ValueError("A marked face is outside the foreground. Lower the cutoff.")
    if len(groups)<2:
        return labels
    result=labels.copy()
    # Restrict links to a continuous strip below the marked heads.
    band=max(4,round(.055*min(w,h)))
    limit=.08*w
    while len(groups)>1:
        best=None
        for a in groups:
            left=result==a
            ends=w-np.argmax(left[:,::-1],axis=1)
            for b in groups:
                if a==b: continue
                right=result==b
                starts=np.argmax(right,axis=1)
                gap=starts-ends
                valid=left.any(1)&right.any(1)&(gap>0)&(gap<=limit)&(np.arange(h)>=start_row)
                if h<band: continue
                sums=np.convolve(np.where(valid,gap,np.inf),np.ones(band),'valid')
                k=int(sums.argmin())
                if np.isfinite(sums[k]) and (best is None or sums[k]<best[0]):
                    best=sums[k],k,a,b,starts,ends
        if best is None:
            raise ValueError("No short connection below the faces. Try a lower cutoff.")
        _,k,a,b,starts,ends=best
        for y in range(k,k+band):
            result[y,ends[y]:starts[y]]=a
        result[result==b]=a
        groups.remove(b)
    return result


def silhouette(raw, threshold, outlines, marks, join_below=None):
    if outlines is None:
        low, high = np.percentile(raw,[1,99.9])
        if high-low < 1e-7:
            raise ValueError("No depth separation. Try Individual outlines.")
        mask = np.ones_like(raw,bool) if threshold==0 else raw >= low + threshold*(high-low)
    else:
        mask = outlines
    # Keep one physically connected group. Never silently discard a marked face.
    radius = max(1, round(min(mask.shape)*.005))
    smooth = ndi.gaussian_filter(mask.astype('f'),radius*.93)>.5
    smooth = ndi.binary_closing(np.pad(smooth,radius,mode='edge'),iterations=radius)[radius:-radius,radius:-radius]
    labels,n = ndi.label(smooth)
    if not n:
        raise ValueError("No foreground. Lower the cutoff or adjust your crop.")
    if join_below is not None and marks:
        labels=join_nearby(labels,marks,join_below)
        group=labels[int(marks[0][1]),int(marks[0][0])]
        n=len(np.unique(labels[labels>0]))
    else:
        group = np.bincount(labels.ravel())[1:].argmax()+1
    for x,y in marks:
        if not (0<=x<raw.shape[1] and 0<=y<raw.shape[0] and labels[int(y),int(x)]==group):
            raise ValueError("A marked face is outside the group. Lower the cutoff or reset crop.")
    mask = labels==group
    if mask.sum()<64:
        raise ValueError("Group too small. Lower the cutoff.")
    return mask,n>1


def shell(cells, front, rear, step, height):
    """Quads indexed by occupied pixels, paired sheets with a rounded rim."""
    h,w=cells.shape
    grid=np.arange((h+1)*(w+1),dtype=np.int32).reshape(h+1,w+1)
    # Clockwise in image space is reversed on the upright front (-Y).
    a=grid[:-1,:-1][cells]
    b,c,d=a+1,a+w+2,a+w+1
    top=np.vstack([np.column_stack((a,d,c)),np.column_stack((a,c,b))])
    pad=np.pad(cells,1)
    edges=[]
    for start,end,adj in [(b,a,pad[:-2,1:-1]),(c,b,pad[1:-1,2:]),
                          (d,c,pad[2:,1:-1]),(a,d,pad[1:-1,:-2])]:
        exposed=~adj[cells]
        edges.append(np.column_stack((start[exposed],end[exposed])))
    i,j=np.vstack(edges).T
    if len(np.unique(i))!=len(i):
        raise ValueError("Pinched outline. Adjust the cutoff slightly.")
    used=np.zeros(grid.size,bool)
    used[top]=True
    lookup=np.cumsum(used,dtype=np.int32)-1
    count=int(used.sum())
    top,i,j=lookup[top],lookup[i],lookup[j]
    faces=np.vstack((top,top[:,::-1]+count,np.column_stack((j,i,i+count)),
                     np.column_stack((j,i+count,j+count))))
    z,x=np.divmod(np.flatnonzero(used),w+1)
    coords=np.column_stack(((x-w/2)*step,(h-z)*step))
    # Relax the outline along the rim and propagate its displacement inward.
    # Check every projected triangle before accepting a step.
    prev=np.empty(count,np.int32)
    prev[j]=i
    movable=z[i]<h-max(2,round(h*.055))
    rim=i[movable]
    others=j[movable]
    lookup[~used]=-1
    grid=lookup.reshape(h+1,w+1)
    adjacent=np.pad(grid,1,constant_values=-1)
    edges=np.stack([adjacent[z+1+dz,x+1+dx] for dz,dx in ((1,0),(-1,0),(0,1),(0,-1))])
    inside=(edges.min(axis=0)>=0)
    inside[i]=False
    band=ndi.binary_dilation(~cells,iterations=7,border_value=1)
    inner=np.flatnonzero(inside & np.pad(band,((0,1),(0,1)))[z,x])
    old=coords.copy()
    for _ in range(14):
        coords[rim]=.5*coords[rim]+.25*(coords[prev[rim]]+coords[others])
        coords[inner]=coords[edges[:,inner]].mean(axis=0)
    def inverted():
        u,v,t=coords[top].transpose(1,0,2)
        return (v[:,0]-u[:,0])*(t[:,1]-u[:,1])-(v[:,1]-u[:,1])*(t[:,0]-u[:,0])<step**2*.08
    for _ in range(8):
        bad=inverted()
        if not bad.any():
            break
        ids=top[bad].ravel()
        coords[ids]=(coords[ids]+old[ids])*.5
    else:
        coords=old
    coords[:,1]*=height/coords[:,1].max()
    def sheet(field):
        depth=ndi.map_coordinates(field,[z-.5,x-.5],order=1,mode='nearest')
        for _ in range(14):
            depth[rim]=.5*depth[rim]+.25*(depth[prev[rim]]+depth[others])
        return np.column_stack((coords[:,0],depth,coords[:,1]))
    first,last=sheet(front),sheet(rear)
    # Narrow the side strip and round its transition to both sheets. The
    # interior stays fixed, and the same positive weights preserve thickness.
    midpoint=(first[rim,1]+last[rim,1])/2
    first[rim,1],last[rim,1]=midpoint-.83,midpoint+.83
    band=ndi.binary_dilation(~cells,iterations=5,border_value=1)
    zone=np.flatnonzero(inside & np.pad(band,((0,1),(0,1)))[z,x] & (z<h-round(h*.06)))
    for layer in (first,last):
        for _ in range(10):
            layer[zone,1]=layer[edges[:,zone],1].mean(axis=0)
    vertices=np.vstack((first,last))
    vertices[:,1]-=.5*(vertices[:,1].min()+vertices[:,1].max())
    return vertices.astype('<f4'),faces.astype('<i4')


def build(relief, raw, height, amplitude, cutoff, preview, outlines=None, marks=()):
    mask,discarded=silhouette(raw,cutoff,outlines,marks)
    ys,xs=ndi.find_objects(mask.astype('uint8'))[0]
    mask=mask[ys,xs]
    field=relief[ys,xs]
    h,w=mask.shape
    if min(h,w)<8 or w/h>3:
        raise ValueError("Crop closer to the group before creating the statuette.")
    factor=min((380 if preview else 600)/max(w,h),1)
    size=tuple(max(8,round(k*factor)) for k in (w,h))
    # Extend foreground depth outside the cut before antialiasing.
    field=field[tuple(ndi.distance_transform_edt(~mask,return_distances=False,return_indices=True))]
    field=np.asarray(Image.fromarray(field.astype('f')).resize(size,Image.Resampling.BILINEAR))
    mask=np.asarray(Image.fromarray(mask.astype('uint8')*255).resize(size,Image.Resampling.BILINEAR))>=128
    # Remove diagonal-only contacts and sub-pixel holes at the sampled scale.
    mask=ndi.binary_closing(np.pad(mask,1,mode='edge'),structure=np.ones((3,3)))[1:-1,1:-1]
    a,b,c,d=mask[:-1,:-1],mask[:-1,1:],mask[1:,:-1],mask[1:,1:]
    pinch=(a==d)&(b==c)&(a!=b)
    a[pinch]=b[pinch]=c[pinch]=d[pinch]=True
    if ndi.label(mask)[1]!=1:
        raise ValueError("Disconnected silhouette. Lower cutoff or use overlapping outlines.")
    h,w=mask.shape
    pedestal=max(3,round(.055*h))
    step=height/(h+pedestal)
    # Distance to side and upper boundaries gives rounded shoulders and head backs.
    # Extend through the base so the torso flows into the foot.
    reach=max(4,min(h,w)*.175)
    ext=int(np.ceil(reach))+1
    padded=np.pad(mask,((0,ext),(0,0)),mode="edge")
    distance=ndi.distance_transform_edt(np.pad(padded,1))[1:h+1,1:-1]
    # Two radii keep the visible hair and the rounded back independent.
    near=np.clip((distance-.7)/(.41*reach),0,1)
    roll=np.sqrt(near*(2-near))
    far=np.clip((distance-.7)/reach,0,1)
    bulge=np.sqrt(far*(2-far))
    # Taper into a narrow seam at the silhouette, excluding facial interiors.
    joint=-.04*amplitude
    front=joint*(1-roll)-amplitude*field*roll
    rear=joint*(1-bulge)+height*.28*bulge
    def blend(a,weight,sigma):
        smooth=ndi.gaussian_filter(a,sigma)
        return a*(1-weight)+smooth*weight
    front=blend(front,(1-near)**2,max(.85,reach*.055))
    rear=blend(rear,np.ones_like(rear),max(1,reach*.15))
    rear=np.maximum(rear,front+1.6)
    # Span the full silhouette with a flat, integral foot.
    front=np.pad(front,((0,pedestal),(0,0)),mode='edge')
    rear=np.pad(rear,((0,pedestal),(0,0)),mode='edge')
    mask=np.pad(mask,((0,pedestal),(0,0)),constant_values=True)
    foot=np.linspace(0,1,pedestal)
    bevel=1-.09*np.clip(1-4*foot,0,1)
    front[h:]=min(-height*.10,float(front[:h].min())-step)*bevel[:,None]
    rear[h:]=height*.285*bevel[:,None]
    vertices,faces=shell(mask,front,rear,step,height)
    return vertices,faces,discarded
