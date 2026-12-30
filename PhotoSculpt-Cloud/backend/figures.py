"""Paired portrait figures. Millimetres at export, head widths while modelling."""
import numpy as np
from scipy.interpolate import PchipInterpolator, LinearNDInterpolator
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.spatial import QhullError
from manifold3d import Manifold as M, Mesh, OpType, Error


def solid(vertices, faces):
    obj=M(Mesh(np.ascontiguousarray(vertices,dtype='f'),np.ascontiguousarray(faces,dtype='uint32')))
    if obj.status()!=Error.NoError or obj.volume()<=0:
        raise ValueError("Invalid figure surface. Try a more frontal photo.")
    return obj


def loft(profile, rows, cols, shape=None):
    """Join horizontal elliptical sections, then cap both ends."""
    profile=np.array(profile)
    h=np.linspace(*profile[[0,-1],0],rows)
    rx,ry,cy=PchipInterpolator(profile[:,0],profile[:,1:])(h).T
    t=np.linspace(-np.pi,np.pi,cols,endpoint=False)
    if shape:
        t-=.48*np.sin(t)
    x=rx[:,None]*np.sin(t)
    y=cy[:,None]-ry[:,None]*np.cos(t)
    z=np.broadcast_to(h[:,None],x.shape)
    if shape:
        x,y,z=shape(x,y,z,t)
    v=np.stack((x,y,z),axis=-1).reshape(-1,3)
    ids=np.arange(len(v)).reshape(rows,cols)
    i=ids[:-1].ravel()
    j=np.roll(ids[:-1],-1,axis=1).ravel()
    faces=[np.c_[i,j,i+cols],np.c_[j,j+cols,i+cols]]
    for rim,k in [(ids[0,::-1],len(v)),(ids[-1],len(v)+1)]:
        faces.append(np.c_[rim,np.roll(rim,-1),np.full(cols,k)])
    return solid(np.vstack((v,v[ids[0]].mean(0),v[ids[-1]].mean(0))),np.vstack(faces))


def ramp(x):
    a=np.clip(x,0,1)
    return a*a*(3-2*a)


def head(p, relief, preview, hair, side):
    # Keep the original camera projection and roll. No generated face texture.
    scale=np.linalg.norm(p[454]-p[234])
    origin=(p[234,0]+p[454,0])/2
    chin=p[152,1]
    if scale<36 or abs(p[234,2]-p[454,2])>.55*scale:
        raise ValueError("Use two clearly visible faces looking toward the camera.")
    span=(chin-p[10,1])/scale
    if not .85<span<1.6:
        raise ValueError("Use a less tilted main view.")
    try:
        # Broad depth only. Expression, texture and local detail are sampled
        # from the same finished relief as the 16-bit export.
        interp=LinearNDInterpolator(np.c_[(p[:,0]-origin)/scale,(chin-p[:,1])/scale],
                                    (p[:,2]-p[168,2])/scale)
    except QhullError:
        raise ValueError("Cannot fit face landmarks.") from None
    def shape(x,y,z,t):
        u=origin+x*scale
        v=chin-z*scale
        h=map_coordinates(relief,[v,u],order=1,mode="nearest")
        front=np.cos(t)
        valid=interp(x,z)
        hit=np.isfinite(valid)
        sigma=3 if preview else 5
        den=gaussian_filter(hit.astype(float),sigma)
        def mean(a):
            return gaussian_filter(np.where(hit,a,0),sigma)/np.maximum(den,1e-6)
        local=h-mean(h)
        # Keep low frequencies from the face fit, add measured image-space
        # variation. The field includes reference corrections and RGB engraving.
        face=-.515+.62*mean(valid)-np.clip(.24*(mean(h)-np.median(h[hit]))+.93*local,-.135,.135)
        alpha=ramp((den-.02)/.86)*ramp((front-.15)/.48)*ramp(z/.12)
        y=y*(1-alpha)+np.minimum(-.08,face)*alpha
        if hair:
            # Asymmetric swept locks, tapered around the temples.
            edge=span-.34+.30*front+.04*np.sin(3*t)+.027*np.sin(7*t)
            band=ramp((z-edge)/.12)*ramp((1.67-z)/.20)
            sweep=t+side*1.25*(z-1.22)+.04*np.sin(t*7+z*4)
            waves=(.012*np.cos(17*sweep)+.009*np.sin(9*sweep)+.006*np.sin(33*sweep))
            volume=.043+.038*front**2+.023*np.sin(3*t+side)
            offset=(volume+waves)*band
            x=x+np.sin(t)*offset+side*.035*ramp((z-1.34)/.32)
            y=y-front*offset
            z=z+.025*band
        return x,y,z
    profile=[(0,.095,.105,-.30),(.055,.225,.275,-.173),(.19,.369,.406,-.048),
             (.365,.441,.494,.032),(.59,.495,.565,.065),(.82,.502,.59,.071),
             (1.09,.503,.596,.07),(1.32,.481,.555,.077),(1.47,.378,.445,.07),
             (1.59,.231,.292,.05),(1.656,.069,.089,.04),(1.662,.017,.019,.04)]
    return loft(profile,112 if preview else 224,144 if preview else 304,shape)


def oval(center,radii,n=32):
    return M.sphere(1,n).scale(radii).translate(center)


def limb(a,b,r,s=None):
    return M.batch_hull([oval(a,(r,r,r)),oval(b,(s or r,)*3)])


def person(p,field,preview,hair,side,spacing,chin,full,holding,frame):
    # Local scale changes the body independently from the head in a close selfie.
    x=side*spacing/2
    y=.375 if holding else -.375
    shoulder=chin-.22
    hip=.24+(chin-.24)*(.505 if full else 0)
    cx=x+side*.245
    parts=[head(p,field,preview,hair,side).translate((x,y,chin))]
    for sign in (-1,1):
        parts.append(oval((x+sign*.478,y+.005,chin+.575),(.085,.123,.192)))
    neck=loft([(0,.389,.325,0),(.145,.337,.308,0),(.31,.292,.28,.011),
               (.5,.302,.325,.043),(.705,.315,.346,.05)],24,48)
    neck=neck.transform([[1,0,(x-cx)/.63,cx],[0,1,0,y+.045],[0,0,1,shoulder-.19]])
    parts.append(neck)
    # Cloth sections, slightly flared hem and an overlap at the collar.
    profile=[(hip-.09,.705,.45,0),(hip+.04,.767,.5,0),
             (hip+.13,.775,.49,0),(hip+.19,.731,.471,0),
             (hip+.37,.717,.467,0),(shoulder-.68,.807,.494,0),
             (shoulder-.32,.898,.509,0),(shoulder-.095,.87,.455,.02),
             (shoulder+.05,.678,.387,.03),(shoulder+.15,.38,.32,.035)]
    def cloth(x,y,z,t):
        u=(z-hip)/(shoulder-hip)
        side_fold=ramp((np.abs(x)-.15)/.42)
        pocket=np.sin(18*t+2.7*np.sin(4*u)+side)
        folds=(.016*pocket+.011*np.cos(31*t-9*u))
        folds*=side_fold*ramp((1-u)/.28)*ramp(u/.20)
        folds+=.023*np.cos(32*u+np.sin(3*t))*np.exp(-((u-.17)/.12)**2)
        return x+folds*np.sin(t),y-folds*np.cos(t),z
    parts.append(loft(profile,76,108,cloth).scale((frame,1,1)).translate((cx,y,0)))
    for sign in (-1,1):
        collar=[(cx+sign*dx,y+dy,shoulder+dz) for dx,dy,dz in [
            (.052,-.476,-.18),(.25,-.52,-.30),(.49,-.316,.012),(.27,-.157,.19)]]
        parts.append(M.batch_hull([oval(c,(.035,.035,.035),16) for c in collar]))
    placket=M.cube((.113,.083,.70),center=True).translate((cx,y-.485,shoulder-.50))
    parts.append(placket)
    for k in range(3):
        parts.append(oval((cx,y-.524,shoulder-.334-.196*k),(.039,.025,.039),20))
    for sign in (-1,1):
        if sign==-side and holding:
            continue
        shoulder_pt=(cx+sign*.784*frame,y,shoulder-.27)
        inner=sign==-side
        ex=cx+sign*(.84 if inner else 1.106)*frame
        elbow=np.array((ex,y-.12 if inner else y+.03,shoulder-(1.26 if full else .99)))
        start=np.array(shoulder_pt)
        seam=start*.30+elbow*.70
        # A sleeve with a folded hem follows the shoulder-to-elbow axis.
        length=np.linalg.norm(start-seam)
        sleeve=loft([(0,.26,.26,0),(.06,.262,.262,0),(.08,.247,.247,0),
                     (length*.65,.29,.30,0),(length,.30,.31,0),
                     (length+.14,.264,.268,0),(length+.24,.151,.16,0),
                     (length+.28,.048,.048,0)],32,40)
        axis=(start-seam)/length
        across=np.cross([0,1,0],axis)
        across/=np.linalg.norm(across)
        basis=np.column_stack((across,np.cross(axis,across),axis,seam))
        parts.extend([sleeve.transform(basis),limb(seam,elbow,.211,.19)])
        if full:
            # Relaxed arm, with a tucked thumb and rounded finger tips.
            wrist=(ex-sign*.106,y-.44,hip+.095)
            middle=.64*elbow+.36*np.array(wrist)
            parts.extend([limb(elbow,middle,.19,.181),limb(middle,wrist,.181,.126)])
            parts.append(oval((wrist[0],wrist[1],wrist[2]-.125),(.127,.151,.208)))
            for k in range(4):
                dy=-.09+.06*k
                parts.append(limb((wrist[0],wrist[1]+dy,wrist[2]-.18),
                                  (wrist[0]-sign*.04,wrist[1]+dy,wrist[2]-.37+.02*abs(k-1)),.054,.045))
            parts.append(limb((wrist[0],wrist[1]-.08,wrist[2]-.05),
                              (wrist[0]-sign*.08,wrist[1]-.166,wrist[2]-.219),.069,.055))
        else:
            parts.append(limb(elbow,(ex-sign*.29,y-.36,.28),.19,.15))
    if full:
        for sign in (-1,1):
            # Tapered trousers with a crease above the ankle and layered shoes.
            ankle=cx+sign*.39*frame
            section=[(.466,.243,.281,0),(.585,.253,.29,0),(.64,.26,.31,.017),
                     (.73,.24,.276,0),(.92,.259,.297,0),((hip+.5)*.49,.273,.30,-.063),
                     ((hip+.5)*.52,.286,.33,-.055),(hip-.63,.339,.395,0),
                     (hip-.2,.394,.43,0),(hip,.385,.418,0)]
            pant=loft(section,54,40).translate((ankle,y,0))
            parts.append(pant)
            shoe=loft([(.198,.264,.51,-.14),(.225,.285,.536,-.14),
                       (.285,.287,.537,-.14),(.3,.27,.515,-.14),(.38,.268,.49,-.13),
                       (.481,.247,.36,-.021),(.545,.213,.232,0)],26,48)
            parts.append(shoe.rotate((0,0,sign*8)).translate((ankle,y,0)))
        waist=[(hip-.49,.472,.281,0),(hip-.399,.681,.396,0),
               (hip-.26,.745,.437,0),(hip+.02,.74,.46,0)]
        parts.append(loft(waist,20,48).scale((frame,1,1)).translate((cx,y,0)))
    return parts,(cx,y,shoulder)


def embrace(a,b,direction):
    # Route a sleeve behind both backs and lay the hand across the far shoulder.
    x,y,z=a
    u,v,w=b
    elbow=(u-.11*direction,v+.647,w-.07)
    wrist=(u+.64*direction,v+.15,w+.073)
    parts=[limb((x+.57*direction,y+.14,z-.23),elbow,.266,.195),
           limb(elbow,wrist,.20,.137),
           oval((u+.626*direction,v-.038,w+.036),(.194,.265,.133))]
    for k in range(4):
        dx=(.465+.097*k)*direction
        start=(u+dx,v-.161,w+.04-.024*k)
        end=(u+dx-.06*direction,v-.389,w-.12-.022*k)
        parts.append(limb(start,end,.063,.052))
    return parts


def build(records,field,height,preview=False,full=True,hair=True,arm="left", right_ratio=1.0):
    if len(records)!=2:
        raise ValueError("Mark exactly two people for this pose.")
    left,right=sorted((p for p,_ in records),key=lambda p:p[1,0])
    unit=np.mean([np.linalg.norm(p[454]-p[234]) for p in (left,right)])
    spacing=np.clip((right[1,0]-left[1,0])/unit,1.14,1.64)
    tilt=np.clip((left[152,1]-right[152,1])/unit,-.36,.36)
    chin=6.7 if full else 2.37
    parts=[]
    shoulders=[]
    for p,side in [(left,-1),(right,1)]:
        holding=(arm=="left")== (side==-1)
        ratio=right_ratio if side>0 else 1
        vertical=chin*ratio+side*tilt/2
        group,pt=person(p,field,preview,hair,side,spacing,vertical,full,holding,
                        np.clip(ratio,.9,1.08))
        parts.extend(group)
        shoulders.append(pt)
    if arm=="left":
        parts.extend(embrace(*shoulders,1))
    else:
        parts.extend(embrace(*reversed(shoulders),-1))
    radius=spacing/2+1.74
    parts.extend([loft([(0,1,1,0),(.023,1,1,0),(.043,.988,.988,0),
                       (.129,.988,.988,0),(.147,.978,.978,0),(.154,.958,.958,0),
                       (.19,.951,.951,0),(.232,.925,.925,0)],30,100).scale((radius,1.28,1))])
    model=M.batch_boolean(parts,OpType.Add)
    if model.status()!=Error.NoError or model.is_empty():
        raise ValueError("Could not join this pose.")
    # Discard only sealed internal cavities; reject disconnected outer shells.
    pieces=[m for m in model.decompose() if m.volume()>1e-6]
    if len(pieces)!=1:
        raise ValueError("Unconnected figure. Try a different pose.")
    mesh=pieces[0].to_mesh()
    v=np.array(mesh.vert_properties[:,:3],dtype='f')
    v*=height/v[:,2].max()
    return v,mesh.tri_verts.astype('<i4')
