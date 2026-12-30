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


def build(z, raw, job, ratio, outlines, portraits, left, top):
    width, height = job.width, job.width*ratio
    pitch = job.pitch
    if job.action=='sculpture_preview':
        pitch = max(pitch, max(width,height)/360)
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
    mask,discarded = silhouette(raw, job.group_cut, outlines, marks)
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
    n = len(face)
    triangles = np.vstack((front,front[:,::-1]+n,np.c_[j,i,i+n],np.c_[j,i+n,j+n]))
    return np.vstack((face,back)),triangles,discarded
