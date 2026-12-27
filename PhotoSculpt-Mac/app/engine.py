"""Numerical height pipeline. All arrays are row-major (y,x)."""
import numpy as np
from scipy.ndimage import gaussian_filter, distance_transform_edt
from PIL import Image, ImageDraw

def crop(rgb, poly):
    w,h=rgb.size
    if not poly:
        return (0,0,w,h), np.ones((h,w),bool)
    pts=[(min(w-1,round(x*(w-1))),min(h-1,round(y*(h-1)))) for x,y in poly]
    xx,yy=zip(*pts)
    p=max(4,round(.12*max(max(xx)-min(xx),max(yy)-min(yy))))
    a,b,c,d=max(0,min(xx)-p),max(0,min(yy)-p),min(w,max(xx)+1+p),min(h,max(yy)+1+p)
    mask=Image.new("L",(c-a,d-b))
    ImageDraw.Draw(mask).polygon([(x-a,y-b) for x,y in pts],fill=255)
    m=np.asarray(mask)>0
    if m.sum()<64: raise ValueError("Contour too small.")
    return (a,b,c,d),m

def infer_snip(im,mask,mode,resolution=518,name="small"):
    if mode=='map':
        arr=np.asarray(im)
        if arr.ndim==3: raise ValueError('Use a grayscale PNG for the depth map.')
        return arr.astype('f')
    a=np.asarray(im.convert('RGB'),dtype='f')
    if not mask.all():
        neutral=np.median(a[mask],axis=0)
        alpha=np.clip(distance_transform_edt(~mask)/max(4,.05*min(mask.shape)),0,1)[...,None]
        a=a*(1-alpha)+neutral*alpha
    from model import predict
    return predict(Image.fromarray(a.astype('uint8')),resolution,name)

def normalize(raw,mask,ref,clip_min,clip_max):
    s=raw[mask]
    lo,hi=np.percentile(s,[clip_min,clip_max])
    if not np.isfinite(raw).all(): raise ValueError('Invalid depth values.')
    if hi-lo<1e-6: return np.full_like(raw,.5),True
    return np.clip((raw-lo)/(hi-lo),0,1),False

def compose(layers,params):
    bg=layers[0][1]
    h,w=bg.shape
    visible=np.ones((h,w),bool)
    for (x,y,r,b),_,m in layers[1:]:visible[y:b,x:r]&=~m
    z=np.zeros((h,w),dtype='f')
    warnings=[]
    if params.keep and visible.any():
        bn,flat=normalize(bg,visible,None,params.low,params.high)
        z=bn*params.background
        if not visible.all():
            # Extend visible background underneath soft edges, never reuse the global face.
            ix=distance_transform_edt(~visible,return_distances=False,return_indices=True)
            z=z[tuple(ix)]
    for i,((x,y,r,b),raw,m) in enumerate(layers[1:]):
        p=params.people[i]
        ref=None
        if p.anchor:
            ax,ay,rad=p.anchor
            yy,xx=np.ogrid[y:b,x:r]
            ref=m & ((xx-ax*(w-1))**2+(yy-ay*(h-1))**2 <= (rad*min(w,h))**2)
            if ref.sum()<32: raise ValueError(f'Reference {i+1} is too small or outside the contour.')
        u,flat=normalize(raw,m,ref,params.low,params.high)
        if flat:warnings.append(f'Contour {i+1} has too little depth variation.')
        t=ref if ref is not None else m
        if getattr(params,'bands',0):
            # Estimate detail only inside the silhouette. Filter quantization before boosting.
            scale=max(0.35,min(m.shape)/500)
            dist=distance_transform_edt(m)
            core=dist>28*scale
            if core.sum()>64:
                depth=raw
                if raw.max()<=255 and np.all(raw==np.rint(raw)):
                    # Smooth plateaus within a small bound around each input sample.
                    for radius in (9,8,7,6,5,4,3,2):
                        depth=np.clip(gaussian_filter(depth,radius*scale),raw-.63,raw+.63)
                limits=np.percentile(raw[m],[params.low,params.high])
                depth=np.clip(depth,*limits).astype("f")
                lo,hi=np.percentile(raw[core],[5,95])
                span=max(float(hi-lo),1e-6)
                f=np.clip((depth-lo)/span,-.5,1.5)
                def blur(s):
                    weight=gaussian_filter(m.astype('f'),s*scale)
                    return gaussian_filter(f*m,s*scale)/np.maximum(weight,1e-6)
                fine,mid,broad=blur(4.3),blur(14),blur(32)
                fade=np.clip((dist-8*scale)/(44*scale),0,1).astype('f')
                residual=1.85*(fine-mid)+.88*(mid-broad)
                target=.46*fine+fade*.22*np.tanh(residual/.22)
                mix=min(1.,params.bands)
                u=(1-mix)*u+mix*target+max(0.,params.bands-1)*(target-.46*fine)
        if params.detail:
            sigma=max(1.,.017*min(m.shape))
            smooth=gaussian_filter(u*m,sigma)/np.maximum(gaussian_filter(m.astype('f'),sigma),1e-6)
            u=u+params.detail*(u-smooth)
        local=params.level+p.offset+p.gain*(u-np.median(u[t]))
        sat=np.mean((local[m]<0)|(local[m]>1))
        if sat>.01:warnings.append(f'Contour {i+1} has {sat:.1%} of points outside the relief range.')
        a=m.astype('f')
        if params.feather>0:
            a=np.minimum(distance_transform_edt(m)/params.feather,1.).astype('f')
            a=a*a*(3-2*a)
        view=z[y:b,x:r]
        view[:]=view*(1-a)+np.clip(local,0,1)*a
    return z,warnings
