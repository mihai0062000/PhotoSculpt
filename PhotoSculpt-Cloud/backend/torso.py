"""Fit connected volumes inside the photographed silhouette, in print mm."""
import numpy as np
from scipy import ndimage as ndi


def ramp(x):
    t = np.clip(x,0,1)
    return t*t*(3-2*t)


def union(a,b,k):
    # Polynomial smooth maximum with no additive lift at the zero boundary.
    overlap = np.maximum(0,k-np.abs(a-b))
    return np.maximum(a,b) + overlap**2/(4*k)*ramp(np.minimum(a,b)/k)


def torso_axis(mask, x, y, center, chin, size, others):
    # Track occupied row runs below the chin. Exclude neighbouring subjects
    # and prefer broad rows over narrow bridges such as an outstretched arm.
    valid = np.abs(x-center)<2.4*size
    for other in others:
        if other!=center:
            valid &= np.abs(x-center)<=np.abs(x-other)
    rows = np.flatnonzero((y>chin+.28*size)&(y<chin+2.25*size))
    samples = []
    for row in rows[::max(1,len(rows)//25)]:
        ends = np.flatnonzero(np.diff(np.r_[False,mask[row]&valid,False]))
        runs = [(x[a],x[b-1]) for a,b in ends.reshape(-1,2)
                if x[a]<center+.4*size and x[b-1]>center-.4*size and x[b-1]-x[a]>.65*size]
        if runs:
            a,b = max(runs,key=lambda pair:pair[1]-pair[0])
            samples.append(((a+b)/2,(b-a)/2))
    if not samples:
        return center,1.14*size
    axis,radius=np.median(samples,axis=0)
    return center+np.clip(axis-center,-size,size),np.clip(radius,.92*size,1.95*size)


def fit(x,y,mask,heads,faces,step):
    body = np.zeros_like(faces)
    rear = np.zeros_like(faces)
    centers=[h[0] for h in heads]
    true_dist=ndi.distance_transform_edt(np.pad(mask,1,mode='edge'))[1:-1,1:-1]*step
    for cx,brow,chin,size in heads:
        axis,radius=torso_axis(mask,x[0],y[:,0],cx,chin,size,centers)
        # Infer lean from the medial axis of the occupied region under the head.
        lateral=np.abs(x[0]-cx)<2.9*size
        for other in centers:
            if other!=cx:
                lateral &= abs(x[0]-cx)<abs(x[0]-other)
        rows=(y[:,0]>chin+.22*size)&(y[:,0]<chin+1.6*size)
        if rows.any() and lateral.any():
            d=true_dist[np.ix_(rows,lateral)]
            mid=x[0,lateral][np.argmax(d,axis=1)]
            if np.median(d.max(axis=1))>.68*size:
                axis=.35*axis+.65*np.median(mid)
                radius=max(radius,min(1.95*size,np.median(d.max(axis=1))*1.28))
        lean=min(1.,abs(cx-axis)/size)
        t=(y-chin)/size
        # The neck travels from the skull toward the observed shoulder axis.
        middle=cx+(axis-cx)*ramp((t+.50+lean*.12)/1.27)
        u=(x-middle)/size
        neck_radius=.38+.21*ramp((t+.12)/.68)
        neck=np.sqrt(np.clip(1-(u/neck_radius)**2-((t-.11)/.82)**2,0,1))
        level=t+lean*.74
        chest=np.sqrt(np.clip(1-((x-axis)/(radius*1.14))**2-(np.minimum(level-.82,0)/1.25)**2,0,1))
        chest*=ramp((level+.40)/.83)
        front=union(.32*neck,.39*chest,.16)
        skull=np.sqrt(np.clip(1-((x-cx)/(.61*size))**2-
                              ((y-brow-.30*(chin-brow))/(.84*size))**2,0,1))
        back=union(.76*skull,union(.49*neck,.62*chest,.13),.14)
        sigma=min(36,max(.8,.095*size/step))
        body=union(body,ndi.gaussian_filter(front*size,sigma),.08*size)
        rear=union(rear,ndi.gaussian_filter(back*size,sigma),.10*size)
    typical=np.median([h[3] for h in heads])
    # Blend arm and jacket masses into the torso even when they extend
    # outside the estimated shoulder ellipse.
    d=ndi.gaussian_filter(true_dist,min(28,.08*typical/step))
    bulk=typical*np.sqrt(np.clip(d/typical,0,1))
    body=union(body,.29*bulk,.16*typical)
    rear=union(rear,.47*bulk,.12*typical)
    return union(faces,body,.15*typical),rear


def edge_profile(mask, step, size):
    # Cropped edges remain cross sections. Only real silhouettes roll away.
    distance=ndi.distance_transform_edt(np.pad(mask,1,mode='edge'))[1:-1,1:-1]*step
    if mask.all():
        return np.ones(mask.shape,'f')
    smooth=ndi.gaussian_filter(distance,min(24,max(1,.052*size/step)))
    t=np.clip(np.minimum(distance*1.8,smooth)/(.25*size),0,1)
    return np.sqrt(t*(2-t)).astype('f')


def under_jaw(x, y, portraits, offset, scale, lift, protect, surface=None):
    """Recess the throat below the observed mandible in face-local coordinates."""
    from scipy.interpolate import PchipInterpolator
    jaw = [172,136,150,149,176,148,152,377,400,378,379,365,397]
    recess = np.zeros_like(lift)
    soften = np.zeros_like(lift)
    widths = []
    for p,_ in portraits:
        xy = (p[:,:2]-offset)*scale
        if not (0 <= xy[1,0] <= x.max() and 0 <= xy[1,1] <= y.max()):
            continue
        axis = xy[454]-xy[234]
        size = np.linalg.norm(axis)
        if size < 1e-5:
            continue
        horizontal = axis/size
        vertical = np.array([-horizontal[1],horizontal[0]])
        origin = xy[152]
        line = (xy[jaw]-origin) @ np.stack([horizontal,vertical],axis=1)/size
        # A self-occluding profile has no reliable bilateral jaw curve.
        if np.any(np.diff(line[:,0]) <= 0):
            continue
        rows = np.flatnonzero(abs(y[:,0]-origin[1]) < size)
        cols = np.flatnonzero(abs(x[0]-origin[0]) < size)
        patch = np.ix_(rows,cols)
        dx,dy = (x[patch]-origin[0])/size,(y[patch]-origin[1])/size
        u = horizontal[0]*dx+horizontal[1]*dy
        v = vertical[0]*dx+vertical[1]*dy
        curve = PchipInterpolator(line[:,0],line[:,1])
        d = v-curve(np.clip(u,line[0,0],line[-1,0]))
        edge = np.minimum(u-line[0,0],line[-1,0]-u)
        # Measure the separation already present in the projected relief.
        # Sample in physical face coordinates, including when rows run upward.
        stations = np.linspace(line[0,0],line[-1,0],49)
        samples = lift if surface is None else surface
        def profile(distance):
            along = curve(stations)+distance
            sx,sy = origin[:,None]+size*(horizontal[:,None]*stations+
                                          vertical[:,None]*along)
            col = (sx-x[0,0])/(x[0,1]-x[0,0])
            row = (sy-y[0,0])/(y[1,0]-y[0,0])
            return ndi.map_coordinates(samples,[row,col],order=1,mode='nearest')

        separation = (profile(-.035)-profile(.115))/size
        observed = ndi.gaussian_filter1d(separation,3.5)
        # A naturally projecting chin needs less carving. Taper toward the
        # ears so the cheek, jaw angle and side of the neck flow together.
        gain = 1-.86*ramp(np.interp(u,stations,observed)/.24)
        sides = ramp((edge+.025)/.245)
        roundness = ramp(abs(u)/.29)
        drop = ramp((d+.042)/(.145+.05*roundness))
        collar = 1-ramp((v-.098)/.275)
        amount = (.173+.024*roundness)*gain
        amount *= 1-.25*ramp((v-.095)/.15)*np.exp(-(u/.19)**2)
        drop *= collar
        recess[patch] = np.maximum(recess[patch],size*sides*drop*amount)
        # Blend the transition into the sides of the neck. Filter only
        # modelled volume, leaving measured relief and expression intact.
        weight = ramp((v+.21)/.17)*(1-ramp((v-.12)/.25))
        weight *= (1-ramp((abs(u)-.32)/.18))
        soften[patch] = np.maximum(soften[patch],weight)
        widths.append(size)
    available = np.maximum(lift,0)
    ratio = recess/np.maximum(available,1e-6)
    shaped = lift-recess/(1+ratio**4)**.25
    if widths:
        sigma = min(22,.046*np.median(widths)/abs(x[0,1]-x[0,0]))
        smooth = ndi.gaussian_filter(lift,sigma)
        shaped += .72*soften*(smooth-lift)
    return lift+(1-protect)*(np.maximum(shaped,np.minimum(lift,0))-lift)
