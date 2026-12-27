"""Deployment entry point. Run from backend/ with modal deploy modal_app.py."""
import os
from pathlib import Path
import modal

app=modal.App("atelier-relief-v13")
sessions=modal.Dict.from_name("atelier-relief-v13-sessions",create_if_missing=True)
root=Path(__file__).parent
base=modal.Image.debian_slim(python_version="3.12").env({
    "PYTHONUNBUFFERED":"1","OPENBLAS_NUM_THREADS":"1","OMP_NUM_THREADS":"2",
    "RELIEF_ORIGIN":os.environ.get("RELIEF_ORIGIN","https://unconfigured.invalid"),
    "RELIEF_DAILY_LIMIT":os.environ.get("RELIEF_DAILY_LIMIT","25")
})
cpu=base.pip_install("numpy==2.2.6","Pillow>=11.3,<13","scipy==1.15.3",
                     "fastapi[standard]>=0.115,<1","pydantic>=2.10,<3")
for module in ("main","pipeline","model","engine","scene","solid"):
    cpu=cpu.add_local_file(root/f"{module}.py",f"/root/{module}.py")
gpu=(modal.Image.debian_slim(python_version="3.12")
     .apt_install("curl","ca-certificates")
     .pip_install("torch==2.7.1",index_url="https://download.pytorch.org/whl/cu126")
     .pip_install("transformers==4.51.3","safetensors>=0.5.3,<1","numpy==2.2.6","Pillow>=11.3,<13")
     .env({"RELIEF_MODELS":"/opt/models","HF_HUB_OFFLINE":"1","HF_HUB_DISABLE_TELEMETRY":"1"})
     .add_local_file(root/"install_models.py","/root/install_models.py",copy=True)
     .run_commands("python /root/install_models.py")
     .add_local_file(root/"model.py","/root/model.py"))

@app.function(image=gpu,gpu="T4",max_containers=1,scaledown_window=2,timeout=420)
def predict_batch(name,tensors):
    from model import forward
    yield from forward(name,tensors)

@app.function(image=cpu,cpu=2,memory=4096,max_containers=2,timeout=900,retries=0)
def prepare_job(data,token,expires):
    from main import process
    process(data,token,expires,sessions,predict_batch.remote_gen)

@app.function(image=cpu,cpu=2,memory=4096,max_containers=2,timeout=145)
@modal.asgi_app()
def web():
    from main import build_api
    return build_api(os.environ["RELIEF_ORIGIN"],sessions,prepare_job.spawn,
                     int(os.environ["RELIEF_DAILY_LIMIT"]))

@app.function(image=cpu,schedule=modal.Period(minutes=5),scaledown_window=2,timeout=240,max_containers=1)
def purge():
    import time
    from main import cleanup
    cleanup(sessions,time.time())
