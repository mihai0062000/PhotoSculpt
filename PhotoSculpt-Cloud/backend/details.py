"""Bounded local geometry from the main photo, without generating hidden features."""
import numpy as np
from scipy import ndimage as ndi


def local_detail(rgb, size):
    # Decompose log intensity so that a broad cast shadow is not a dent.
    lum = np.log(24 + rgb @ np.array([.213,.715,.072],dtype='f'))
    blur = lambda s: ndi.gaussian_filter(lum,max(.65,s*size))
    fine, middle, broad = blur(.005),blur(.016),blur(.044)
    contrast = np.clip((ndi.gaussian_filter(abs(fine-middle),max(.8,.013*size))-.012)/.065,0,1)
    return (.23*np.tanh((fine-middle)*3.6) + .32*np.tanh((middle-broad)*3))*(.2+.8*contrast)


def hand_volume(rgb, marks, size, scale):
    """Grow a small, connected, similarly coloured patch per user tap."""
    h,w = rgb.shape[:2]
    result = np.zeros((h,w),'f')
    radius = max(6,int(.58*size))
    for mx,my in marks:
        i,j = int(round(my)),int(round(mx))
        if not (0<=i<h and 0<=j<w):
            continue
        area = np.s_[max(0,i-radius):i+radius+1,max(0,j-radius):j+radius+1]
        y,x = min(i,radius),min(j,radius)
        c = ndi.gaussian_filter(rgb[area],(max(.65,size*.006),)*2+(0,))
        light = c.mean(axis=2)
        chroma = c/(light[...,None]+16)
        sample = np.s_[max(y-2,0):y+3,max(x-2,0):x+3]
        diff = np.linalg.norm(chroma-np.median(chroma[sample],axis=(0,1)),axis=2)
        ratio = np.log((light+20)/(np.median(light[sample])+20))
        bright = np.where(ratio>0,ratio*.28,-ratio)
        diff *= np.where(ratio>0,1-.38*np.clip(ratio,0,1),1)
        mask = (diff/.31)**2+(bright/.62)**2 < 1
        # Small dark creases and highlights should not puncture a finger.
        smooth = max(1,size*.011)
        mask = ndi.gaussian_filter(mask.astype("f"),smooth)>.42
        mask = ndi.binary_fill_holes(mask)
        labels,_ = ndi.label(mask)
        if not labels[y,x]:
            continue
        part = labels==labels[y,x]
        # Extend only through photo cuts, preserving the visible finger section.
        pad = max(2,int(size*.12))
        dist = ndi.distance_transform_edt(np.pad(part,pad,mode='edge'))[pad:-pad,pad:-pad]
        dist = ndi.gaussian_filter(dist,max(.8,size*.015))
        yy,xx = np.ogrid[:part.shape[0],:part.shape[1]]
        t = np.clip((radius-np.hypot(yy-y,xx-x))/(.52*radius),0,1)
        rounded = np.sqrt(np.clip(dist/(size*.12),0,1))
        lift = (.145*size*scale*rounded + local_detail(c,size)*.85)*np.clip(dist/(.018*size),0,1)
        result[area] = np.maximum(result[area],ndi.gaussian_filter(lift,max(.8,.008*size))*t*t*(3-2*t))
    return result


def shadow_weight(rgb, face_width):
    """Discount coherent light steps. Compact ridges have opposing gradients."""
    c = np.asarray(rgb,dtype='f')
    value = c @ np.array([.213,.715,.072],dtype='f')
    lum = np.log(12+value)
    unit = np.clip(face_width,.01,800)
    sigma = max(1.2,.03*unit)
    smooth = ndi.gaussian_filter(lum,max(.6,.006*unit))
    dy,dx = np.gradient(smooth)
    average = lambda a: ndi.gaussian_filter(a,sigma)
    step = np.hypot(average(dx),average(dy))
    coherence = step/(average(np.hypot(dx,dy))+1e-6)
    # Changes in normalized colour can indicate a material boundary.
    chroma = (c[...,0]-c[...,2])/(value+16)
    cy,cx = np.gradient(average(chroma))
    chroma_edge = np.hypot(cx,cy)*sigma
    evidence = (np.clip((coherence-.32)/.5,0,1) *
                np.clip((step*sigma-.025)/.1,0,1) *
                np.clip(1.15-5*chroma_edge,.25,1))
    risk = ndi.maximum_filter(evidence,size=max(3,round(sigma)))
    return 1-.85*ndi.gaussian_filter(risk,max(.6,.3*sigma))
