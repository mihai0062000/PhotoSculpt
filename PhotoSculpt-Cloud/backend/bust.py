"""One closed portrait bust per selection, upright in millimetres."""
import numpy as np
from scipy.interpolate import LinearNDInterpolator, PchipInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt
from scipy.spatial import QhullError


def unit(vector):
    n = np.linalg.norm(vector)
    if n < 1e-5:
        raise ValueError("Use a clearer front-facing portrait.")
    return vector/n


def face_frame(p):
    # Align temples and vertical axis in the estimated camera frame.
    horizontal = unit(p[454]-p[234])
    normal = unit(np.cross(horizontal,p[152]-p[10]))
    down = np.cross(normal,horizontal)
    if normal[2] < .73:
        raise ValueError("Use a more frontal main photo for this bust.")
    rotation = np.column_stack((horizontal,down,normal))
    local = (p-(p[454]+p[234])/2) @ rotation
    height = local[152,1]-local[10,1]
    if height <= 1 or not .55 < np.ptp(local[:,0])/height < 1.22:
        raise ValueError("Cannot fit the head. Try another primary view.")
    return local,rotation,height


def portrait_field(record, texture, influence, amount, height, scene):
    p,delta = record
    local,rotation,span = face_frame(p)
    # The primary landmarks define the face. Only depth is adjusted by other views.
    scale = .465/span
    px = local[:,0]*scale
    pz = .395+(local[152,1]-local[:,1])*scale
    depth = (.221-(local[:,2]-local[168,2])*scale*.84
             - influence*delta*np.linalg.norm(p[454]-p[234])*scale*rotation[2,2])
    n = 400
    zz,xx = np.mgrid[.36:.90:complex(n),-.26:.26:complex(n)]
    try:
        field = LinearNDInterpolator(np.c_[pz,px],np.c_[depth,p[:,:2]])(zz,xx)
    except QhullError:
        raise ValueError("Unstable face fit. Try another photo.") from None
    valid = np.isfinite(field[...,0])
    d,u,v = np.nan_to_num(field).transpose(2,0,1)
    # Smooth triangulation facets before restoring registered image detail.
    d = gaussian_filter(d,4.1)/np.maximum(gaussian_filter(valid.astype(float),4.1),1e-8)
    if scene is not None:
        # Keep small depth variations in the primary camera frame, avoiding
        # low-frequency pose and perspective already supplied by the mesh.
        sample = map_coordinates(scene,[v,u],order=1,mode="nearest")
        def lowpass(sigma):
            return gaussian_filter(sample*valid,sigma)/np.maximum(
                gaussian_filter(valid.astype(float),sigma),1e-8)
        spread = np.ptp(np.percentile(sample[valid],[5,95]))
        d += .0055*np.tanh((lowpass(3)-lowpass(15))/max(.035*spread,1e-6))
    if texture is not None and amount:
        detail = map_coordinates(texture,[v,u],order=1,mode="nearest")
        d += amount/height*gaussian_filter(detail,1.1)
    distance = distance_transform_edt(np.pad(valid,1))[1:-1,1:-1]
    weight = gaussian_filter(np.clip(distance/46,0,1),9)
    d = d[tuple(distance_transform_edt(~valid,return_distances=False,return_indices=True))]
    return d,weight


def build(record, texture, influence, amount, height, preview=False, scene=None, hair=False):
    d,weight = portrait_field(record,texture,influence,amount,height,scene)
    # Each ring is a pair of graphs over X. Back and front never cross.
    # Columns: elevation, half width, forward radius, rear radius.
    profile = np.array([
        [0,.342,.198,.198],[.009,.35,.204,.204],[.047,.35,.204,.204],
        [.057,.33,.193,.193],[.068,.314,.181,.181],[.107,.354,.193,.19],
        [.152,.387,.18,.174],[.197,.366,.154,.156],[.25,.25,.123,.14],
        [.298,.146,.094,.134],[.34,.126,.092,.14],[.374,.122,.106,.147],
        [.396,.126,.185,.155],[.422,.144,.211,.164],[.49,.18,.213,.19],
        [.59,.204,.216,.233],[.688,.206,.216,.263],[.775,.21,.211,.263],
        [.86,.202,.208,.242],[.924,.17,.176,.202],[.965,.119,.118,.145],
        [.989,.071,.072,.089],[.999,.022,.021,.028]])
    rows,cols = (288,288) if preview else (480,480)
    t = np.linspace(0,.999,rows)
    rx,front,back = PchipInterpolator(profile[:,0],profile[:,1:])(t).T
    # More angular samples on the face. Traverse counterclockwise from the nose.
    theta = np.linspace(-np.pi,np.pi,cols,endpoint=False)
    theta -= .36*np.sin(theta)
    cs = np.cos(theta)
    x = rx[:,None]*np.sin(theta)
    z = np.broadcast_to(t[:,None],x.shape)
    y = -np.where(cs>=0,front[:,None],back[:,None])*cs
    coords = [(z-.36)/.54*(len(d)-1),(x+.26)/.52*(len(d)-1)]
    a = map_coordinates(weight,coords,order=1)*np.clip((cs-.18)/.42,0,1)
    target = np.clip(map_coordinates(d,coords,order=1),.01,.36)
    y = y*(1-a)-target*a
    # Stylized pinnae and taper behind the jaw. Displace laterally only
    # around the sides, leaving all fitted facial coordinates alone.
    ear = ((z-.601)/.096)**2 + ((y+.018+(z-.60)*.15)/.052)**2
    rim = np.clip(1-ear,0,1)
    x += np.sign(x)*(.072*rim**1.5 - .051*rim**3)

    if hair:
        # Optional stylized swept hair, never used in the fitted facial field.
        line = .68+.165*cs+.016*np.sin(3*theta)
        blend = np.clip((z-line)/.045,0,1)
        locks = .5+.5*np.cos(26*theta-20*z+1.6*np.sin(theta*5))
        cap = blend**2*(3-2*blend)*np.clip((1-z)/.08,0,1)
        cap *= 1-np.clip(a*4,0,1)
        thickness = cap*(.013+.009*locks+.012*np.maximum(0,cs))
        x += thickness*np.sin(theta)
        y -= thickness*cs
    v = np.stack((x,y,z),axis=-1).reshape(-1,3)
    ids = np.arange(len(v),dtype=np.int32).reshape(rows,cols)
    i = ids[:-1].ravel()
    j = np.roll(ids[:-1],-1,axis=1).ravel()
    triangles = [np.column_stack((i,j,i+cols)),np.column_stack((j,j+cols,i+cols))]
    for rim,k in [(ids[0,::-1],len(v)),(ids[-1],len(v)+1)]:
        triangles.append(np.column_stack((rim,np.roll(rim,-1),np.full(cols,k,np.int32))))
    v = np.vstack((v,[[0,0,0],[0,0,1]]))
    return (v*height).astype('<f4'),np.vstack(triangles).astype('<i4')
