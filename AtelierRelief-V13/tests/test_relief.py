import unittest, numpy as np, struct
from types import SimpleNamespace
from PIL import Image
from engine import compose,crop
from solid import mesh,binary
class Checks(unittest.TestCase):
    def test_faces(self):
        # Four different offsets and scales on the same relief must cancel.
        h,w=51,51
        y,x=np.mgrid[:h,:w]
        depth=(x+2*y).astype('f')
        bg=np.zeros((h,w*4),dtype='f')
        mask=(x-25)**2+(y-25)**2<500
        layers=[((0,0,w*4,h),bg,np.ones_like(bg,bool))]
        for i in range(4):layers.append(((i*w,0,(i+1)*w,h),depth*(i+1)+30*i,mask))
        params=SimpleNamespace(people=[SimpleNamespace(offset=0,gain=.6,anchor=None) for _ in range(4)],level=.55,low=2,high=98,feather=0,keep=False,detail=0)
        z,_=compose(layers,params)
        for block in np.hsplit(z,4):
            self.assertTrue(np.allclose(block,np.hsplit(z,4)[0]))
            self.assertAlmostEqual(float(np.median(block[mask])),.55,places=5)
            self.assertTrue((block[~mask]==0).all())
    def test_solid(self):
        from collections import Counter
        z=np.zeros((40,80),'f');z[0,0]=1
        v,f=mesh(z,79,2,4,1)
        self.assertAlmostEqual(v[:,2].max(),6)
        self.assertTrue(np.allclose(v[v[:,2].argmax()],[0,39.5,6]))
        edges=Counter((a,b) for face in f for a,b in zip(face,np.roll(face,-1)))
        self.assertTrue(all(k==1 and edges[b,a]==1 for (a,b),k in edges.items()))
        self.assertEqual(len(v)-len(edges)//2+len(f),2)
        stl=binary(v,f);self.assertEqual(struct.unpack_from('<I',stl,80)[0]*50+84,len(stl))
    def test_crop(self):
        box,m=crop(Image.new('RGB',(101,101)),[(0,0),(.5,0),(.5,.5),(0,.5)])
        self.assertEqual(box[:2],(0,0));self.assertEqual(m.sum(),51*51)
if __name__=='__main__':unittest.main()
