import io, threading, uuid, base64, json
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps
from fastapi import FastAPI,Request,Response,HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel,Field,ConfigDict
from typing import Annotated,Literal
from scene import scene,texture,engrave,illuminate
from engine import crop,infer_snip,compose
from solid import mesh,binary

app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
lock=threading.Lock()
state={}
Unit=Annotated[float,Field(ge=0,le=1)]
class Config(BaseModel):
    model_config=ConfigDict(allow_inf_nan=False,extra='forbid')
class Layer(Config):
    anchor:tuple[Unit,Unit,Unit]|None=None
    gain:float=Field(.6,ge=0,le=2)
    offset:float=Field(0,ge=-1,le=1)
class Settings(Config):
    people:list[Layer]=Field(max_length=12)
    low:float=Field(2,ge=0,le=49)
    high:float=Field(98,ge=51,le=100)
    level:Unit=.55
    pipeline:Literal["global","individual","exact","blend","classic"]="global"
    foreground:bool=False
    cut:Unit=.22
    contrast:float=Field(.78,ge=0,le=2)
    amount:float=Field(0,ge=0,le=.6)
    keep:bool=True
    background:Unit=.15
    bands:float=Field(0,ge=0,le=2)
    detail:float=Field(0,ge=0,le=2)
    feather:float=Field(8,ge=0,le=100)
class Job(Config):
    action:Literal['infer','preview','png','stl']
    token:str=''
    rgb:str=''
    crop_box:tuple[int,int,int,int]|None=None
    top:int=Field(0,ge=0,le=25000)
    image:str=''
    network:Literal["small","base"]="small"
    resolution:Literal[518,770,1036]=518
    mode:Literal['photo','map']='photo'
    contours:list[Annotated[list[tuple[Unit,Unit]],Field(min_length=3,max_length=2000)]]=Field(default_factory=list,max_length=12)
    settings:Settings
    width:float=Field(160,ge=10,le=500)
    base:float=Field(2,ge=.5,le=20)
    relief:float=Field(4,ge=.1,le=35)
    pitch:float=Field(.2,ge=.08,le=1)
def encode(im):
    stream=io.BytesIO();im.save(stream,'PNG');return stream.getvalue()
def run(j):
    with lock:
        if j.action=='infer':
            if j.settings.pipeline!='global' and not j.contours:raise ValueError('Add at least one contour.')
            raw=base64.b64decode(j.image,validate=True)
            im=Image.open(io.BytesIO(raw))
            if im.format not in ('JPEG','PNG') or im.width*im.height>25000000:raise ValueError('Select a JPG or PNG up to 25 MP.')
            fmt=im.format;im=ImageOps.exif_transpose(im)
            if j.mode=="map" and (im.mode not in ['L','I;16','I','I;16B'] or fmt=="JPEG"):
                raise ValueError('Use an 8-bit or 16-bit grayscale PNG.')
            if j.mode=='photo': im=im.convert('RGB')
            photo=im if j.mode=="photo" else None
            if j.mode=="map" and j.rgb:
                photo=Image.open(io.BytesIO(base64.b64decode(j.rgb,validate=True)))
                if photo.width*photo.height>25000000 or photo.format not in ("JPEG","PNG"): raise ValueError("RGB invalid.")
                photo=ImageOps.exif_transpose(photo).convert("RGB")
                if photo.width!=im.width or photo.height<im.height+j.top: raise ValueError("The RGB photo must match the width and be tall enough for the crop.")
                photo=photo.crop((0,j.top,im.width,j.top+im.height))
            original=im.size
            im.thumbnail((2048,2048),Image.Resampling.LANCZOS)
            records=[]; area=0
            for poly in [None]+([] if j.settings.pipeline=='global' else j.contours):
                box,mask=crop(im,poly)
                area+=mask.size
                if area>24000000: raise ValueError('The combined crops exceed the pixel budget.')
                records.append((box,infer_snip(im.crop(box),mask,j.mode,j.resolution,j.network),mask))
            info="PNG depth map"
            if j.mode=="photo":
                from model import current_device,active_size
                aw,ah=active_size(*im.size,j.resolution)
                info=f"{j.network.title()} · preset {j.resolution} · full image {aw} × {ah} px · {current_device().upper()}"
            state.update(ratio=original[1]/original[0],info=info,token=uuid.uuid4().hex,layers=records,prepared={},tex=texture(photo.resize(im.size)) if photo else None)
        elif not state or j.token!=state['token']:raise ValueError('Calculate depth again. Only one local session is active at a time.')
        if j.settings.pipeline=='global':
            z,notes=scene(state['layers'][:1],j.settings)
        elif len(state['layers'])<2 or len(j.settings.people)+1!=len(state['layers']):raise ValueError('Contour count mismatch.')
        elif j.settings.pipeline=='classic':
            z,notes=compose(state['layers'],j.settings)
        else:
            cache=state['prepared']
            if cache and next(iter(cache))[1:]!=(j.settings.pipeline in ('individual','exact'),j.settings.contrast):
                cache.clear()
            z,notes=scene(state['layers'],j.settings,cache)
        if j.settings.amount:
            if state['tex'] is None: notes.append("No RGB image. Texture is disabled.")
            else: z=engrave(z,state['tex'],j.settings.amount,j.relief)
        # Crop the finished height field, leaving the full session reusable.
        full_shape=z.shape
        ratio=state["ratio"]
        full_lit=None
        if j.crop_box is not None:
            left,top,right,bottom=j.crop_box
            h,w=full_shape
            if not (0<=left<=right-2 and right<=w and 0<=top<=bottom-2 and bottom<=h):
                raise ValueError("Crop must keep at least two pixels on each axis within the relief.")
            if j.action not in ("png","stl"):
                overview=Image.fromarray(illuminate(z,j.width,j.relief))
                overview.thumbnail((1550,1550))
                full_lit=base64.b64encode(encode(overview)).decode()
            z=z[top:bottom,left:right]
            ratio=z.shape[0]/z.shape[1]
        if j.action=='png':
            return Response(encode(Image.fromarray(np.rint(z*65535).astype('uint16'))),media_type='image/png')
        if j.action=='stl':
            return Response(binary(*mesh(z,j.width,j.base,j.relief,j.pitch,ratio)),media_type='model/stl')
        im=Image.fromarray(np.rint(z*255).astype('uint8'));im.thumbnail((1200,1200))
        lit=Image.fromarray(illuminate(z,j.width,j.relief));lit.thumbnail((1550,1550))
        return dict(info=state["info"],lit=base64.b64encode(encode(lit)).decode(),token=state['token'],warnings=notes,png=base64.b64encode(encode(im)).decode(),shape=z.shape,full_shape=full_shape,full_lit=full_lit)
@app.get('/health')
def health():
    return Response('photosculpt-mac-v15',media_type='text/plain')

@app.post('/api')
async def api(request:Request):
    if request.headers.get('x-relief')!='1' or request.headers.get('host','').split(':')[0] not in ('localhost','127.0.0.1','testserver'):raise HTTPException(403)
    body=bytearray()
    async for part in request.stream():
        if len(body)+len(part)>66000000:raise HTTPException(413,'Image too large. Maximum 24 MB.')
        body.extend(part)
    try: return await run_in_threadpool(run,Job.model_validate_json(body))
    except (ValueError,OSError,Image.DecompressionBombError) as e:
        msg=str(e) if type(e) is ValueError else 'Invalid data or unsupported file.'
        raise HTTPException(400,msg[:200]) from None
app.mount('/',StaticFiles(directory=Path(__file__).parent/'web',html=True))
