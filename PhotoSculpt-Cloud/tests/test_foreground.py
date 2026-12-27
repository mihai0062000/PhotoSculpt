import unittest
from types import SimpleNamespace
import numpy as np
from scene import scene

class Foreground(unittest.TestCase):
    def test_optional_global_gate(self):
        y,x=np.mgrid[:80,:180]
        bg=x.astype("f")
        layers=[((0,0,180,80),bg,np.ones_like(bg,bool))]
        cfg=SimpleNamespace(pipeline="global",people=[],cut=.55,foreground=False)
        full=scene(layers,cfg)[0]
        self.assertGreater(full[40,50],full[40,15])
        cfg.cut=.95
        np.testing.assert_array_equal(full,scene(layers,cfg)[0])
        cfg.foreground=True
        filtered=scene(layers,cfg)[0]
        self.assertEqual(filtered[40,50],0)
        cfg.pipeline="individual"
        cfg.foreground=False
        cfg.feather=0
        np.testing.assert_array_equal(filtered,scene(layers,cfg)[0])
