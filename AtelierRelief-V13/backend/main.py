"""Public HTTP API. The browser only receives a random capability for its job."""
import secrets, time
from fastapi import FastAPI,Request,Response,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.concurrency import run_in_threadpool
from pydantic import ValidationError
from pipeline import Job,calculate,render

TTL=1800

def cleanup(store,now):
    # Expiry in keys also covers interrupted writes.
    for key in list(store.keys()):
        if key[0]<=now:
            store.pop(key,None)

def reserve(store,now,limit):
    day=int(now//86400)
    for i in range(limit):
        if store.put(((day+1)*86400,"quota",i),1,skip_if_exists=True):
            return
    raise HTTPException(429,"Daily calculation limit reached. Try again after midnight UTC.")

def process(data,token,expires,store,infer):
    key=(expires,token,"status")
    def progress(label,n,total):
        store.put(key,dict(status="running",label=label,done=n,total=total))
    try:
        job=Job.model_validate(data)
        progress("Preparing image",0,0)
        state=calculate(job,infer,progress)
        layers=state.pop("layers")
        for i,layer in enumerate(layers):
            store.put((expires,token,i),layer)
        state.update(count=len(layers),token=token)
        store.put((expires,token,"meta"),state)
        store.put(key,dict(status="ready"))
    except Exception as exc:
        # Never put request contents or tracebacks into a public response.
        detail=str(exc)[:160] if type(exc) is ValueError else "Calculation failed. Check the image and Modal resources."
        store.put(key,dict(status="failed",detail=detail))
        print("Job failed:",type(exc).__name__)

def build_api(origin,store,spawn,limit,clock=time.time):
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    app.add_middleware(CORSMiddleware,allow_origins=[origin],allow_methods=["POST","GET"],
                       allow_headers=["Content-Type","X-Relief"],max_age=600)

    @app.get("/health")
    def health():
        return {"version":13,"origin":origin}

    def dispatch(body):
        try:
            job=Job.model_validate_json(body)
        except ValidationError:
            raise HTTPException(400,"Check the settings and file size.") from None
        now=int(clock())
        if job.action=="infer":
            if not job.image or (job.settings.pipeline!="global" and
                (not job.contours or len(job.settings.people)!=len(job.contours))):
                raise HTTPException(400,"Check the image and contours.")
            reserve(store,now,limit)
            expires=now+TTL
            token=f"{expires}.{secrets.token_urlsafe(24)}"
            store.put((expires,token,"status"),dict(status="queued"))
            try:
                spawn(job.model_dump(),token,expires)
            except Exception:
                raise HTTPException(503,"Unable to start processing.") from None
            return {"token":token,"expires":expires}
        head,sep,secret=job.token.partition(".")
        if not sep or not head.isascii() or not head.isdigit() or len(secret)!=32 or int(head)<=now:
            raise HTTPException(410,"Session expired or invalid. Calculate depth again.")
        prefix=(int(head),job.token)
        status=store.get((*prefix,"status"))
        if not status:
            raise HTTPException(410,"Session unavailable. Calculate depth again.")
        if job.action=="status":
            return status
        if status["status"]!="ready":
            raise HTTPException(409,"Depth maps are unavailable.")
        state=store.get((*prefix,"meta"))
        if not state: raise HTTPException(410,"Calculate depth again.")
        state["layers"]=[store.get((*prefix,i)) for i in range(state["count"])]
        if any(x is None for x in state["layers"]):
            raise HTTPException(410,"Calculate depth again.")
        try:
            return render(job,state)
        except ValueError as exc:
            raise HTTPException(400,str(exc)[:150]) from None

    @app.post("/api")
    async def api(request:Request,response:Response):
        if request.headers.get("origin")!=origin or request.headers.get("x-relief")!="1":
            raise HTTPException(403,"Origin not allowed.")
        body=bytearray()
        async for part in request.stream():
            if len(body)+len(part)>66000000: raise HTTPException(413,"Maximum 24 MB per image.")
            body.extend(part)
        response.headers["Cache-Control"]="no-store"
        result=await run_in_threadpool(dispatch,bytes(body))
        if isinstance(result,Response):
            result.headers["Cache-Control"]="no-store"
        return result
    return app
