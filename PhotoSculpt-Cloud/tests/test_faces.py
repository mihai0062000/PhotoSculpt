import unittest
import numpy as np
from faces import aligned_delta, surface, apply_faces
from pipeline import Job
from pydantic import ValidationError


class FaceTests(unittest.TestCase):
    def test_alignment_and_controls(self):
        p = np.random.default_rng(42).uniform(20,80,(468,3))
        p[:,2] = .003*((p[:,0]-50)**2+(p[:,1]-50)**2)-5
        p[234],p[454] = [20,50,0],[80,50,0]
        rot = np.array([[.8,0,.6],[0,1,0],[-.6,0,.8]])
        q = p @ rot * 2 + 17
        np.testing.assert_allclose(aligned_delta(p,q)[0],0,atol=1e-10)
        q[:100,2] -= 2
        fields = [surface(p,[aligned_delta(p,q)],(100,100))]
        z = np.full((100,100),.45,'f')
        np.testing.assert_array_equal(apply_faces(z,fields,0,1),z)
        single = apply_faces(z,fields,.8,0)
        multi = apply_faces(z,fields,.8,1)
        self.assertTrue(np.any(single!=multi))
        self.assertTrue(np.isfinite(multi).all())
        self.assertTrue((multi[:10]==z[:10]).all())

    def test_subject_limits(self):
        subject = dict(mark=[.2,.3],refs=[dict(image='abc')])
        def infer(people):
            return Job(action='infer',settings=dict(people=[]),subjects=people)
        self.assertEqual(len(infer([subject]).subjects),1)
        for data in [[subject]*5,[dict(subject,refs=[])],[dict(subject,mark=[2,0])],
                     [dict(subject,refs=subject['refs']*7)]]:
            with self.assertRaises(ValidationError):
                infer(data)

    def test_strong_relief_retains_headroom(self):
        z = np.full((2,3),.54,'f')
        lift = np.array([[0,.1,.2],[.25,.3,.35]],'f')
        result = apply_faces(z,[(0,0,lift,np.zeros_like(z))],2,0)
        self.assertTrue(np.all(np.diff(result.ravel())>0))
        self.assertLess(result.max(),1)
        self.assertAlmostEqual(result[0,1],.74)

    def test_signed_map(self):
        from pipeline import reference_overlay
        a = np.asarray(reference_overlay(np.array([[-1,-.1,0,.1,.5,1]])))[0]
        self.assertEqual(a[2,3],0)
        self.assertGreater(a[0,2],a[0,0])
        self.assertGreater(a[5,0],a[5,2])
        self.assertEqual(a[1,3],a[3,3])
        self.assertEqual(a[4,3],a[5,3])
