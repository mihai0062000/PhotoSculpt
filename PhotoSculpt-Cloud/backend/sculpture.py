"""Keep a subset of the actual relief triangles and fit a posterior surface."""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from bust import silhouette
from solid import grid, mesh


def posterior(x, y, cells, step, heads, scale):
    # Image coordinates in mm, top down. Continue across the bottom cut so
    # shoulders end in a cross section rather than tapering to a knife edge.
    inside = np.pad(cells, ((0,1),(0,1)), mode='edge')
    border = np.pad(inside, ((0,1),(1,1)))
    distance = ndi.distance_transform_edt(border)[:-1,1:-1] * step
    radius = max(step, distance.max())
    depth = .85*np.sqrt(np.maximum(0, distance*(2*radius-distance)))
    if heads:
        # Rounded skulls, narrower necks and overlapping shoulders. All are
        # clipped by the source silhouette, including any holes between limbs.
        depth *= .22
        for cx, brow, chin, size in heads:
            u = (x-cx)/size
            t = (y-chin)/size
            skull = 1 - (u/.59)**2 - ((y-(brow+.29*(chin-brow)))/(.81*size))**2
            neck = 1 - (u/.37)**2 - ((t-.04)/.66)**2
            shoulders = 1 - (u/1.18)**2 - (np.minimum(t-.85,0)/.96)**2
            for field, gain in ((skull,.89),(neck,.53),(shoulders,.65)):
                np.maximum(depth, size*gain*np.sqrt(field.clip(0)), out=depth)
        depth = ndi.gaussian_filter(depth, min(18, max(1, radius*.05/step)))
    distance = np.minimum(distance*1.6, ndi.gaussian_filter(distance, min(30,max(1,radius*.14/step)),mode="nearest"))
    taper = np.clip(distance/(.58*radius),0,1)
    return 1.6 + scale*depth*np.sqrt(taper*(2-taper))


def facial_volume(depth, width, height, portraits, offset, pixel_scale, influence, color, definition, guard, contour_fit):
    """Fit a smooth displacement to the difference between relief and face depth."""
    from scipy.interpolate import RBFInterpolator
    ny,nx = depth.shape
    lift = np.zeros_like(depth)
    protect = np.zeros_like(depth)
    for p,delta in portraits:
        xy = (p[:,:2]-offset)*pixel_scale
        if not (0<=xy[1,0]<width and 0<=xy[1,1]<height):
            continue
        size = np.linalg.norm(p[234]-p[454])*pixel_scale[0]
        if size<1.e-5:
            continue
        origin = (xy[234]+xy[454])/2
        q = (xy-origin)/size
        # The target uses estimated relative Z in face-width units. Subtract
        # existing relief projection to avoid doubling the nose or smile.
        ix,iy = (xy*[(nx-1)/width,(ny-1)/height]).T
        broad = ndi.gaussian_filter(depth, min(12,size*(nx-1)/width*.021))
        old = ndi.map_coordinates(broad,[ny-1-iy,ix],order=1,mode='nearest')
        z = -p[:,2]*pixel_scale[0]/size - influence*delta
        target = (z-np.mean(z[[234,454]])) - (old-np.mean(old[[234,454]]))/size
        # Control extrapolation across the hairline and under the jaw.
        anchors = np.array([[-.59,-.48],[.59,-.48],[-.38,-.72],[.38,-.72],
                            [0,-.76],[-.52,.40],[.52,.40],[-.34,.66],[.34,.66],
                            [0,.80],[0,1.04],[0,-1.]])
        values = [0,0,.16,.16,.32,0,0,.11,.11,.24,.14,0]
        fit = RBFInterpolator(np.vstack([q,anchors]),np.r_[target,values],
                              smoothing=np.r_[.085*10**(-definition*np.clip((.46-abs(q[:,0]))/.22,0,1)),np.full(len(anchors),.004)])
        # Evaluate on a fixed local lattice independent of the export pitch.
        gy,gx = np.mgrid[-1:1.04:121j,-.65:.65:81j]
        field = fit(np.c_[gx.ravel(),gy.ravel()]).reshape(gx.shape)
        def fade(a):
            a = np.clip(a,0,1)
            return a*a*(3-2*a)
        field = np.clip(field,0,.85)*fade((.59-abs(gx))/.15)*fade((1+gy)/.25)
        # Transition under the jaw into a narrower neck, then the existing shirt.
        neck = .23*np.exp(-((gx/.31)**2 + ((gy-.79)/.45)**2))
        field = np.maximum(field,neck*fade((.59-abs(gx))/.15))*fade((1.04-gy)/.36)
        if contour_fit:
            original = field.copy()
            # Regularize the peripheral band only. Preserve the landmark fit
            # around the eyes, nose and lips, including off-centre profiles.
            center = np.mean(q[[33,263,1,61,291]],axis=0)
            band = fade((abs(gx-center[0])-.28)/.17)
            field = field + band*(ndi.gaussian_filter(field,3.8)-field)
            field *= fade((.64-abs(gx))/.12)
            # When the temples overlap in projection the hidden half can
            # otherwise fold through the visible cheek.
            yaw=abs(z[234]-z[454])
            profile=fade((yaw-.36)/.39)
            dome=.39*np.sqrt(np.clip(1-((gx+.13*q[1,0])/.69)**2-((gy+.04)/.86)**2,0,1))
            field=(1-.68*profile)*field+.68*profile*ndi.gaussian_filter(dome,3)*fade((.64-abs(gx))/.13)
            # Keep the whole visible expression inside an expanded convex hull.
            from scipy.spatial import ConvexHull, QhullError
            try:
                hull=ConvexHull(q[[33,133,362,263,61,291,4,17,168,70,300]])
                distance=np.maximum.reduce([a*gx+b*gy+c for a,b,c in hull.equations])
                core=fade((.125-distance)/.105)
            except QhullError:
                core=np.zeros_like(field)
            field+=core*(original-field)
        xs = (np.linspace(0,width,nx)-origin[0])/size
        ys = (np.linspace(height,0,ny)-origin[1])/size
        cols,rows = np.flatnonzero(abs(xs)<(.65 if contour_fit else .6)),np.flatnonzero(abs(ys)<1.04)
        yy,xx = np.meshgrid((ys[rows]+1)*120/2.04,(xs[cols]+.65)*80/1.3,indexing='ij')
        patch = ndi.map_coordinates(field,[yy,xx],order=3)*size
        area = np.ix_(rows,cols)
        if contour_fit:
            trusted=ndi.map_coordinates(core,[yy,xx],order=1)
            protect[area]=np.maximum(protect[area],trusted)
        # Preserve the original expression and local depth contrast.
        detail = depth[area]-broad[area]
        patch += .5*detail*fade(patch/(size*.22))
        if definition and color is not None:
            from details import local_detail
            rgb = color[area].astype('f')
            residual = local_detail(rgb,size*(nx-1)/width)
            if guard is not None:
                residual *= guard[area]
            patch += definition*residual*fade(patch/(size*.21))*np.clip(size/48,.5,1.8)
        lift[area] = np.maximum(lift[area],patch)
    return lift,protect


def blend_rim(face,back,i,j,strength,dx,dy,front,lookup,used,nx,rounded):
    # Round the staircase at the silhouette, leaving frame cuts untouched.
    prev = np.zeros(len(face),np.int32)
    prev[j] = i
    rim = (face[i,2]>face[:,2].min()+dy) & (face[i,2]<face[:,2].max()-dy) & (face[i,0]>face[:,0].min()+dx) & (face[i,0]<face[:,0].max()-dx)
    a,b,c = prev[i[rim]],i[rim],j[rim]
    xy = face[:,[0,2]].copy()
    old = xy.copy()
    mid = (face[:,1]+back[:,1])*.5
    strength = min(1.,strength*1.6)
    for _ in range(85 if rounded else 24):
        xy[b] = .5*xy[b]+.25*(xy[a]+xy[c])
        mid[b] = .5*mid[b]+.25*(mid[a]+mid[c])
    # Propagate the relaxed boundary into the neighbouring strip.
    rows,cols = np.divmod(np.flatnonzero(used),nx)
    lookup[~used] = -1
    grid = np.pad(lookup.reshape(-1,nx),1,constant_values=-1)
    near = np.stack([grid[rows+r,cols+c] for r,c in ((1,0),(1,2),(0,1),(2,1))])
    inside = near.min(axis=0)>=0
    inside[i] = False
    band = np.zeros(len(face),bool)
    band[b] = True
    for _ in range(14 if rounded else 7):
        band |= inside & band[near].any(axis=0)
    ids = np.flatnonzero(inside & band)
    links = near[:,ids]
    strip = front[band[front].any(axis=1)]
    for _ in range(36 if rounded else 12):
        xy[ids] = xy[links].mean(axis=0)
    xy = old+strength*(xy-old)
    for _ in range(9):
        u,v,t = xy[strip].transpose(1,0,2)
        bad = (v[:,0]-u[:,0])*(t[:,1]-u[:,1])-(v[:,1]-u[:,1])*(t[:,0]-u[:,0])<dx*dy*.1
        if not bad.any():
            break
        fix = strip[bad].ravel()
        xy[fix] = (old[fix]+xy[fix])*.5
    else:
        xy = old
    face[:,[0,2]] = back[:,[0,2]] = xy
    for sheet,offset in ((face,-.8),(back,.8)):
        values = sheet[:,1].copy()
        values[b] = mid[b]+offset
        for _ in range(100 if rounded else 36):
            values[ids] = .5*values[ids]+.5*values[links].mean(axis=0)
        sheet[:,1] += strength*(values-sheet[:,1])


def build(z, raw, job, ratio, outlines, portraits, left, top, rgb=None, guard=None):
    width, height = job.width, job.width*ratio
    pitch = job.pitch
    if job.action=='sculpture_preview':
        limit = 480 if portraits and rgb is not None else 360
        pitch = max(pitch, max(width,height)/limit)
    nx,ny = grid(width,height,pitch)
    h,w = z.shape
    marks,heads = [],[]
    for p,_ in portraits:
        px,py = p[:,0]-left,p[:,1]-top
        if not (0<=px[1]<w and 0<=py[1]<h):
            continue
        marks.append((px[1],py[1]))
        size = max(abs(px[454]-px[234])*width/w, (py[152]-py[10])*height/h*.76)
        if size>0:
            heads.append(((px[454]+px[234])*.5*width/w, py[10]*height/h, py[152]*height/h, size))
    start = max(head[2] for head in heads)*h/height if job.join_nearby and heads else None
    mask,discarded = silhouette(raw, job.group_cut, outlines, marks, start)
    cells = np.array(Image.fromarray(mask).resize((nx-1,ny-1),Image.Resampling.NEAREST))[::-1].copy()
    if ndi.label(cells)[1]!=1:
        raise ValueError("Disconnected silhouette. Adjust the cutoff, contours or pitch.")
    v,f = mesh(z,width,job.base,job.relief,pitch,ratio)
    # solid.mesh writes two contiguous blocks of top triangles.
    keep = np.tile(cells.ravel(),2)
    front = f[:len(keep)][keep]
    a,b,c = front[:len(front)//2].T
    d = a+nx
    pad = np.pad(cells,1)
    edges = []
    for i,j,neighbor in ((a,b,pad[:-2,1:-1]),(b,c,pad[1:-1,2:]),
                         (c,d,pad[2:,1:-1]),(d,a,pad[1:-1,:-2])):
        exposed = ~neighbor[cells]
        edges.append(np.column_stack((i[exposed],j[exposed])))
    i,j = np.vstack(edges).T
    if len(np.unique(i))!=len(i):
        raise ValueError("Pinched outline. Adjust the cutoff or XY pitch.")
    used = np.zeros(nx*ny,bool)
    used[front] = True
    lookup = np.cumsum(used,dtype=np.int32)-1
    front,i,j = lookup[front],lookup[i],lookup[j]
    surface = v[:nx*ny].reshape(ny,nx,3)
    x,y,depth = np.moveaxis(surface,-1,0)
    thickness = posterior(x,height-y,cells,width/(nx-1),heads,job.rear_scale)
    # Suppress the imprint of eyes and clothing on the back only.
    smooth = ndi.gaussian_filter(depth, min(22,max(1,min(nx,ny)/33)))
    rear = np.maximum(1.6-depth, thickness-smooth)
    face = surface.reshape(-1,3)[used][:,[0,2,1]].copy()
    face[:,1] *= -1
    back = face.copy()
    back[:,1] = rear.ravel()[used]
    color = None
    if rgb is not None:
        color = np.asarray(Image.fromarray(rgb).resize((nx,ny),Image.Resampling.BILINEAR))[::-1]
    if job.hand_marks and job.hand_strength:
        from details import hand_volume
        if color is None or not heads:
            raise ValueError("Mark a face in Multi-photo before adding hands.")
        marks = [(x*(nx-1),(1-y)*(ny-1)) for x,y in job.hand_marks]
        step = width/(nx-1)
        size = min(np.median([head[3] for head in heads])/step,max(nx,ny)*.55)
        added = hand_volume(color.astype('f'),marks,size,step)
        face[:,1] -= job.hand_strength*added.ravel()[used]
    if job.solid_heads and job.anatomy and not heads:
        raise ValueError("Mark a face in Multi-photo before building solid heads.")
    if heads and job.anatomy:
        if guard is not None:
            guard=np.asarray(Image.fromarray(guard).resize((nx,ny),Image.Resampling.BILINEAR))[::-1]
        lift,protect = facial_volume(depth,width,height,portraits,(left,top),(width/w,height/h),job.settings.influence,color,job.definition if color is not None else 0,guard,job.contour_fit)
        if job.solid_heads:
            from head_volume import assemble
            projection = depth.copy()
            projection.ravel()[used] = -face[:,1]
            return (*assemble(projection, lift, cells, portraits, (left,top),
                              (width/w,height/h), width, height, job, color), discarded)
        if job.contour_fit:
            from torso import fit,edge_profile,under_jaw
            step=width/(nx-1)
            footprint=used.reshape(ny,nx)
            scale=np.median([head[3] for head in heads])
            previous=lift
            lift,back_shape=fit(x,height-y,footprint,heads,lift,step)
            curve=edge_profile(footprint,step,scale)
            lift*=curve
            # Round the perimeter in physical units. Keep the high-frequency
            # depth field in the interior.
            spread=min(23,.047*scale/step)
            band=ndi.gaussian_filter(footprint.astype('f'),spread)
            peripheral=np.clip((.995-band)*4,0,1)
            lift+=peripheral*(ndi.gaussian_filter(lift,spread)-lift)
            lift+=protect*(previous-lift)
            lift=under_jaw(x,height-y,portraits,(left,top),(width/w,height/h),lift,protect,
                           depth+job.anatomy*lift)
            fitted=np.maximum(1.6-depth,1.6+back_shape*curve*job.rear_scale-smooth)
            back[:,1]+=min(1.,job.anatomy*1.6)*(fitted.ravel()[used]-back[:,1])
        face[:,1] -= job.anatomy*lift.ravel()[used]
        blend_rim(face,back,i,j,job.anatomy,width/(nx-1),height/(ny-1),front,lookup,used,nx,job.contour_fit)
    n = len(face)
    triangles = np.vstack((front,front[:,::-1]+n,np.c_[j,i,i+n],np.c_[j,i+n,j+n]))
    return np.vstack((face,back)),triangles,discarded
