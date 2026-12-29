"""Small deterministic scene that exercises the public render path without weights."""
import base64
import io
import unittest

import numpy as np
from PIL import Image

from pipeline import Job, render


def fixture():
    y,x=np.mgrid[:96,:128]
    mask=(y>15)&(x>8)&(x<120)
    raw=(mask*(4+.5*np.cos(x/7)+.4*np.sin(y/11))+.001*x).astype('f')
    tex=(.4*np.sin(x/3)*np.cos(y/7)).astype('f')
    layers=[((0,0,128,96),raw,np.ones_like(mask))]
    for m in (mask&(x<64),mask&(x>=64)):
        layers.append(((0,0,128,96),raw,m))
    lift=(.18*np.exp(-((x-42)**2+(y-50)**2)/220)).astype('f')
    return dict(token='fixture',info='CPU',ratio=.75,tex=tex,layers=layers,
                faces=[(0,0,lift,.12*lift)],face_notes=['1/1 used'])


def png(job,state):
    job.action='png'
    data=render(job,state).body
    assert data[24]==16
    return np.asarray(Image.open(io.BytesIO(data)))


class Regression(unittest.TestCase):
    def setUp(self):
        self.job=Job(action='preview',settings=dict(people=[{},{}],amount=.29),relief=18)
        self.state=fixture()

    def test_numeric_baseline(self):
        j,s=self.job,self.state
        for mode,expected in BASELINES.items():
            with self.subTest(mode=mode):
                s=fixture()
                j.settings.pipeline='global' if mode=='multi' else mode
                if mode!='multi':
                    s['faces']=[]
                z=png(j,s)
                actual=z[np.ix_([24,50,73],[24,42,63,64,92])].ravel()
                np.testing.assert_allclose(actual,expected,rtol=0,atol=3)

    def test_session_is_reusable(self):
        j,s=self.job,self.state
        original=png(j,s)
        j.settings.influence=0
        self.assertFalse(np.array_equal(original,png(j,s)))
        j.action='preview'
        r=render(j,s)
        self.assertFalse(Image.open(io.BytesIO(base64.b64decode(r['overlay']))).getchannel('A').getbbox())
        j.settings.influence=.75
        j.crop_box=(15,20,115,90)
        np.testing.assert_array_equal(png(j,s),original[20:90,15:115])
        j.action='bust_preview'
        preview=render(j,s)
        self.assertGreater(preview['width'],0)
        j.action='bust'
        data=render(j,s).body
        tris=np.frombuffer(data,offset=84,dtype=[('n','<3f4'),('v','<9f4'),('a','<u2')])
        self.assertEqual(len(tris),int.from_bytes(data[80:84],'little'))
        self.assertEqual(tris['v'][:,2::3].max(),110)
        j.crop_box=None
        np.testing.assert_array_equal(png(j,s),original)


# Sampled before the full sculpture change (PR 12).
BASELINES={
    'multi': [33406, 38939, 33730, 33683, 38834, 28455, 50760, 26946, 26378, 33978, 29991, 38804, 27491, 27359, 37676],
    'global': [33236, 38195, 33629, 33601, 38834, 24770, 34688, 24781, 24597, 33977, 29658, 37353, 27296, 27198, 37676],
    'individual': [33229, 39856, 32869, 32514, 39247, 26728, 37417, 27863, 27262, 36239, 30611, 42605, 31559, 31140, 44292],
    'classic': [31783, 54482, 5971, 6059, 54744, 16914, 38391, 5471, 5551, 37653, 27565, 50264, 1840, 1821, 50264],
}
