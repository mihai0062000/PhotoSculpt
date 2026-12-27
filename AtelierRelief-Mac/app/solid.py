"""Binary STL of a continuous height field, CCW outside, millimetres."""
import numpy as np
from PIL import Image
import struct

def grid(width,height,pitch):
    def shape(p):
        return max(3,int(np.ceil(width/p))+1),max(3,int(np.ceil(height/p))+1)
    nx,ny=shape(pitch)
    if nx*ny<=1600000:
        return nx,ny
    lo,hi=pitch,max(width,height)
    for _ in range(48):
        mid=(lo+hi)/2
        a,b=shape(mid)
        if a*b>1600000: lo=mid
        else: hi=mid
    return shape(hi)

def mesh(z,width,base,relief,pitch,ratio=None):
    h,w=z.shape
    height=width*(h/w if ratio is None else ratio)
    nx,ny=grid(width,height,pitch)
    if nx*ny>1600000 or min(nx,ny)<3:raise ValueError('Grid too large or narrow. Adjust XY pitch or width.')
    top=np.asarray(Image.fromarray(z.astype('f')).resize((nx,ny),Image.Resampling.BILINEAR))[::-1]
    if not np.isfinite(top).all() or top.min()<0 or top.max()>1:raise ValueError('Invalid depth map.')
    x,y=np.meshgrid(np.linspace(0,width,nx),np.linspace(0,height,ny))
    v=np.stack((x,y,base+relief*top),axis=-1).reshape(-1,3).astype('<f4')
    ids=np.arange(nx*ny,dtype=np.int32).reshape(ny,nx)
    i=ids[:-1,:-1].ravel()
    top1=np.column_stack((i,i+1,i+nx+1))
    top2=np.column_stack((i,i+nx+1,i+nx))
    a=np.concatenate((ids[0,:-1],ids[:-1,-1],ids[-1,:0:-1],ids[:0:-1,0]))
    b=np.roll(a,-1)
    bot=v[a].copy();bot[:,2]=0
    c=np.arange(len(a),dtype=np.int32)+len(v);d=np.roll(c,-1)
    center=np.full_like(c,len(v)+len(c))
    vertices=np.vstack((v,bot,np.array([[width/2,height/2,0]],'f')))
    faces=np.vstack((top1,top2,np.column_stack((a,c,d)),np.column_stack((a,d,b)),np.column_stack((center,d,c))))
    return vertices,faces

def binary(v,f):
    out=bytearray(b'Atelier Relief | mm'.ljust(80,b' ')+struct.pack('<I',len(f)))
    volume=0.
    for i in range(0,len(f),50000):
        tri=v[f[i:i+50000]]
        rec=np.zeros(len(tri),dtype=[('n','<3f4'),('v','<9f4'),('a','<u2')])
        n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        norm=np.linalg.norm(n,axis=1)
        if np.any(norm<=0): raise ValueError('Degenerate triangle.')
        volume+=np.sum(n*tri[:,0],dtype=np.float64)/6
        rec['n']=n/norm[:,None];rec['v']=tri.reshape(-1,9)
        out.extend(rec.tobytes())
    if not np.isfinite(volume) or volume<=0:raise ValueError('Invalid volume.')
    return bytes(out)
