"""Regression against actual serialized relief geometry after crop and processing."""
import unittest
import numpy as np
from pipeline import Job, render


def triangles(blob):
    rec = np.frombuffer(blob, offset=84, dtype=[('normal','<3f4'),('tri','<9f4'),('attr','<u2')])
    return rec['tri'].reshape(-1,3,3)


class PhotoSculpture(unittest.TestCase):
    def setUp(self):
        y,x = np.mgrid[:120,:160]
        mask = ((x-63)**2+(y-55)**2<32**2)|((y>=65)&(x>16)&(x<144))
        raw = mask*(.7+.17*np.sin(x/6)+.08*np.cos(y/4))
        self.state = dict(layers=[(None,raw.astype('f'),None)],ratio=.75,tex=None)
        self.job = Job(action='sculpture',width=55,pitch=.5,base=3,relief=17,
                       crop_box=(10,8,152,110),settings=dict(people=[]))

    def export(self,action):
        self.job.action = action
        return triangles(render(self.job,self.state).body)

    def test_exact_front_and_bottom(self):
        a = self.export('sculpture')
        reference = self.export('stl')
        def projected(t):
            u,v = t[:,1]-t[:,0],t[:,2]-t[:,0]
            return np.cross(u,v)[:,2]>0
        upright = a[:,:,[0,2,1]].copy()
        upright[:,:,2]*=-1
        front = upright[projected(upright)]
        expected = reference[projected(reference)]
        self.assertGreater(len(front),len(expected)*.3)
        self.assertLess(len(front),len(expected))
        lookup = {t.tobytes() for t in expected}
        self.assertTrue(all(t.tobytes() in lookup for t in front))
        self.assertEqual(a[:,:,2].min(),0)
        np.testing.assert_array_equal(a[:,:,[0,2]].min((0,1)),front[:,:,:2].min((0,1)))
        np.testing.assert_array_equal(a[:,:,[0,2]].max((0,1)),front[:,:,:2].max((0,1)))
        self.job.rear_scale=.5
        b = self.export('sculpture')
        np.testing.assert_array_equal(a[:len(front)],b[:len(front)])
        self.assertGreater(a[:,:,1].max(),b[:,:,1].max())

    def test_closed(self):
        a = self.export('sculpture')
        edges = [(u.tobytes(),v.tobytes()) for tri in a for u,v in zip(tri,tri[[1,2,0]])]
        self.assertEqual(len(edges),len(set(edges)))
        self.assertEqual(set(edges),{(v,u) for u,v in edges})
