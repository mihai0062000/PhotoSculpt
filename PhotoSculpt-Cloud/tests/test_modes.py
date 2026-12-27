import unittest
from types import SimpleNamespace as S
import numpy as np
from scene import scene

class Contours(unittest.TestCase):
    def test_exact(self):
        y,x=np.mgrid[:80,:80]
        m=(x-40)**2+(y-40)**2<32**2
        bg=(x+y).astype("f")
        box=(0,0,80,80)
        p=S(people=[S(anchor=None,offset=0,gain=.6)],level=.6,feather=60,cut=.22,contrast=.78,pipeline="exact")
        layers=[(box,bg,np.ones_like(m))]
        baseline=scene(layers,p)[0]
        z=scene(layers+[(box,bg,m)],p)[0]
        other=scene([(box,200-bg,m),(box,np.where(m,bg,1000),m)],p)[0]
        np.testing.assert_array_equal(z[m],other[m])
        np.testing.assert_array_equal(z[~m],baseline[~m])
        p.pipeline='individual'
        p.feather=0
        cache={}
        result=scene(layers+[(box,bg,m)],p,cache)[0]
        np.testing.assert_array_equal(result,z)
        from scipy.ndimage import distance_transform_edt
        for radius in (1,8,20,60,100):
            p.feather=radius
            partial=scene(layers+[(box,bg,m)],p,cache)[0]
            np.testing.assert_array_equal(partial[~m],baseline[~m])
            inside=distance_transform_edt(m)-0.5>=radius
            np.testing.assert_array_equal(partial[inside],z[inside])
            self.assertTrue(np.all(partial>=np.minimum(z,baseline)-1e-6))
            self.assertTrue(np.all(partial<=np.maximum(z,baseline)+1e-6))
        self.assertEqual(len(cache),1)

    def test_adjacent(self):
        from scene import join_neighbors
        ids=np.zeros((36,100),np.uint8)
        ids[2:-2,4:50]=1
        ids[2:-2,50:-4]=2
        z=np.select([ids==1,ids==2],[.4,.8],0).astype('f')
        for r in (0,1,8,20):
            a=join_neighbors(z.copy(),ids,r)
            b=join_neighbors(np.where(ids,z,1.),ids,r)
            np.testing.assert_array_equal(a[ids>0],b[ids>0])
            np.testing.assert_array_equal(a[ids==0],z[ids==0])
            np.testing.assert_array_equal(a[:,:50-r],z[:,:50-r])
            np.testing.assert_array_equal(a[:,50+r:],z[:,50+r:])
            line=a[18,4:-4]
            self.assertTrue(np.all(np.diff(line)>=0))
            if r: self.assertTrue(.4<a[18,49]<a[18,50]<.8)
        ids[:,50]=0
        np.testing.assert_array_equal(join_neighbors(z.copy(),ids,8),z)

    def test_overlap(self):
        y,x=np.mgrid[:48,:80]
        box=(0,0,80,48)
        masks=[x<46,x>=40]
        p=S(people=[S(anchor=None,offset=k,gain=.6) for k in (-.2,.2)],level=.5,feather=8,cut=.22,contrast=.78,pipeline='individual')
        layers=[(box,x.astype('f'),x>=0)]+[(box,np.ones(x.shape,'f'),m) for m in masks]
        z=scene(layers,p)[0]
        self.assertTrue(.3<z[20,39]<.5<z[20,40]<.7)
        p.feather=0
        np.testing.assert_allclose(scene(layers,p)[0],np.where(x<40,.3,.7))
