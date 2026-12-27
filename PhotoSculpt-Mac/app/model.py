"""Local relative depth. No RGB data sent to a service."""
import os
from pathlib import Path
import gc
import numpy as np
from PIL import Image
_active=None
_key=None

def load(name):
    global _active,_key
    if name not in ("small","base"):
        raise ValueError("Unknown model.")
    if _active is not None and _key==name:
        return _active
    import torch
    os.environ["HF_HUB_DISABLE_TELEMETRY"]="1"
    os.environ["HF_HUB_OFFLINE"]="1"
    from transformers import AutoModelForDepthEstimation
    support=Path.home()/"Library/Application Support"
    local=support/"PhotoSculpt"
    legacy=support/"AtelierRelief"
    if not (local/".v11-ready").exists() and (legacy/".v11-ready").is_file():
        local=legacy
    root=Path(os.environ.get("RELIEF_MODELS",local/"models"))
    path=root/name
    if not (path/"model.safetensors").is_file():
        raise ValueError("Model missing. Run 1 Install.command again.")
    _active=None
    _key=None
    gc.collect()
    metal=torch.backends.mps.is_available() and not os.getenv("RELIEF_CPU")
    if metal: torch.mps.empty_cache()
    net=AutoModelForDepthEstimation.from_pretrained(str(path),local_files_only=True,trust_remote_code=False,use_safetensors=True).eval()
    if metal:
        try: net.to("mps")
        except RuntimeError:
            net.to("cpu")
            torch.mps.empty_cache()
    _active,_key=net,name
    return net

def current_device():
    return str(_active.device) if _active is not None else "cpu"

def active_size(w,h,resolution):
    scale=min(resolution/min(w,h),2044/max(w,h))
    return tuple(max(1,round(n*scale)) for n in (w,h))

def input_size(w,h,resolution):
    return tuple(max(56,14*((n+13)//14)) for n in active_size(w,h,resolution))

def predict(im,resolution=518,name="small"):
    try:
        import torch
        net=load(name)
    except ImportError as e:
        raise ValueError('Run 1 Install.command again.') from e
    except OSError as e:
        raise ValueError('Model unavailable. Check the local model files.') from e
    size=active_size(*im.size,resolution)
    W,H=input_size(*im.size,resolution)
    w,h=size
    left,top=(W-w)//2,(H-h)//2
    a=np.asarray(im.resize(size,Image.Resampling.BICUBIC),'f')/255
    a=np.pad(a,((top,H-h-top),(left,W-w-left),(0,0)),mode="edge")
    x=torch.from_numpy(((a-[.485,.456,.406])/[.229,.224,.225]).transpose(2,0,1)[None].astype('f'))
    with torch.inference_mode():
        try: d=net(pixel_values=x.to(net.device)).predicted_depth
        except (RuntimeError,NotImplementedError):
            if net.device.type!='mps':raise
            net.to('cpu')
            d=net(pixel_values=x).predicted_depth
        out=d[0].float().cpu().numpy()[top:top+h,left:left+w]
    return np.asarray(Image.fromarray(out).resize(im.size,Image.Resampling.BILINEAR),'f')
