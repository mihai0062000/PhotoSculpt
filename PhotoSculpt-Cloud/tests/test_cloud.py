import base64, io, unittest, copy
from fastapi.testclient import TestClient
import numpy as np
from PIL import Image
from main import build_api, process, cleanup

class Store(dict):
    def put(self,key,data,skip_if_exists=False):
        if skip_if_exists and key in self: return False
        self[key]=copy.deepcopy(data)
        return True
    def get(self,key,default=None):
        return copy.deepcopy(super().get(key,default))

class Cloud(unittest.TestCase):
    def setUp(self):
        self.now=200000
        self.jobs=[]
        self.gpu=[]
        self.store=Store()
        self.origin="https://test.vercel.app"
        self.client=TestClient(build_api(self.origin,self.store,lambda *a:self.jobs.append(a),2,lambda:self.now),
            headers={"Origin":self.origin,"X-Relief":"1"})
        data=io.BytesIO()
        Image.linear_gradient("L").resize((96,64)).save(data,format="PNG")
        self.base=dict(action="infer",mode="photo",network="base",resolution=518,
                       settings={"people":[]},image=base64.b64encode(data.getvalue()).decode())
    def fake(self,name,xs):
        self.gpu.append((name,len(xs)))
        for x in xs:
            assert x.shape[1]==3 and x.shape[-1]%14==0
            yield x[0,0]
    def request(self,action,token,**kw):
        return self.client.post("/api",json=dict(settings={"people":[]},action=action,token=token,width=40,**kw))
    def start(self,data):
        r=self.client.post("/api",json=data)
        self.assertEqual(r.status_code,200,r.text)
        token=r.json()["token"]
        self.assertEqual(self.request("status",token).json()["status"],"queued")
        process(*self.jobs.pop(),self.store,self.fake)
        self.assertEqual(self.request("status",token).json()["status"],"ready")
        return token
    def test_isolation(self):
        a=self.start(self.base)
        b=self.start(dict(self.base,mode="map"))
        self.assertNotEqual(a,b)
        self.assertIn("Base",self.request("preview",a).json()["info"])
        self.assertIn("PNG",self.request("preview",b).json()["info"])
        self.assertEqual(self.request("png",a).content[:4],b"\x89PNG")
        self.assertTrue(self.request("stl",a).content.startswith(b"PhotoSculpt"))
        self.assertEqual(self.gpu,[("base",1)])
        self.assertEqual(self.client.post("/api",json=self.base).status_code,429)
        self.assertEqual(self.request("preview",a[:-2]+"XX" if not a.endswith("XX") else a[:-2]+"YY").status_code,410)
        self.now+=1800
        self.assertEqual(self.request("preview",a).status_code,410)
        cleanup(self.store,self.now)
        self.assertTrue(all(k[1]=="quota" for k in self.store))
    def test_people(self):
        data=dict(self.base,network="small",settings={"people":[{},{}],"pipeline":"individual"},
                  contours=[[[0,0],[.5,0],[.5,1],[0,1]],[[.5,0],[1,0],[1,1],[.5,1]]])
        token=self.start(data)
        for radius in (0,8,20):
            data["settings"]["feather"]=radius
            r=self.client.post("/api",json=dict(action="preview",settings=data["settings"],token=token))
            self.assertEqual(r.json()["shape"],[64,96])
        self.assertEqual(self.gpu,[("small",3)])
    def test_crop_reuses_full_session(self):
        token=self.start(self.base)
        box=[7,10,87,50]
        result=self.request("preview",token,crop_box=box).json()
        self.assertEqual(result["shape"],[40,80])
        self.assertEqual(result["full_shape"],[64,96])
        self.assertTrue(result["full_lit"])
        for bad in ([-1,0,96,64],[0,0,96,65],[1,1,2,4],[90,0,20,50]):
            self.assertEqual(self.request("png",token,crop_box=bad).status_code,400)
        self.assertEqual(self.request("preview",token).json()["shape"],[64,96])
        self.assertEqual(self.gpu,[("base",1)])

    def test_cors(self):
        r=self.client.options("/api",headers={"Access-Control-Request-Method":"POST","Access-Control-Request-Headers":"x-relief,content-type"})
        self.assertEqual(r.headers["access-control-allow-origin"],self.origin)
        self.assertEqual(self.client.post("/api",json=self.base,headers={"Origin":"https://other.invalid"}).status_code,403)
        self.assertEqual(self.client.post("/api",json=dict(self.base,network="other")).status_code,400)
    def test_smoke_script(self):
        from smoke import smoke
        def post(data):
            r=self.client.post("/api",json=data)
            self.assertEqual(r.status_code,200)
            if self.jobs: process(*self.jobs.pop(),self.store,self.fake)
            return r.content
        smoke(post)
        self.assertEqual(self.gpu,[("base",1)])
