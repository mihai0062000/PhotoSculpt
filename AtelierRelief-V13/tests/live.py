"""Public health and CORS check. Sends no photos and starts no GPU."""
import json,sys,time
from urllib.request import Request,urlopen
api,origin=sys.argv[1:]
for i in range(6):
    try:
        with urlopen(api+"/health",timeout=30) as resp:
            if json.load(resp)!={"version":13,"origin":origin}:
                raise RuntimeError("Vercel domain does not match the Modal configuration.")
        headers={"Origin":origin,"Access-Control-Request-Method":"POST",
                 "Access-Control-Request-Headers":"x-relief,content-type"}
        with urlopen(Request(api+"/api",method="OPTIONS",headers=headers),timeout=30) as resp:
            if resp.headers.get("Access-Control-Allow-Origin")!=origin:
                raise RuntimeError("Invalid CORS configuration.")
        print("API v13 and CORS verified.")
        break
    except Exception:
        if i==5: raise
        time.sleep(4)
