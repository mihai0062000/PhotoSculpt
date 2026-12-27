"""Offline cross-edition regression test. Run with the Python test dependencies.
No photograph, model, Modal credentials or external network needed.
"""
from pathlib import Path
import base64, hashlib, io, json, subprocess, sys
ROOT=Path(__file__).resolve().parents[1]

def example():
    import numpy as np
    from PIL import Image
    def encode(data):
        f=io.BytesIO()
        Image.fromarray(data).save(f,format="PNG")
        return base64.b64encode(f.getvalue()).decode()
    y,x=np.mgrid[:96,:160]
    depth=2500+190*x+90*y+15000*np.exp(-((x-42)**2+(y-38)**2)/400)+8000*(x>=80)
    rgb=np.stack([x,y,180+45*np.sin(x/4)],axis=2)
    return dict(mode="map",image=encode(depth.astype("uint16")),rgb=encode(rgb.astype("uint8")),
                width=100,base=2,relief=6,pitch=.4,
                contours=[[[0,0],[.5,0],[.5,1],[0,1]],[[.5,0],[1,0],[1,1],[.5,1]]])

def check(side):
    import numpy as np
    from PIL import Image
    if side=="mac":
        sys.path.insert(0,str(ROOT/"PhotoSculpt-Mac/app"))
        from main import Job,run
    else:
        sys.path.insert(0,str(ROOT/"PhotoSculpt-Cloud/backend"))
        from pipeline import Job,calculate,render
    def forbidden(*args):
        raise AssertionError("map requested inference")
    data=example()
    settings=dict(people=[dict(anchor=[.25,.4,.10]),dict(anchor=[.75,.4,.10])],
                  level=.66,contrast=.78,amount=.29,low=2,high=98)
    hashes={}
    for mode,r in [("global",8),("individual",0),("individual",8),("individual",20),("classic",8)]:
        job=Job(action="infer",settings=dict(settings,pipeline=mode,feather=r),**data)
        if side=="mac":
            job.token=run(job)["token"]
            export=lambda:run(job)
        else:
            state=calculate(job,forbidden,forbidden)
            state["token"]="test"
            export=lambda:render(job,state)
        for action in ("png","stl"):
            job.action=action
            output=export().body
            if action=="png":
                assert output[24]==16 and Image.open(io.BytesIO(output)).size==(160,96)
            else:
                assert len(output)==84+50*int.from_bytes(output[80:84],"little")
            hashes[f"{mode}-{r}-{action}"]=hashlib.sha256(output).hexdigest()
            job.crop_box=(8,12,152,84)
            cropped=export().body
            if action=="png":
                original=np.asarray(Image.open(io.BytesIO(output)))
                trimmed=np.asarray(Image.open(io.BytesIO(cropped)))
                assert cropped[24]==16 and np.array_equal(trimmed,original[12:84,8:152])
            else:
                triangles=np.frombuffer(cropped,offset=84,dtype=[("normal","<f4",3),("xyz","<f4",(3,3)),("attr","<u2")])["xyz"]
                assert np.allclose(triangles.max(axis=(0,1))[:2],(100,50))
                assert np.allclose(triangles.min(axis=(0,1)),(0,0,0))
            hashes[f"{mode}-{r}-{action}-crop"]=hashlib.sha256(cropped).hexdigest()
            job.crop_box=None
            assert export().body==output
    assert len({hashes[f"individual-{i}-png"] for i in (0,8,20)})==3
    return hashes

if __name__=="__main__":
    if len(sys.argv)>1:
        print(json.dumps(check(sys.argv[1])))
    else:
        def collect(side):
            return json.loads(subprocess.check_output([sys.executable,__file__,side],cwd=ROOT))
        left,right=collect("mac"),collect("cloud")
        if left!=right: raise SystemExit("Differences between local and cloud: "+str([k for k in left if left[k]!=right.get(k)]))
        print("OK · 5 settings × 2 exports × full and cropped matched on synthetic data")
        print(json.dumps(left,indent=2))
