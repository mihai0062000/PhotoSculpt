"""CPU input/output transforms. The only model execution lives in forward()."""
import os
from pathlib import Path
import numpy as np
from PIL import Image

_net = None
_name = None

def forward(name, tensors, device="cuda"):
    import torch
    from transformers import AutoModelForDepthEstimation
    global _net, _name
    if name not in ("small","base"):
        raise ValueError("Model invalid")
    if _name != (name,device):
        _net = None
        _name = None
        path = Path(os.environ["RELIEF_MODELS"])/name
        _net = AutoModelForDepthEstimation.from_pretrained(
            str(path),local_files_only=True,trust_remote_code=False,
            use_safetensors=True).eval().to(device)
        _name = name,device
    for tensor in tensors:
        with torch.inference_mode():
            batch = torch.from_numpy(tensor).to(device)
            depth = _net(pixel_values=batch).predicted_depth
            result = depth[0].float().cpu().numpy()
        yield result

def active_size(w,h,resolution):
    scale=min(resolution/min(w,h),2044/max(w,h))
    return tuple(max(1,round(n*scale)) for n in (w,h))

def input_size(w,h,resolution):
    return tuple(max(56,14*((n+13)//14)) for n in active_size(w,h,resolution))

def prepare(im,resolution):
    size=active_size(*im.size,resolution)
    W,H=input_size(*im.size,resolution)
    w,h=size
    left,top=(W-w)//2,(H-h)//2
    a=np.asarray(im.resize(size,Image.Resampling.BICUBIC),'f')/255
    a=np.pad(a,((top,H-h-top),(left,W-w-left),(0,0)),mode="edge")
    x=((a-[.485,.456,.406])/[.229,.224,.225]).transpose(2,0,1)[None].astype('f')
    return np.ascontiguousarray(x),(top,left,h,w,im.size)

def restore(data,coords):
    top,left,h,w,size=coords
    out=data[top:top+h,left:left+w]
    if out.shape!=(h,w) or not np.isfinite(out).all():
        raise ValueError("Invalid depth prediction.")
    return np.asarray(Image.fromarray(out).resize(size,Image.Resampling.BILINEAR),'f')
