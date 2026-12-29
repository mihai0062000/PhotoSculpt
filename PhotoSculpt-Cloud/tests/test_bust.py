import unittest
import numpy as np
from bust import build,face_frame
from solid import binary
from pipeline import Job,render


class PortraitTests(unittest.TestCase):
    def setUp(self):
        y,x = np.mgrid[-1:1:26j,-1:1:18j]
        p = np.column_stack((100+80*x.ravel(),100+95*y.ravel(),30*(x*x+y*y).ravel()))
        p[[234,454,10,152]] = [[20,100,30],[180,100,30],[100,5,30],[100,195,30]]
        self.record = p,np.sin(x.ravel())*.025

    def test_closed_and_upright(self):
        v,f = build(self.record,None,.75,0,110,True,hair=True)
        self.assertAlmostEqual(v[:,2].min(),0)
        self.assertAlmostEqual(v[:,2].max(),110)
        self.assertEqual(len(binary(v,f)),84+50*len(f))
        edges = np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]).astype('int64')
        keys = edges[:,0]*len(v)+edges[:,1]
        self.assertEqual(len(np.unique(keys)),len(keys))
        np.testing.assert_array_equal(np.sort(keys),np.sort(edges[:,1]*len(v)+edges[:,0]))
        v0,_ = build(self.record,None,0,0,110,True,hair=True)
        self.assertGreater(np.max(abs(v-v0)),.1)

    def test_missing_and_invalid(self):
        with self.assertRaises(ValueError):
            render(Job(action="bust",settings=dict(people=[])),{})
        with self.assertRaises(ValueError):
            face_frame(np.zeros((468,3)))
