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

    def test_face_projection_after_crop(self):
        # Elliptical test landmarks exercise the real fit without private data.
        rng = np.random.default_rng(42)
        xy = rng.uniform(-1,1,(468,2))
        xy /= np.maximum(1,np.linalg.norm(xy,axis=1,keepdims=True))
        xy[[1,234,454,10,152]] = [[0,0],[-1,0],[1,0],[0,-1],[0,1]]
        points = np.c_[xy*[23,26]+[63,55],np.sum(xy**2,axis=1)*22]
        self.state['portraits'] = [(points,np.zeros(468))]
        self.job.anatomy = 0
        original = self.export('sculpture')
        reference = self.export('stl')
        self.job.anatomy = 1
        deep = self.export('sculpture')
        np.testing.assert_array_equal(reference,self.export('stl'))
        self.assertEqual(original.shape,deep.shape)
        np.testing.assert_array_equal(original[:,:,2].min(),deep[:,:,2].min())
        np.testing.assert_array_equal(original[:,:,2].max(),deep[:,:,2].max())
        def nose(a):
            vertices = a.reshape(-1,3)
            center = np.array([63-10,110-55])*55/142
            near = np.linalg.norm(vertices[:,[0,2]]-center,axis=1)<1.
            return -vertices[near,1].min()
        self.assertGreater(nose(deep)-nose(original),3)
        self.job.anatomy=.5
        self.assertAlmostEqual(nose(self.export('sculpture')),(nose(original)+nose(deep))/2,delta=.25)
        self.job.anatomy=0
        np.testing.assert_array_equal(original,self.export('sculpture'))
        edges = [(u.tobytes(),v.tobytes()) for tri in deep for u,v in zip(tri,tri[[1,2,0]])]
        self.assertEqual(len(edges),len(set(edges)))
        self.assertEqual(set(edges),{(v,u) for u,v in edges})

    def test_partial_hand_and_disconnected_patch(self):
        from details import hand_volume,local_detail
        image=np.full((120,160,3),[28,35,70],dtype='f')
        image[40:68,90:]=[178,128,100]
        image[40:68,55:75]=[178,128,100]
        marks=[(105,56)]
        lift=hand_volume(image,marks,120,.2)
        self.assertGreater(lift[55,105],2)
        self.assertLess(lift[41,105],lift[55,105])
        self.assertEqual(lift[55,65],0)
        np.testing.assert_array_equal(lift,hand_volume(image,marks*2,120,.2))
        self.assertFalse(hand_volume(image,[],120,.2).any())
        self.assertLess(abs(local_detail(image[:30],120)).max(),1e-4)

    def test_shadow_weight_across_sizes_and_directions(self):
        from details import shadow_weight
        for n in (80,160,320):
            y,x=np.mgrid[:n,:n]
            for distance in (x-n/2,y-n/2,(x+y-n)*.7):
                rgb=np.where(distance[...,None]>0,180.,85.)*np.array([1,.8,.65])
                w=shadow_weight(rgb,n*.7)
                self.assertLess(float(w[abs(distance)<.01*n].mean()),.45)
                self.assertGreater(float(w[abs(distance)>.24*n].mean()),.99)
                self.assertTrue(np.isfinite(w).all())
            # A thin dark ridge has gradients with opposite signs.
            line=np.where(abs(x-n//2)[...,None]<=1,85.,180.)*np.array([1,.8,.65])
            self.assertGreater(shadow_weight(line,n)[n//2,n//2],.55)

    def test_torso_follows_offset_shoulders(self):
        from torso import fit,torso_axis
        y,x = np.mgrid[:120,:160].astype('f')
        mask = (x>30)&(x<106)&(y>40)
        center,_ = torso_axis(mask,x[0],y[:,0],84,44,32,[84])
        self.assertLess(center,75)
        front,back=fit(x,y,mask,[(84,14,44,32)],np.zeros_like(x),1)
        for side in (front,back):
            self.assertTrue(np.isfinite(side).all())
            self.assertGreater(side[90,68],side[90,32])
            self.assertGreater(side[45:90,80].min(),4)

    def test_jaw_recess_follows_tilt_and_preserves_expression(self):
        from torso import under_jaw
        y,x = np.mgrid[:120,:120].astype('f')
        p = np.full((478,3),60.)
        p[[234,454],:2] = [[20,40],[100,40]]
        jaw = [172,136,150,149,176,148,152,377,400,378,379,365,397]
        u = np.linspace(-30,30,len(jaw))
        p[jaw,:2] = np.c_[60+u,60-u**2/75]
        lift = np.full_like(x,20.)
        def apply(points,mask):
            return under_jaw(x,y,[(points,None)]*2,(0,0),(1,1),lift,mask)
        clear = np.zeros_like(x)
        result = apply(p,clear)
        self.assertLess(result[68,60],9)
        self.assertGreater(result[68,60],result[68,51])
        np.testing.assert_array_equal(result[:43],lift[:43])
        np.testing.assert_array_equal(result[90:],lift[90:])
        np.testing.assert_array_equal(apply(p,clear+1),lift)
        tilted = p.copy()
        tilted[:,:2] = (p[:,:2]-60) @ [[.8,.6],[-.6,.8]] + 60
        self.assertAlmostEqual(apply(tilted,clear)[68,54],result[70,60],places=4)
        p[150] = p[172]
        np.testing.assert_array_equal(apply(p,clear),lift)

    def test_existing_jaw_depth_reduces_additional_carving(self):
        from torso import under_jaw
        y,x = np.mgrid[:120,:120].astype('f')
        p = np.full((478,3),60.)
        p[[234,454],:2] = [[20,40],[100,40]]
        jaw = [172,136,150,149,176,148,152,377,400,378,379,365,397]
        p[jaw,0] = np.linspace(30,90,len(jaw))
        lift = np.full_like(x,20.)
        def fit(surface,reverse=False):
            rows = slice(None,None,-1 if reverse else 1)
            return under_jaw(x[rows],y[rows],[(p,None)],(0,0),(1,1),
                             lift[rows],np.zeros_like(x),surface[rows])[rows]
        relief = np.where(y<60,40.,20.).astype('f')
        self.assertGreater(fit(relief)[70,60],fit(lift)[70,60]+6)
        np.testing.assert_allclose(fit(relief),fit(relief,True),atol=1e-5)
        self.assertGreaterEqual(fit(relief).min(),0)

    def test_solid_heads_undercut_and_flat_cut(self):
        from figures import solid
        from head_volume import assemble
        points = np.full((468,2),50.)
        points[[234,454,10,152,1]] = [[32,40],[68,40],[50,22],[50,64],[50,46]]
        self.job.solid_heads = True
        self.job.action = 'sculpture_preview'
        d = np.full((101,101),4.,dtype='f')
        v,f = assemble(d,d,np.ones((100,100),bool),[(points,None)],
                       (0,0),(1,1),100,100,self.job)
        model = solid(v,f)
        self.assertEqual(len(model.decompose()),1)
        self.assertEqual(v[:,2].min(),0)
        self.assertLessEqual(v[:,2].max(),100)
        # A horizontal section through the chin meets two separate contours:
        # front of jaw and recessed neck. A height field cannot do this.
        self.assertGreaterEqual(model.slice(36.45).num_contour(),2)
        self.job.anatomy = 0
        reference = self.export('sculpture')
        self.job.solid_heads = False
        np.testing.assert_array_equal(reference,self.export('sculpture'))
