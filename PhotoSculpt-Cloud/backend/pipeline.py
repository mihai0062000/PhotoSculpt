import io, base64
import numpy as np
from PIL import Image,ImageOps
from fastapi import Response
from pydantic import BaseModel,Field,ConfigDict
from typing import Annotated,Literal
from scene import scene,texture,engrave,illuminate
from engine import crop,prepare_snip,compose
from solid import mesh,binary
from model import prepare,restore,active_size

Unit=Annotated[float,Field(ge=0,le=1)]
class Config(BaseModel):
    model_config=ConfigDict(allow_inf_nan=False,extra='forbid')
class Layer(Config):
    anchor:tuple[Unit,Unit,Unit]|None=None
    gain:float=Field(.6,ge=0,le=2)
    offset:float=Field(0,ge=-1,le=1)
class Reference(Config):
    image:str=Field(min_length=1,max_length=3000000)
    mark:tuple[Unit,Unit]|None=None
class Subject(Config):
    mark:tuple[Unit,Unit]
    refs:list[Reference]=Field(min_length=1,max_length=6)
class Settings(Config):
    volume:float=Field(1.25,ge=0,le=2)
    influence:Unit=.75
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
    action:Literal['infer','preview','png','stl','status','bust','bust_preview','figures','figures_preview','sculpture','sculpture_preview']
    token:str=Field('',max_length=64)
    rgb:str=Field('',max_length=32000000)
    crop_box:tuple[int,int,int,int]|None=None
    top:int=Field(0,ge=0,le=25000)
    image:str=Field('',max_length=32000000)
    network:Literal["small","base"]="small"
    resolution:Literal[518,770,1036]=518
    mode:Literal['photo','map']='photo'
    contours:list[Annotated[list[tuple[Unit,Unit]],Field(min_length=3,max_length=2000)]]=Field(default_factory=list,max_length=12)
    subjects:list[Subject]=Field(default_factory=list,max_length=4)
    settings:Settings
    figure_pose:Literal["standing","torso"]="standing"
    figure_arm:Literal["left","right"]="left"
    figure_ratio:float=Field(1,ge=.78,le=1.1)
    figure_hair:bool=True
    shadow_guard:bool=True
    join_nearby:bool=False
    definition:Unit=.7
    hand_marks:list[tuple[Unit,Unit]]=Field(default_factory=list,max_length=8)
    hand_strength:Unit=.8
    contour_fit:bool=True
    solid_heads:bool=False
    anatomy:Unit=.8
    rear_scale:float=Field(1,ge=.25,le=1.5)
    group_cut:Unit=.30
    bust_height:float=Field(110,ge=50,le=240)
    width:float=Field(160,ge=10,le=500)
    base:float=Field(2,ge=.5,le=20)
    relief:float=Field(4,ge=.1,le=35)
    pitch:float=Field(.2,ge=.08,le=1)
def encode(im):
    stream=io.BytesIO();im.save(stream,'PNG');return stream.getvalue()

def calculate(j,infer,progress):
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
    faces,notes,records3d=[],[],[]
    if j.subjects:
        from faces import fit_people
        if j.mode!='photo' or j.settings.pipeline!='global' or j.network!='small':
            raise ValueError("Multi-photo needs RGB, Global and Small.")
        faces,notes,records3d=fit_people(im,j.subjects,progress)
    records,tensors,coords=[],[],[]
    area=0
    for poly in [None]+([] if j.settings.pipeline=='global' else j.contours):
        box,mask=crop(im,poly)
        area+=mask.size
        if area>24000000: raise ValueError('The combined crops exceed the pixel budget.')
        source=prepare_snip(im.crop(box),mask,j.mode)
        if j.mode=='photo':
            x,where=prepare(source,j.resolution)
            tensors.append(x)
            coords.append(where)
            source=None
        records.append((box,source,mask))
    info="PNG depth map · CPU"
    if tensors:
        aw,ah=active_size(*im.size,j.resolution)
        info=f"{j.network.title()} · {j.resolution} · {aw} × {ah} px · T4"
        progress("Starting inference",0,len(records))
        for i,out in enumerate(infer(j.network,tensors)):
            box,_,mask=records[i]
            records[i]=(box,restore(out,coords[i]),mask)
            progress("Background" if not i else f"Person {i}",i+1,len(records))
        if any(layer[1] is None for layer in records):
            raise RuntimeError("Incomplete depth predictions")
    return dict(ratio=original[1]/original[0],info=info,layers=records,faces=faces,face_notes=notes,portraits=records3d,
                tex=texture(photo.resize(im.size)) if photo else None)

def reference_overlay(delta):
    """Signed millimetres. Alpha saturates at 0.5 mm on the same fixed scale."""
    rgba = np.empty((*delta.shape,4),dtype=np.uint8)
    rgba[:,:,:3] = (0,198,255)
    rgba[delta>0,:3] = (255,125,0)
    rgba[:,:,3] = np.rint(210*np.clip((np.abs(delta)-.01)/.49,0,1))
    return Image.fromarray(rgba)


def render(j,state):
    state["prepared"]={}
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
    baseline = None
    if state.get("faces"):
        from faces import apply_faces
        if j.action=="preview":
            baseline=apply_faces(z,state["faces"],j.settings.volume,0)
        z=apply_faces(z,state["faces"],j.settings.volume,j.settings.influence)
        notes=notes+state["face_notes"]
    source_rgb=weight=None
    if j.action.startswith("sculpture") and j.rgb:
        image=Image.open(io.BytesIO(base64.b64decode(j.rgb,validate=True)))
        if image.format not in ("JPEG","PNG") or image.width*image.height>25000000:
            raise ValueError("Invalid photo.")
        image=ImageOps.exif_transpose(image).convert("RGB")
        source_rgb=np.asarray(image.resize(z.shape[::-1]))
        if (j.shadow_guard and j.definition and j.anatomy and
                state.get("portraits") and min(z.shape)>1):
            from details import shadow_weight
            sizes=[np.linalg.norm(p[234]-p[454]) for p,_ in state["portraits"]]
            weight=shadow_weight(source_rgb,np.median(sizes))
    if j.settings.amount:
        if state['tex'] is None: notes.append("No RGB image. Texture is disabled.")
        else:
            tex=state['tex'] if weight is None else state['tex']*weight
            z=engrave(z,tex,j.settings.amount,j.relief)
    if j.action in ("figures","figures_preview"):
        from figures import build
        v,f=build(state.get("portraits",[]),z,j.bust_height,
                  preview=j.action=="figures_preview",full=j.figure_pose=="standing",
                  hair=j.figure_hair,arm=j.figure_arm,right_ratio=j.figure_ratio)
        if j.action=="figures":
            return Response(binary(v,f),media_type="model/stl")
        return dict(vertices=base64.b64encode(v.tobytes()).decode(),
                    triangles=base64.b64encode(f.tobytes()).decode(),
                    width=float(np.ptp(v[:,0])),depth=float(np.ptp(v[:,1])))
    overlay = None
    if baseline is not None:
        if j.settings.amount and state["tex"] is not None:
            baseline=engrave(baseline,state["tex"],j.settings.amount,j.relief)
        overlay=base64.b64encode(encode(reference_overlay((z-baseline)*j.relief))).decode()
    # Crop the finished height field, leaving the full session reusable.
    full_shape=z.shape
    ratio=state["ratio"]
    full_lit=None
    if j.crop_box is not None:
        left,top,right,bottom=j.crop_box
        h,w=full_shape
        if not (0<=left<=right-2 and right<=w and 0<=top<=bottom-2 and bottom<=h):
            raise ValueError("Crop must keep at least two pixels on each axis within the relief.")
        if j.action=="preview":
            overview=Image.fromarray(illuminate(z,j.width,j.relief))
            overview.thumbnail((1550,1550))
            full_lit=base64.b64encode(encode(overview)).decode()
        z=z[top:bottom,left:right]
        ratio=z.shape[0]/z.shape[1]
    if j.action in ("bust","bust_preview","sculpture","sculpture_preview"):
        from bust import build
        raw=state["layers"][0][1]
        outlines=None
        if j.settings.pipeline!="global":
            outlines=np.zeros_like(raw,bool)
            for (x,y,r,b),_,mask in state["layers"][1:]:
                outlines[y:b,x:r] |= mask
        left,top,right,bottom=j.crop_box or (0,0,raw.shape[1],raw.shape[0])
        box=np.s_[top:bottom,left:right]
        if j.action.startswith("sculpture"):
            import sculpture
            color=None if source_rgb is None else source_rgb[box]
            guard=None if weight is None else weight[box]
            v,f,discarded=sculpture.build(z,raw[box],j,ratio,None if outlines is None else outlines[box],
                                          state.get("portraits",[]),left,top,color,guard)
            if j.action=="sculpture":
                return Response(binary(v,f),media_type="model/stl")
            width,depth,height=map(float,np.ptp(v,axis=0))
            v-=v.min(axis=0)+[width/2,depth/2,0]
            return dict(vertices=base64.b64encode(v.tobytes()).decode(),
                        triangles=base64.b64encode(f.tobytes()).decode(),
                        width=width,depth=depth,height=height,discarded=discarded)
        marks=[(p[1,0]-left,p[1,1]-top) for p,_ in state.get("portraits",[])]
        v,f,discarded=build(z,raw[box],j.bust_height,j.relief,j.group_cut,
                            j.action=="bust_preview",None if outlines is None else outlines[box],marks)
        if j.action=="bust":
            return Response(binary(v,f),media_type="model/stl")
        return dict(vertices=base64.b64encode(v.tobytes()).decode(),
                    triangles=base64.b64encode(f.tobytes()).decode(),
                    width=float(np.ptp(v[:,0])),depth=float(np.ptp(v[:,1])),discarded=discarded)
    if j.action=='png':
        return Response(encode(Image.fromarray(np.rint(z*65535).astype('uint16'))),media_type='image/png')
    if j.action=='stl':
        return Response(binary(*mesh(z,j.width,j.base,j.relief,j.pitch,ratio)),media_type='model/stl')
    im=Image.fromarray(np.rint(z*255).astype('uint8'));im.thumbnail((1200,1200))
    lit=Image.fromarray(illuminate(z,j.width,j.relief));lit.thumbnail((1550,1550))
    return dict(overlay=overlay,info=state["info"],lit=base64.b64encode(encode(lit)).decode(),token=state['token'],warnings=notes,png=base64.b64encode(encode(im)).decode(),shape=z.shape,full_shape=full_shape,full_lit=full_lit)
