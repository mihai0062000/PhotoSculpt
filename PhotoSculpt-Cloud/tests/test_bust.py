import unittest
import numpy as np
from bust import build
from solid import binary
from pipeline import Job,render


class GroupTests(unittest.TestCase):
    def setUp(self):
        y,x = np.mgrid[:120,:160]
        mask = ((x-48)**2+(y-50)**2<32**2)|((x-112)**2+(y-48)**2<28**2)
        mask |= (y>64)&(x>16)&(x<144)
        self.raw = mask.astype('f')
        self.surface = (.35+.1*np.sin(x/6)).astype('f')

    def test_closed_group(self):
        v,f,_=build(self.surface,self.raw,110,18,.3,False,marks=[(48,50),(112,48)])
        self.assertAlmostEqual(v[:,2].min(),0)
        self.assertAlmostEqual(v[:,2].max(),110)
        self.assertEqual(len(binary(v,f)),84+50*len(f))
        edges = np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]).astype('int64')
        keys = edges[:,0]*len(v)+edges[:,1]
        self.assertEqual(len(np.unique(keys)),len(keys))
        np.testing.assert_array_equal(np.sort(keys),np.sort(edges[:,1]*len(v)+edges[:,0]))
        self.assertEqual(len(v)-len(keys)//2+len(f),2)

    def test_interior_uses_finished_relief(self):
        # A known 0.1 height change inside one face must be 1.8 mm at 18 mm.
        changed=self.surface.copy()
        changed[44:54,44:54]+=.1
        def depth(field):
            v,_,_=build(field,self.raw,110,18,.3,True)
            n=len(v)//2
            return v[n:,1]-v[:n,1]
        delta=depth(changed)-depth(self.surface)
        self.assertAlmostEqual(float(delta.max()),1.8,places=4)
        self.assertGreater((delta>1.79).sum(),45)

    def test_disconnected_marks_and_manual_mask(self):
        raw=self.raw.copy()
        raw[:,75:85]=0
        with self.assertRaisesRegex(ValueError,'marked face'):
            build(self.surface,raw,110,18,.3,True,marks=[(48,50),(112,48)])
        v,f,_=build(self.surface,raw,110,18,.3,True,outlines=self.raw>0)
        self.assertTrue(len(binary(v,f)))

    def test_global_crop(self):
        state=dict(layers=[(None,self.raw,None)],ratio=.75,tex=None)
        job=Job(action='bust_preview',settings=dict(people=[]))
        base=render(job,state)
        job.crop_box=(0,0,80,120)
        self.assertLess(render(job,state)['width'],base['width'])

    def test_optional_connector_below_faces(self):
        from bust import silhouette
        raw=self.raw.copy()
        raw[:,75:85]=0
        marks=[(48,50),(112,48)]
        mask,_=silhouette(raw,.3,None,marks,86)
        self.assertFalse(mask[:86,80].any())
        self.assertGreater(mask[86:,80].sum(),3)
        self.assertLess(mask[:,80].sum(),10)
        raw[:,60:100]=0
        with self.assertRaisesRegex(ValueError,'short connection'):
            silhouette(raw,.3,None,marks,86)
        with self.assertRaisesRegex(ValueError,'foreground'):
            silhouette(raw,.3,None,[(0,0),marks[0]],86)
