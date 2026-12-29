# 09 • Multi-photo relief beta

Cloud only. The offline Mac package and single-photo algorithms stay unchanged.
Select Multi-photo relief, load a JPG or PNG and tap each nose once on Source.
Add 1–6 references per person (maximum four people) under People & references.
For a group or distant face, tap the matching nose in its thumbnail. Use distinct,
clear three-quarter views from a similar age. A blurred profile may be skipped.
Check the counts under the preview. Remove a misplaced mark and add it again.
Changing the main image clears all references. Switching tabs resets the preview and crop.

Start at 18 mm of relief. Compare at the same width, lighting and RGB strength.
Face volume zero gives the underlying Global surface. With volume enabled,
reference influence zero keeps only the main landmark lift. These changes, rotation,
crop, PNG and closed STL reuse the session. A new selection requires Calculate depth.

## Method and evidence

Depth Anything V2 Small estimates the whole scene. MediaPipe Face Landmarker runs
on Modal CPU on the original and references. The browser resizes references to
1280 pixels and sends them only with inference. The API has a combined 66 MB body
limit. Images go through Modal job inputs. Session storage keeps derived fields
and counts for the existing session lifetime. There is no identity verification.
Do not publish personal test data. Review retention, consent, authentication and
model terms before offering this as a commercial service.

faces.py estimates relative pose by similarity alignment on 16 stable landmarks.
For each of 468 points it solves a regularized scalar depth correction from XY
reprojection and predicted relative Z. Robust averaging bounds the effect of
different expressions. Only primary XY positions define the interpolated surface.
The taper and spatial filter reduce seams. Only original RGB supplies engraving.
These are learned estimates. Pose, occlusion and expression changes can distort
the result. This is a front relief with a flat back, with no hidden geometry.

An offline two-person CPU trial at 518 used 4/4 and 5/6 references with manual
marks, including a shared group shot. A blurred side view failed. The first
iteration showed forehead and chin seams. Smoothing the displacement before
compositing reduced them. No physical print or metric accuracy test yet.

Model sources are https://github.com/DepthAnything/Depth-Anything-V2 and
https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker .
install_face.py verifies the pinned asset during image build. No weights in Git.

## Release checkpoints

1. Stronger relief. The browser now starts multi-photo at 18 mm and face volume
1.25 (range 0–2). The previous preset was 12 mm and 0.84. A smooth knee uses
the last quarter of available headroom to preserve slopes near protruding noses.
A wider blur near the mask boundary limits the forehead seam while the central
field keeps a shorter smoothing radius. Single photo and Mac are unchanged.
Re-ran Small 518 on CPU, two people, four and five accepted references.
No physical print yet. Multi-photo uses Global. Individual remains separate.

Additional checkpoints cover a signed reference overlay and printable busts. Keep each
on its own PR. Do not generate facial pixels or use diffusion to fill facial shape.

2. Reference map. After calculation choose Reference map to see the full primary
photo with a signed overlay. The server recomposes the same field with influence
zero, including engraving and clipping. Positive differences are orange and
negative differences blue. Opacity ramps between 0.01 and 0.50 mm. The overlay
is independent of crop. It is not a detection confidence map, nor a claim that
the camera measured these features. Slider changes reuse cached geometry.
PNG and STL never contain overlay colors.

3. Statuette beta. Calculate Multi-photo relief with a frontal main photo, then
open Statuette. Choose the numbered person, height (50–240 mm, default 110)
and optional stylized hair. Drag to rotate and export an upright STL. Repeat for
other subjects. This is a separate bust per subject, not a reconstruction of
their bodies or the group pose. Check the chin, shoulders and plinth in the
slicer for overhangs. Hair, ears, skull, neck, shoulders and base are procedural.

The existing session now includes primary landmarks and the bounded displacement
vector per subject. bust.py aligns a local face frame using the temples, upper
forehead and chin. It projects primary geometry and registered primary depth
detail plus optional RGB engraving onto a parametric head. Only the depth axis
gets the fitted reference correction. No diffusion, swapping or generated facial
imagery. Geometry remains an estimate, especially around the jaw, eyes and teeth.
Influence and RGB amount affect the bust. The flat relief settings do not.
bust_preview returns a 288 by 288 ring mesh to the software renderer. bust uses
480 by 480 rings and exports 460800 triangles. These calls reuse the session
and do not start a GPU. Old sessions must recalculate. No raw photos are added
to Git or saved in session metadata. Treat derived face geometry as sensitive.

Resume here: evaluate the two trial busts printed in matte PLA. Prioritize
likeness over more texture. Check the jaw transition, forehead and pose errors
on three-quarter subjects. Do not assume anatomical accuracy or production
readiness from the closed topology checks. Future work could fit a head outline
from the actual silhouette and offer independent per-subject hair profiles.
