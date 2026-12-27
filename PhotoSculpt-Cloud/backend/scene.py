"""Full-scene relief and optional signed, bounded colour engraving."""
import numpy as np
from scipy.ndimage import gaussian_filter as G,distance_transform_edt as edt

def ramp(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)

def texture(rgb):
    # Unitless engraving. Chromatic edges also respond at equal luminance.
    c=np.asarray(rgb,dtype='f')/255
    l=c@np.array([.213,.715,.072],dtype='f')
    s=max(.65,min(l.shape)/825)
    lum=G(l,2.2*s)-G(l,16*s)
    chroma=c-l[...,None]
    edge=np.linalg.norm(G(chroma,(2*s,2*s,0))-G(chroma,(10*s,10*s,0)),axis=-1)
    val=4.4*lum-2.8*edge
    return np.tanh(val)*(.45+.55*ramp(np.abs(val)/.32))

def join_neighbors(z, owner, radius):
    """Diffuse across actual contacts on the visible local surfaces only."""
    from scipy.ndimage import binary_dilation
    from scipy.sparse import csr_matrix
    if radius <= 0:
        return z
    seam=np.zeros_like(owner,bool)
    for ids,edges in ((owner,seam),(owner.T,seam.T)):
        pair=(ids[:,1:]!=ids[:,:-1]) & (ids[:,1:]!=0) & (ids[:,:-1]!=0)
        edges[:,1:] |= pair
        edges[:,:-1] |= pair
    if not seam.any():
        return z
    r=int(np.ceil(radius))
    active=seam if r==1 else binary_dilation(seam,iterations=r-1,mask=owner>0)
    # Index just the band. Fixed local heights outside it supply boundary
    # values; no edge in the graph connects to global or across a gap.
    y,x=np.nonzero(active)
    n=len(x)
    lookup=np.full(owner.shape,-1,dtype=np.int32)
    lookup[y,x]=np.arange(n,dtype=np.int32)
    steps=max(1,round(.4*radius**2))
    height=z[y,x].astype(np.float64)
    bias=np.zeros_like(height)
    neighbors=np.empty((n,4),dtype=np.int32)
    for k,(dy,dx) in enumerate(((0,-1),(0,1),(-1,0),(1,0))):
        j=np.clip(y+dy,0,z.shape[0]-1)
        i=np.clip(x+dx,0,z.shape[1]-1)
        other=lookup[j,i]
        fixed=(other<0)&(owner[j,i]!=0)
        bias[fixed]+=z[j[fixed],i[fixed]]
        outside=owner[j,i]==0
        other[outside]=np.flatnonzero(outside)
        neighbors[:,k]=other
    rows=np.repeat(np.arange(n,dtype=np.int32),4)
    cols=neighbors.ravel()
    valid=cols>=0
    graph=csr_matrix((np.full(valid.sum(),.2),(rows[valid],cols[valid])),shape=(n,n))
    bias*=.2
    for _ in range(steps):
        height=graph@height+.2*height+bias
    z[y,x]=height
    return z

def scene(layers,params,cache=None):
    bg=layers[0][1]
    lo,hi=np.percentile(bg,[1,99.9])
    a=np.clip((bg-lo)/max(hi-lo,1e-6),0,1)*220
    s=max(.65,min(a.shape)/825)
    f=G(a,3.8*s)
    full_scene = getattr(params,"pipeline",None)=="global" and not getattr(params,"foreground",False)
    gate=1.0 if full_scene else ramp((f-params.cut*220)/26)
    z=gate*(.15+.41*f/220+.043*np.tanh((f-G(f,14*s))/5))
    h,w=z.shape
    owner=np.zeros((h,w),np.uint8)
    for number,(((x,y,r,b),raw,m),p) in enumerate(zip(layers[1:],params.people),1):
        mode=getattr(params,'pipeline','blend')
        exact=mode in ('individual','exact')
        key=(id(m),exact,params.contrast)
        if cache is not None and key in cache:
            d,core,u=cache[key]
        else:
            d=edt(m)
            core=d>min(28*s,d.max()*.45)
            low,high=np.percentile(raw[core],[5,95])
    
            if high-low<1e-6:
                if not exact: continue
                high=low+1;raw=np.full_like(raw,low)
            if exact:
                # Extrapolate only from pixels inside the selected contour.
                raw=raw[tuple(edt(~m,return_distances=False,return_indices=True))]
            a=np.clip((raw-low)/(high-low),-1,2)*34
            f=a.copy()
            for radius in (12,9,6,4,3):
                f=np.clip(2*G(f,radius*s)-G(f,1.414*radius*s),a-1.1,a+1.1)
            fine=G(f,3.1*s)
            mid=G(f,11*s)
            med=mid-G(f,27*s)
            delta=.119*np.tanh((fine-mid-.08*med)/1.52)+.088*np.tanh(med/4.3)
            u=.19*fine/34+ramp((d-12*s)/(50*s))*delta*params.contrast
            if cache is not None:
                cache[key]=(d,core,u)
        ref=core
        if p.anchor:
            ax,ay,rad=p.anchor
            yy,xx=np.ogrid[y:b,x:r]
            ref=m & ((xx-ax*(w-1))**2+(yy-ay*(h-1))**2 <= (rad*min(w,h))**2)
            if ref.sum()<32:raise ValueError("Reference too small or outside the contour.")
        v=params.level+p.offset+(p.gain/.6)*(u-np.median(u[ref]))
        if exact:
            owner[y:b,x:r][m]=number
            z[y:b,x:r][m]=v[m]
            continue
        alpha=G(ramp(d/max(1,params.feather)),4*s) * ramp(d/12)
        view=z[y:b,x:r]
        view[:]=view*(1-alpha)+alpha*v
    z=np.clip(z,0,1).astype('f')
    if getattr(params,'pipeline','')=='individual':
        z=join_neighbors(z,owner,params.feather)
    return z,[]

def engrave(z,tex,amount,relief):
    strength=ramp(z/.21)
    return np.clip(z+strength*tex*(amount/relief),0,1).astype('f')

def illuminate(z,width,relief):
    h=z*relief
    dy,dx=[np.gradient(h,width/z.shape[1],axis=i) if n>1 else np.zeros_like(h) for i,n in enumerate(h.shape)]
    diffuse=np.maximum(0,(.69*dx+.52*dy+.50)/np.sqrt(1+dx*dx+dy*dy))
    cavity=np.clip((G(h,1.3*z.shape[1]/width)-h)*.55,0,.52)
    return np.rint((49+194*diffuse)*(1-cavity)).clip(0,255).astype('uint8')
