"""Geometry and API regressions with artificial faces, no photos or model files."""
import unittest
import base64

import numpy as np
from pydantic import ValidationError

from figures import build, head
from pipeline import Job, render
from solid import binary


def pair():
    faces=[]
    y,x=np.mgrid[-1:1:26j,-1:1:18j]
    for center in (81,211):
        p=np.column_stack((center+50*x.ravel(),96+58*y.ravel(),16*(x*x+y*y).ravel()))
        p[[234,454,10,152,1,168]]=[
            [center-50,96,26],[center+50,96,26],[center,38,0],
            [center,154,3],[center,105,-15],[center,83,-4]]
        faces.append((p,np.zeros(len(p))))
    return faces


class FigureTests(unittest.TestCase):
    def setUp(self):
        self.pair=pair()
        self.field=np.full((196,300),.55,'f')

    def test_face_surface_responds_to_relief(self):
        p=self.pair[0][0]
        before=head(p,self.field,True,False,-1).bounding_box()
        self.field[94:116,72:90]+=.28
        after=head(p,self.field,True,False,-1).bounding_box()
        self.assertLess(after[1],before[1]-.02)
        np.testing.assert_allclose(np.delete(after,1),np.delete(before,1),atol=1e-5)

    def test_closed_pair_and_base(self):
        for full,arm,ratio in [(True,'left',.84),(False,'right',1)]:
            with self.subTest(full=full):
                v,f=build(self.pair,self.field,160,True,full,full,arm,ratio)
                self.assertAlmostEqual(float(np.min(v[:,2])),0,places=4)
                self.assertAlmostEqual(float(np.max(v[:,2])),160,places=3)
                self.assertGreater(np.ptp(v[:,1]),30)
                self.assertEqual(len(binary(v,f)),84+50*len(f))
                edges=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]).astype('int64')
                keys=edges[:,0]*len(v)+edges[:,1]
                self.assertEqual(len(np.unique(keys)),len(keys))
                np.testing.assert_array_equal(np.sort(keys),np.sort(edges[:,1]*len(v)+edges[:,0]))
                if full:
                    # Four separate trouser legs cross a plane above the shoes.
                    xs=np.sort(v[(v[:,2]>18)&(v[:,2]<26),0])
                    self.assertGreaterEqual((np.diff(xs)>1.0).sum(),3)

    def test_api_does_not_change_other_exports(self):
        s=dict(portraits=self.pair,layers=[(None,self.field,None)],tex=None,ratio=196/300)
        j=Job(action='png',settings=dict(people=[]))
        original=render(j,s).body
        j.action='figures_preview'
        result=render(j,s)
        self.assertGreater(len(base64.b64decode(result['vertices'])),1000)
        j.action='png'
        self.assertEqual(render(j,s).body,original)
        j.action='figures'
        s['portraits']=[]
        with self.assertRaisesRegex(ValueError,'two people'):
            render(j,s)
        with self.assertRaises(ValidationError):
            Job(action='figures',settings=dict(people=[]),figure_ratio=0)
