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

6. **3D figures beta** is separate from **Group relief** (formerly Statuette).
The latter keeps its original actions, defaults and silhouette logic. Use the
cloud Multi-photo tab with exactly two frontal faces and one or more references
each. Calculate, then select 3D figures. The standing and waist-up poses share
a plinth. Left and right refer to the main image, regardless of tap order.
Choose the embracing arm, stylized hair, total height and right body scale.
100% starts from the main photo's chin alignment. Try 84% for a shorter figure
on the right. Crop is ignored. Relief and reference settings still affect faces.

The CPU uses figures.py and manifold3d for solid unions. The fit samples the
final height field at the primary photo's facial coordinates. Landmark depth
sets the broad profile. Facial detail, RGB and bounded reference influence come
from the same render path as the relief before crop. No diffusion is used.
The rest is a procedural paired pose with clothing, feet and hands. Hair is
optional and generic. This is not body scanning, pose estimation or a faithful
reconstruction of hidden anatomy. A new job is unnecessary for pose changes.

The API actions are figures_preview (indexed mesh) and figures (binary STL).
Both require a session with exactly two landmark records. The UI shares the
renderer with Group relief but keeps separate heights. The two-person trial
used 160 mm overall height, left arm over right shoulder, hair on, 18 mm
relief, volume 1.25, reference strength .75 and .29 mm engraving. The standing
sample used 84%, the waist-up sample 100%. Both STLs passed connectedness,
winding and watertight checks. Arms, hands and plinth create through holes, so
Euler characteristic 2 is not a valid general invariant. No physical print yet.

Tests run through discovery in the existing workflow. test_figures.py checks a
synthetic pair, response to a local patch of relief, foot height, directed edges,
leg separation, input validation and unchanged PNGs. test_browser.py runs the
actual editor in Chrome at 390 and 1280 px with synthetic files and mocked
responses. It checks picking references, map display, figure download, group
height and return to the original relief. Install tests/requirements.txt and set
CHROME_BIN if Chrome is outside PATH. CI must have Chrome. Browser results do
not establish likeness. Keep private evaluation photos and outputs out of Git.

### Photo sculpture

After calculating depth, choose Photo sculpture. Set width, relief and XY pitch in the main editor. Adjust Back depth in the dialog. Use the foreground cutoff in Global or whole-person outlines in Individual. Check hair, fingers and the bottom edge before exporting. A subject cut off above the bottom of the frame may need a flatter crop for printing. The legacy Group relief and Stylized pair tools remain separate.

The sculpture and sculpture_preview endpoints use the final cropped height field after all reference and texture processing. The export selects foreground cells from solid.mesh, preserving both original triangles of each cell. The upright transform maps (x,y,z) to (x,-z,y) in mm. The rear shares the front footprint, with a minimum 1.6 mm separation along the viewing axis. Head landmarks guide approximate rounded skull, neck and shoulder envelopes. Without landmarks the back follows silhouette thickness. Neither path estimates hidden details from a scan. The interactive preview caps the long side at 360 cells for mobile performance. The export uses the standard relief grid.

For each iteration compare serialized front triangles with the corresponding relief, then inspect an orthographic comparison under identical lighting plus oblique and rear views. Check for silhouette errors even with a perfect numerical match. Test closure, winding and connectivity before slicing. Pixel steps can remain along the seam. Use a smaller XY pitch for finer edges. The estimated back cannot guarantee a realistic profile or a stable footprint.

### Face projection in Photo sculpture

Multi-photo exposes Face projection. Start at 80% and compare against 0% at 0, 35 and 90 degrees. Zero restores the exact relief front described above. Ordinary sessions without face marks follow that same path. Back depth remains independent except where the surfaces meet. Ordinary relief STL and PNG are unchanged.

Each marked face uses its 468 primary MediaPipe landmarks and the existing per-landmark reference corrections. The face width scales relative Z to the print. A regularized thin-plate spline fits the missing projection after subtracting the broad relief depth at the corresponding points. Low-weight local detail from the original surface reinforces the expression. Soft boundary constraints guide the transition to hair and neck. Overlapping lifts take the maximum. A narrow edge strip is relaxed with bounds and projected triangle checks. This is a geometric estimate. No new face texture, body extension or generative model is used.

Test the actual exported mesh against the same cropped reference. Use the zero setting for exact regression. Inspect the rim, under-chin overhang, nose, eyelids and mouth from multiple angles and verify a single closed volume. Agreement with the landmarks used for fitting is a diagnostic only. It cannot establish real-world anatomical accuracy. Head rotations, occlusions, missing ears, strong shadows and tight crops can compromise the result. A new reconstruction model would require separate checks for commercial rights to code, weights and template data. DECA was considered and excluded due to research-only licensing.

### Face definition and visible hands

In Multi-photo → Photo sculpture, Face definition starts at 70%. It reduces spline smoothing selectively toward the center of the face and adds bounded, contrast-weighted log-luminance detail at two spatial scales. This changes print geometry. The lighting shader is unchanged. Set definition to zero and remove hand marks to reproduce the previous face fit. Zero projection and no hand marks restore the relief front.

Open Lift visible hands and tap a visible finger or palm. Add another mark for a disconnected region. A local colour and intensity test selects connected pixels near each mark. The distance from the edge controls rounded thickness in proportion to the marked face widths. Overlapping lifts take the maximum. Hand volume defaults to 80%. Up to eight crop-relative taps are supported. Changing the crop or image clears them. Check for spill onto similarly coloured objects and for missing fingers. This method cannot separate overlapping fingers in 3D or infer a hidden palm.

The editor resends the primary photo, capped at 1536 pixels on the long side, to the existing backend for each multi-photo sculpture request. The API uses it only during rendering. The source is not sent to MakerLab or a new inference service. The interactive multi-photo grid now uses up to 480 cells per axis. Compare exported meshes at identical pitch, rotation and lighting. Measure hand lift against an unmarked export and check that original relief, prior fit, bounding height and mesh closure are preserved.

Research references include Bambu Lab Make My Statue for the overall portrait workflow and the hierarchical reconstruction concept in https://github.com/youngLBW/HRN. No internal MakerLab model is assumed. The implementation uses the existing landmarks, original depth and photo rather than weights from those systems.

### Separated subjects

Join nearby subjects is off by default. In Multi-photo it can bridge a horizontal gap up to 8% of the frame width between marked components below the lowest chin. It chooses the narrowest continuous band of about 5.5% of the short image dimension. The strip uses existing depth there and the estimated rear. It can require supports. No base or geometry outside the frame is added. A missing face, a gap too wide or a disconnected final grid still blocks the export.

### Light inspection and shadow control

Switch Preview light between Studio, From left, From right and Frontal to inspect the same triangles locally. The inspection modes omit the extra object-space key used by Studio. No depth request or STL change occurs. This is diffuse shading of surface normals, without cast shadows, material effects or a slicer simulation.

Reduce photo shadows is enabled by default for multi-photo sculpture when projection and definition are active. It attenuates brightness steps with consistent gradient direction and limited colour change, scaled to median face width. It acts on the source texture and local face detail. Thin lines with opposing gradients tend to remain. It can mute genuine edges and cannot undo lighting errors in the inferred scene depth. Turn it off to reproduce the earlier result. Standard relief exports remain unchanged.

Validation used two different two-person compositions, including the public two_people.jpg example from ageitgey/face_recognition with obama.jpg and biden.jpg references. Repeat with the same Small 518 model, 160 mm width, 18 mm relief, 0.2 mm pitch, 80% projection and 70% definition. Keep separated subjects joined only when needed. For the lighting sensitivity test, freeze depth and landmarks and multiply one side of a diagonal across the cheek by 0.45 in RGB. Compare absolute changes along the viewing axis in a strip extending 5.5% of face width to either side. The 95th percentile changed from 0.142 to 0.095 mm and 0.152 to 0.093 mm for the public photo, and 0.232 to 0.150 mm and 0.308 to 0.196 mm for the other pair. These numbers measure sensitivity to that perturbation only. No physical print or population-level validation is implied.

### Fit neck and shoulders

In the cloud Photo sculpture preview, toggle **Fit neck and shoulders** to compare with the previous geometry. It defaults on and requires face projection above zero and usable face anchors. The switch applies to preview and export. Zero projection keeps the exact retained relief triangles.

The fit uses occupied horizontal runs and the distance to the silhouette below each chin to estimate the torso axis. The neck bends toward that axis. Smooth unions connect the skull, neck, shoulders and clothing. An expanded convex hull protects expression landmarks while the surrounding field rolls toward the rear. The final rim relaxation can still affect a nose on the silhouette. The back is an estimate. Occluded limbs can merge with clothing, cropped edges stay cut, and a steep profile can leave a ridge.

Regression scene for this iteration: [two people on a football sideline](https://github.com/ultralytics/yolov5/blob/master/data/images/zidane.jpg), no independent reference angles. At 160 mm frame width, 18 mm relief and 0.2 mm pitch, check the forward lean, the extended arm and the far cheek under rotation. Compare with a frontal pair at the same settings. Inspect the exported mesh before printing. Closed topology alone does not establish support requirements or likeness.

### Jaw and throat separation

With Fit neck and shoulders enabled, follow 13 lower jaw landmarks in the tilted temple coordinate frame. A shape-preserving cubic curve marks the jaw. Recess the added volume just below that curve and bring the centre of the throat forward again before blending into the collar. Distances scale with the projected temple span. Limit the recess to the available added front volume, protect expression landmarks and combine overlaps by maximum. Skip ambiguous folded profiles. This is a geometric estimate for sculpture only. Standard relief and zero projection stay unchanged.

The first version cut too sharply beside shirt collars. A wider lateral taper and a smooth depth limit improved this. The final pass restores the central neck curvature. Test at the same scale under different light directions. For a second scene use [three people with different head tilts](https://github.com/davisking/dlib/blob/master/examples/faces/2008_001322.jpg) at a foreground cutoff of 0.40 to exclude foliage. Check the chin against the throat one tenth of a temple span lower. Avoid lengthening a subject's visible neck beyond the original collar.

### Adaptive neck transition

The fixed recess sometimes produced a hard shelf below an already projecting chin. The sculpture now samples the relief plus current projection at 49 positions along each jaw, just above and below it. Smooth the separation along that curve and reduce the correction where it already projects. Broaden the transition toward the ears and soften the fitted volume near the collar. The original relief, expression mask, bottom and rear are unchanged.

Regression scene: [two people, one behind the other](https://github.com/davisking/dlib/blob/master/examples/faces/2008_001009.jpg), foreground cutoff 0.40, no independent reference angles. Overlapping arms can obstruct the throat. Check front, oblique, near profile and rear. Watch for background remnants and lateral ridges. Regression tests include increasing existing separation and reversing the vertical grid.

### 3D heads and necks · Beta

In Multi-photo, mark each face and attach references, calculate depth, then open Photo sculpture and enable **3D heads and necks**. Use a nonzero Face projection. Turn off to restore the earlier height-field sculpture. Projection zero always bypasses the solid fitter. Prefer similar-height, front-facing people with visible shoulders in a chest-up crop.

The cloud CPU uses head_volume.py and Manifold3D. A fitted procedural skull uses closed elliptical rings in the rolled temple frame. The chin, forehead, head scale and lateral chin displacement come from the marked face landmarks. A front patch samples the projected relief with its reference corrections and RGB details. It is depth-aligned at the nose and blended into the sides. Ring displacements approximate the ears and use visible photo contrast near the hairline. The skull back and hidden neck are estimates. This is not a measured scan or a trained full-head reconstruction.

Separate neck solids overlap both skulls and the torso. A boolean union allows real space beneath the chin. A synthetic horizontal slice tests for distinct jaw and throat contours. The torso is still a closed depth shell, with a fitted shoulder boundary and rounded back. Hands below the boundary keep relief detail. Arms above it can be lost. Close skulls can fuse. The photographic frame clips the union. No stand or lower body is added. Topology checks cannot establish balance, support removal or likeness. Inspect in a slicer, especially beneath the chin.

The torso grid is limited to 285 samples on the long side for preview and 590 for export. The head rings use independent sampling. Compare the preview against the export at multiple angles. Check the original relief at zero projection. The new [public regression photo](https://github.com/davisking/dlib/blob/master/examples/faces/2009_004587.jpg) at cutoff 0.35 stresses staggered heights. Its raised arm is not fully retained. Keep this mode optional while improving body segmentation and hair.
