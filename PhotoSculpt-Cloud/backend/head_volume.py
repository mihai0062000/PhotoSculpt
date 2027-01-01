"""Experimental full skulls and necks registered to a group relief. Units: mm."""
import numpy as np
from scipy import ndimage as ndi
from manifold3d import Manifold, OpType, Error
from figures import loft, solid, ramp
from bust import shell


def portrait(points, field, width, height, rear, preview, gray):
    # Work in the rolled temple frame. Horizontal sections close behind the
    # jaw, allowing a real undercut between the chin, throat and upper chest.
    center = (points[234]+points[454])/2
    axis = points[454]-points[234]
    size = np.linalg.norm(axis)
    if size < width*.035 or axis[0] < .65*size:
        raise ValueError("Use a larger, more frontal face for solid heads.")
    right = axis/size
    up = np.array([-right[1],right[0]])
    chin = points[152]
    span = (points[10]-chin)@up/size
    if not .76 < span < 1.65:
        raise ValueError("Use a less tilted face for solid heads.")
    origin = center + up*((chin-center)@up)
    shift = np.clip((chin-center)@right/size,-.16,.16)
    def sample(x,z,data=field):
        return ndi.map_coordinates(data,[z*(field.shape[0]-1)/height,
                                          x*(field.shape[1]-1)/width],
                                   order=1,mode='nearest')
    nose = sample(*points[1,None].T)[0]
    profile = [(0,.043,.045,-.36),(.027,.16,.135,-.30),
               (.10,.275,.293,-.175),(.21,.375,.435,-.032),
               (.38,.455,.54,.04),(.58,.50,.602,.075),
               (.78,.525,.625,.092),(1.05,.526,.624,.086),
               (1.24,.505,.591,.085),(1.40,.446,.519,.080),
               (1.54,.314,.363,.075),(1.62,.165,.194,.065),
               (1.647,.016,.018,.062)]
    def shape(x,y,z,t):
        x = x+shift*(1-ramp(z/.68))
        front = np.cos(t)
        xw = origin[0]+size*x*right[0]+z*span*size/1.18*up[0]
        zw = origin[1]+size*x*right[1]+z*span*size/1.18*up[1]
        measured = (nose-sample(xw,zw))/size-.72
        blend = ramp((front-.28)/.46)*ramp(z/.125)*(1-ramp((z-1.11)/.39))
        # Never let the transferred patch fold through the back of a ring.
        y = y+blend*(np.clip(measured,-.9,-.115)-y)
        y = y*(1+(rear-1)*ramp(y/.36))
        # Extend the cap around the skull. Use only visible luminance
        # variation for the front hair texture, with a smooth hidden side.
        hairline = .80+.34*front+.06*np.sin(t*3)
        band = ramp((z-hairline+.04)/.21)*(1-ramp((z-1.46)/.185))
        cap = .018*band
        if gray is not None:
            value = sample(xw,zw,gray)
            # Vary the visible hairline using local contrast with the brow.
            brow = sample(*points[10,None].T,gray)[0]
            dark = ramp((brow-value+10)/85)
            detail = value-ndi.gaussian_filter(value,3)
            cap += band*ramp((front+.08)/.67)*(.034*dark+np.clip(detail/1550,-.02,.02))
        # Ear protrusions are integrated into the rings, not detached shells.
        angle = (abs(t)-1.38+.12*(z-.60))/.17
        radial = angle**2+((z-.60)/.168)**2
        ear = .075*np.exp(-radial**2)-.031*np.exp(-4*radial)
        lateral = (ear+cap)*np.sin(t)*size
        xw += lateral*right[0]
        zw += lateral*right[1]
        return xw,(y-front*(cap+ear))*size,zw
    head = loft(profile,124 if preview else 256,184 if preview else 384,shape)
    neck = loft([(-.62,.12,.13,.06),(-.43,.418,.32,.06),(-.285,.415,.342,.076),
                 (-.10,.339,.322,.087),(.05,.298,.307,.083),
                 (.21,.326,.34,.082),(.38,.35,.34,.075)],48,96)
    neck = neck.scale((size,size,size)).translate((origin[0],0,origin[1]))
    return head,neck,(origin[0],origin[1],size)


def assemble(depth,lift,cells,records,offset,scale,width,height,job,color=None):
    preview = job.action=='sculpture_preview'
    field = depth+job.anatomy*lift
    gray = color.mean(axis=2) if color is not None else None
    parts,anchors = [],[]
    for p,_ in records:
        points = (p[:,:2]-offset)*scale
        points[:,1] = height-points[:,1]
        if not (0<=points[1,0]<width and 0<=points[1,1]<height):
            continue
        head,neck,anchor = portrait(points,field,width,height,job.rear_scale,preview,gray)
        parts.extend([head,neck])
        anchors.append(anchor)
    if not anchors:
        raise ValueError("Keep a marked face in the crop.")
    # Keep the photographed clothing and hands. Roll the shoulder surface
    # under the neck instead of closing a single sheet over the chin.
    # Limit the cost of solid booleans independently of facial sampling.
    factor = min(1,(285 if preview else 590)/max(cells.shape))
    surface = ndi.zoom(depth[:-1,:-1],factor,order=1)
    cells = ndi.zoom(cells,factor,order=0)
    h,w = cells.shape
    step = width/w
    xx = (np.arange(w)+.5)*step
    zz = (np.arange(h)+.5)*height/h
    centers,chins,sizes = np.array(sorted(anchors)).T
    unit = np.median(sizes)
    # Keep a shoulder shelf on either side of each neck even when the
    # subjects are at very different heights.
    levels = chins-.015*sizes
    ceiling = np.full_like(xx,levels[0])
    for i,gap in enumerate(np.diff(centers)):
        if gap < .35*unit:
            raise ValueError("Solid heads need side-by-side faces.")
        ceiling += (levels[i+1]-levels[i])*ramp(((xx-centers[i])/gap-.32)/.36)
    distance = np.min(abs(xx[:,None]-centers)/sizes,axis=1)
    ceiling -= unit*(.17*distance+.19*ramp((distance-.48)/.88))
    ceiling = ndi.gaussian_filter1d(ceiling,max(.5,.13*unit/step))
    mask = cells & (zz[:,None]<ceiling)
    labels,n = ndi.label(mask)
    if not n:
        raise ValueError("Include the shoulders and upper chest in the crop.")
    mask = labels==(1+np.bincount(labels.ravel())[1:].argmax())
    # Chamfer the upper edge only. The base remains on the photo cut.
    dist = ndi.distance_transform_edt(np.pad(mask,((0,1),(0,0))))[:-1]*step
    dist = ndi.gaussian_filter(dist,max(1,.052*unit/step))
    frac = np.clip(dist/(.36*unit),0,1)
    roll = np.sqrt(frac*(2-frac))

    detail = surface-np.median(surface[mask])
    front = -(.385*unit+detail)*roll
    front -= .066*unit*roll*np.exp(-(distance/.58)**2)
    back = (.45+.12*np.exp(-(distance/.59)**2))*unit*job.rear_scale*roll
    back = np.maximum(back,front+1.6)
    top = (np.flatnonzero(mask.any(axis=1))[-1]+1)*height/h
    vertices,faces = shell(mask[::-1],front[::-1],back[::-1],step,top)
    vertices[:,0] += width/2
    parts.append(solid(vertices,faces))
    group = Manifold.batch_boolean(parts,OpType.Add)
    frame = Manifold.cube((width,6*width,height)).translate((0,-3*width,0))
    group = group ^ frame
    shells = [m for m in group.decompose() if m.volume()>1e-6]
    if group.status()!=Error.NoError or len(shells)!=1:
        raise ValueError("Solid heads could not connect. Include more of the shoulders.")
    mesh = shells[0].to_mesh()
    return np.array(mesh.vert_properties[:,:3],dtype='<f4'),mesh.tri_verts.astype('<i4')
