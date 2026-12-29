"""Cloud-only multi-photo relief. All landmarks are estimates, never metric scans."""
import base64
import io
import os

import numpy as np
from PIL import Image, ImageOps
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.spatial import QhullError

# Stable bridge, eye corners, temples and upper cheek points for pose only.
POSE = [10, 168, 6, 197, 33, 133, 362, 263, 127, 356, 116, 345, 234, 454, 50, 280]


def landmarks(detector, image, mark):
    import mediapipe as mp
    w, h = image.size
    target = np.array(mark) * [w, h] if mark else None
    # A tap also enables a second pass for small faces in full-body photos.
    boxes = [(0, 0, w, h)]
    if mark:
        x, y = target
        for frac in (.52, .26):
            r = max(w, h) * frac / 2
            boxes.append((max(0,int(x-r)), max(0,int(y-r)), min(w,int(x+r)), min(h,int(y+r))))
    for box in boxes:
        patch = image.crop(box)
        result = detector.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.array(patch)))
        if not mark and len(result.face_landmarks) != 1:
            return None
        candidates = []
        for face in result.face_landmarks:
            p = np.array([(v.x,v.y,v.z) for v in face[:468]]) * [patch.width,patch.height,patch.width]
            p[:, :2] += box[:2]
            width = np.linalg.norm(p[234]-p[454])
            if width < 40 or not np.isfinite(p).all():
                continue
            distance = np.linalg.norm(p[1,:2]-target)/width if mark else 0
            if distance < .42:
                candidates.append((distance,p))
        if candidates:
            return min(candidates,key=lambda item:item[0])[1]
    return None


def aligned_delta(primary, ref):
    """Fit a similarity transform, then refine only depth with 2D reprojection."""
    a, b = primary[POSE].mean(0), ref[POSE].mean(0)
    x, y = primary-a, ref-b
    u, _, vt = np.linalg.svd(x[POSE].T @ y[POSE])
    u[:, -1] *= np.linalg.det(u @ vt)
    rot = u @ vt
    scale = np.linalg.norm(y[POSE])/max(np.linalg.norm(x[POSE]),1e-6)
    if scale < 1e-5:
        return None
    width = np.linalg.norm(primary[234]-primary[454])
    error = y/scale - x @ rot
    rms = np.sqrt(np.mean(np.sum(error[POSE,:2]**2,axis=1)))/width
    if rms > .105 or rot[2,2] < .16:
        return None
    axis = rot[2,:2]
    # Regularize near-frontal views with the estimated relative landmark depth.
    dz = (error[:,:2] @ axis + .22*(error @ rot[2])) / (.22 + axis @ axis)
    trust = (.35 + axis @ axis) / (1 + (rms/.045)**2)
    return np.clip(dz/width,-.06,.06), trust


def reference_delta(p,fits):
    """Keep the original XY and fade displacements at the facial silhouette."""
    width = np.linalg.norm(p[234]-p[454])
    delta = np.zeros(len(p))
    if fits:
        values, weights = zip(*fits)
        center = np.median(values,axis=0)
        delta = np.average(np.clip(values,center-.025,center+.025),axis=0,weights=weights)
    return delta


def surface(p, fits, size):
    width = np.linalg.norm(p[234]-p[454])
    delta = reference_delta(p,fits)
    left, top = np.maximum(0,np.floor(p[:,:2].min(0)-width*.12).astype(int))
    right, bottom = np.minimum(size,np.ceil(p[:,:2].max(0)+width*.12).astype(int)+1)
    if right-left < 12 or bottom-top < 12:
        raise ValueError("Select a larger face.")
    yy, xx = np.mgrid[top:bottom,left:right]
    try:
        field = LinearNDInterpolator(p[:,:2],np.c_[-p[:,2]/width,-delta])(xx,yy)
    except QhullError:
        raise ValueError("Cannot fit this face. Try another view.") from None
    valid = np.isfinite(field[...,0])
    dist = distance_transform_edt(np.pad(valid,1))[1:-1,1:-1]
    alpha = np.clip(dist/(.17*width),0,1)
    alpha = alpha**2*(3-2*alpha)
    shape, correction = np.nan_to_num(field).transpose(2,0,1)
    lift = gaussian_filter(shape + .125,max(1,width*.012))
    change = gaussian_filter(correction,max(1,width*.035))
    # Smooth the silhouette more than the interior to retain shape near landmarks.
    weight = gaussian_filter(alpha,max(1,width*.025),mode="constant")
    broad = gaussian_filter(alpha*np.clip(lift-.065,0,.4),max(1,width*.05),mode="constant")
    fine = gaussian_filter(alpha*np.clip(lift-.065,0,.4),max(1,width*.021),mode="constant")
    raised = broad + weight**5 * (fine-broad)
    correction = gaussian_filter(alpha*change,max(1,width*.022),mode="constant")
    return left,top,raised.astype('f'),correction.astype('f')


def fit_people(image, people, progress):
    import mediapipe as mp
    vision = mp.tasks.vision
    opts = vision.FaceLandmarkerOptions(base_options=mp.tasks.BaseOptions(
        model_asset_path=os.getenv("FACE_MODEL","/opt/face.task")),
        num_faces=8,min_face_detection_confidence=.4)
    surfaces, notes, noses, records = [], [], [], []
    with vision.FaceLandmarker.create_from_options(opts) as detector:
        for index, person in enumerate(people,1):
            progress("Aligning person "+str(index),index-1,len(people))
            p = landmarks(detector,image,person.mark)
            if p is None:
                raise ValueError(f"Person {index}: tap closer to the nose or use a clearer photo.")
            if any(np.linalg.norm(p[1,:2]-n)<.15*np.linalg.norm(p[234]-p[454]) for n in noses):
                raise ValueError("Two marks select the same face. Remove one.")
            noses.append(p[1,:2])
            fits, skipped = [], []
            for number, ref in enumerate(person.refs,1):
                try:
                    with Image.open(io.BytesIO(base64.b64decode(ref.image,validate=True))) as im:
                        if im.format not in ('JPEG','PNG') or max(im.size)>1600:
                            raise ValueError()
                        q = landmarks(detector,ImageOps.exif_transpose(im).convert("RGB"),ref.mark)
                    fit = aligned_delta(p,q) if q is not None else None
                except (OSError,ValueError):
                    fit = None
                if fit is None:
                    skipped.append(str(number))
                else:
                    fits.append(fit)
            if not fits:
                raise ValueError(f"Person {index}: no usable references. Tap the nose in each thumbnail or try a clearer angle.")
            notes.append(f"Person {index}: {len(fits)}/{len(person.refs)} used" +
                         (" (skipped "+", ".join(skipped)+")" if skipped else ""))
            surfaces.append(surface(p,fits,image.size))
            records.append((p,reference_delta(p,fits)))
    return surfaces, notes, records


def apply_faces(z, surfaces, volume, influence):
    extra = np.zeros_like(z)
    for left,top,lift,change in surfaces:
        h,w = lift.shape
        region = extra[top:top+h,left:left+w]
        np.maximum(region,volume*(lift+influence*change),out=region)
    # Preserve the first 75% of local headroom. Ease into the remaining
    # quarter so increasing volume cannot flatten the tip into a plateau.
    room = np.maximum(1-z,0)
    knee = .75*room
    tail = np.maximum(extra-knee,0)
    reserve = .25*room
    return z + np.minimum(extra,knee) + reserve*tail/(reserve+tail+1e-8)
