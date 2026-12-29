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

3. Historical individual busts (PR #11). The wearer found the template
faces unrecognizable and wanted the group pose. This path was retired.
The implementation is available in Git history.

4. **Group statuette** replaces the person picker. Recalculate depth, set
the desired relief in mm, crop if needed, then select Statuette. Turn the
model to inspect hands, hair and the top of the shoulders. Set height
including the flat foot. XY follows the cropped foreground aspect ratio.
The relief amplitude stays in mm. Global and Multi-photo use Foreground
cutoff on the original depth to isolate the largest connected component.
At zero the entire frame remains. With Individual or Classic the union of
contours supplies the mask. Touch or overlap the outlines to connect
the subjects. For isolated parts, change the mask before export. The
algorithm cannot infer hidden fingers or restore people cut off by the frame.

### Implementation and evidence

Keep the existing bust and bust_preview request names. Both consume the
same computed field as PNG and STL after reference adjustment, engraving
and crop. No new model, second face fitting, diffusion or facial warping.
The front is resampled at the mesh resolution, with a roll near the cut.
The rear uses a distance-based profile. The two sheets share a boundary
strip and integrated plinth. The result is a freestanding high relief,
not an anatomical 360-degree reconstruction. The preview uses at most
380 pixels along the long edge and the printable mesh up to 600. Their
silhouettes can differ slightly at small features. Check the STL in a
slicer for overhangs. No physical print has been tested.

The local two-person Small 518 trial reused the previous session with
18 mm relief, volume 1.25, 0.75 influence, 0.29 mm RGB, cutoff 0.30,
110 mm overall height. One connected watertight mesh, consistent winding
and positive volume. Mobile preview and download tested against local
render calls. No private photos in Git. Future work should improve the
rear contour and side transitions without changing the visible face field.

Research considered https://github.com/facebookresearch/sam-3d-body
for articulated bodies and hands, and https://github.com/microsoft/MoGe
for monocular geometry. Neither was run. The current approach directly
preserves the photo composition, including the visible hand on a shoulder.

5. Regression checkpoint before separate 3D figures. tests/test_regression.py
uses synthetic inputs and fixed samples from PR 12 for Global, Individual,
Classic and Multi-photo. A session must survive changes of influence, crop,
group preview and STL export without changing its original 16-bit PNG. Run it
through the standard CI discovery command. Do not refresh reference values just
to make a failure pass. Review the intended geometry change first.
