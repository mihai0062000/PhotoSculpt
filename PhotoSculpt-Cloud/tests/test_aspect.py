import unittest
import numpy as np
from solid import mesh,grid,binary
from model import active_size,input_size
from scene import illuminate

class Ratios(unittest.TestCase):
    def test_scaling(self):
        for w,h in [(1,1),(3,2),(4,3),(16,9),(9,16),(237,501),(51,1),(1,5000)]:
            for r in (518,770,1036):
                a,b=active_size(w,h,r)
                W,H=input_size(w,h,r)
                self.assertTrue(a<=W<=2044 and b<=H<=2044)
                self.assertEqual((W%14,H%14),(0,0))
                self.assertLessEqual(abs(a*h-b*w),max(h,w))
    def test_ratio(self):
        for ratio in [1,4/3,9/16,12,1/1000]:
            z=np.zeros((1,25),'f')
            self.assertEqual(illuminate(z,100,6).shape,z.shape)
            v,f=mesh(z,10,2,6,.5,ratio)
            self.assertTrue(np.allclose(v.max(0),[10,10*ratio,2]))
            binary(v,f)
            nx,ny=grid(500,500*ratio,.08)
            self.assertLessEqual(nx*ny,1600000)
