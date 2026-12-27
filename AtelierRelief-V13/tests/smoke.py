"""One real inference against a deployed API, on a synthetic 4:3 image."""
import base64, json, struct, sys, time, zlib
from urllib.request import Request,urlopen
from urllib.error import HTTPError

def synthetic():
    def chunk(name,data):
        return struct.pack(">I",len(data))+name+data+struct.pack(">I",zlib.crc32(name+data))
    header=struct.pack(">IIBBBBB",320,240,8,2,0,0,0)
    rows=bytearray()
    for y in range(240):
        rows.append(0)
        for x in range(320):
            v=int(max(0,81**2-(x-160)**2-(y-120)**2)**.5*2)
            rows.extend([v+20,v+45,v+65])
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",header)+chunk(b"IDAT",zlib.compress(rows))+chunk(b"IEND",b"")

def smoke(post):
    settings={"people":[],"pipeline":"global","amount":.29}
    token=json.loads(post(dict(action="infer",mode="photo",network="base",resolution=518,
        image=base64.b64encode(synthetic()).decode(),settings=settings)))["token"]
    def ask(action):
        return post(dict(action=action,token=token,settings=settings,width=40,pitch=.4))
    start=time.monotonic()
    while time.monotonic()-start<1000:
        state=json.loads(ask("status"))
        print(state.get("label",state["status"]),flush=True)
        if state["status"]=="failed": raise RuntimeError(state["detail"])
        if state["status"]=="ready":break
        time.sleep(3)
    else: raise TimeoutError("Calculation timed out.")
    preview=json.loads(ask("preview"))
    assert preview["shape"]==[240,320] and "Base" in preview["info"]
    png=ask("png")
    assert png[:4]==b"\x89PNG" and png[24]==16
    stl=ask("stl")
    assert len(stl)==84+50*struct.unpack_from("<I",stl,80)[0] and len(stl)>84
    print(preview["info"],"· preview, 16-bit PNG and STL OK")

if __name__=="__main__":
    api,origin=sys.argv[1:]
    def post(data):
        req=Request(api+"/api",data=json.dumps(data).encode(),headers={"Origin":origin,
             "X-Relief":"1","Content-Type":"application/json"})
        try:
            with urlopen(req,timeout=160) as result: return result.read()
        except HTTPError as exc:
            raise RuntimeError(f"HTTP {exc.code} · {exc.read(300).decode(errors='replace')}") from None
    smoke(post)
