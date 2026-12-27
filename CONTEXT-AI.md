# PhotoSculpt • portable project context

This standalone document contains the design, experiments and operating notes. Request the source bundle before claiming to have verified or edited code. The bundle excludes personal images and access credentials.

## Handoff prompt

> Continue PhotoSculpt in English. Read START-HERE.md, docs/00-handoff.md and docs/02-decisions.md, then inspect the relevant code. Keep the offline Mac edition working. We want recognizable monochrome reliefs from original color photos, including groups. Discuss changes to the underlying image method with me before implementing them. Keep one outline per person, direct transitions at shared edges, Global without background filtering by default, optional RGB detail and model selection in the browser. Run checks/parity.py for common processing changes. Separate actual measurements, visual preferences, simulations and untested assumptions in your report. Do not deploy, send personal photos off-device or delete files unless I ask. My next task is …

---

# 00 • Product goals and handoff

The project began with a portrait printed on a custom case. In a group photograph, compressing global depth into a few millimetres can spend most of the available range on distance between people. Eyes, lips, hair and chins then lose their shape. The goal is to preserve recognizable expressions and continuity across a monochrome print, even for tilted faces, overlapping shoulders or a head resting in hands.

The deliverable is a 2.5D height field. Each XY position has one surface height. Hidden geometry is unknown. A monocular model estimates relative depth. The designer chooses physical millimetres for legibility. Aligning facial reference levels across people is an intentional artistic operation.

## User preferences

- Keep the product, scripts, documentation and AI handoff in English. Favor direct controls and show a full shaded preview followed by a matched zoom when judging results on a phone.
- Begin with the original color photograph. Use an existing depth map only when explicitly selected. Avoid generating replacement faces, inventing features, tuning for a single child or treating eyes and lips as separate geometry.
- Keep a fast Global path. Use one manually drawn contour per visible person in Individual, including clothing and shoulders. The facial circle is an optional statistical reference. No second head outline is required.
- Use direct transitions across adjacent silhouettes. At zero radius preserve exact ownership. Never bring the background into a true shared seam.
- Treat approximate requests for 500 or 512 pixels as the 518 preset, and 1000 as 1036. There is also 770. Preserve browser selection of Small and Base. The user liked Base around the eyes. Start controlled comparisons with Base 518, even though first launch uses Small 518.
- Preserve the local MacBook Air M1 workflow with double-click launchers, MPS when available and offline processing after setup. Minimize unnecessary disk use. The cloud edition supports phones without downloading model weights into the browser. App authentication was explicitly deferred.
- The print evaluation target is 100 mm wide on a Bambu Lab P1S with a 0.4 mm nozzle. Both flat and upright orientations were investigated. Controlled physical comparisons have yet to settle the choice.

## What has been verified

The local line originated in V12. Real CPU inference was performed, including extreme image ratios. The user reported that the local app appeared to work. A controlled M1 timing study is still missing. V13 introduced separate cloud functions and session storage. The new processing path ran locally with real Base weights on CPU. The deployment sequence was simulated with substitutes. No production URL, live T4 result or actual cost is established by this bundle.

V14 added automatic edge tracing, click-level undo and optional background filtering. V15 adds English throughout, a Mac storage report and targeted cleanup, plus temporary package caching for new uv package installations. The current model and geometry logic is inherited from V14. Folder names and service identifiers remain stable for compatibility.

The two editions produce matching synthetic PNG and STL output in the parity test. This bypasses neural inference. No family photos or their depth maps are included. Ask for the original photo if a real visual comparison is needed.

## Where to resume

Check whether the user has deployed since receiving this bundle. If so, ask only for a sanitized error or verification result when needed. After an authorized deployment run verify.command, then compare the same source and contours on Mac and cloud. Keep proposed features separate from approved work. A newer user instruction governs intent. The current implementation governs claims about behavior.

---

# 01 • From a photo to a test piece

Hover over a setting or select its question mark to see how it affects the result. Press Escape to dismiss help. Per-person controls appear after closing a contour.

## Reference run

1. Choose RGB photo and load a JPG or PNG. Convert HEIC first. Check orientation and remove decorative borders from the source if needed. A banner can look like a physical ridge.
2. Choose Base, 518 px, Global. For a 10 cm test set width 100 mm, base 2 mm, relief 6 mm and XY pitch 0.20 mm. Click Calculate depth.
3. Inspect Depth and Shaded relief. Save a 16-bit PNG under a descriptive name. The exported PNG is the composed height field with the current controls applied.
4. Compare RGB texture at 0 and 0.29 mm without changing other settings. This reveals which details come from depth and which come from color.
5. Try Individual when a face is lost, the group spans a wide depth range or each person needs different control. Switching modes invalidates the current calculation. Contours stay in the page until another image is loaded or the page is refreshed.

## Drawing and automatic snapping

Start with the rear person. Follow visible hair, ears, shoulders and clothing to the photo edge. Assign overlapping arms to the visible surface at that point. The last outline owns overlapping pixels.

Click Add person and place points. A click within 10 screen pixels of an edge, or 18 on touch, snaps to it. Two consecutive clicks on the same outline copy its shorter arc, including intervening corners. The photo frame is also an outline. A new drawing can combine free points with several borrowed edges. At the intersection between another outline and the frame, a shared endpoint can belong to both.

Dotted pink previews the borrowed path. Switch arc changes the last borrowed edge. Switch closing arc changes the return path when the first and last points share a boundary. Close contour requires three clicks. Solid pink identifies shared segments in Source after closing. The old polygon is subdivided only when the new one is accepted. Closed outlines are independent.

Undo last click, Command+Z, Ctrl+Z, Backspace or Delete withdraw one click during drawing, including any intermediate vertices added by that click. Escape cancels the draft. Option-click or Alt-click places a free point and interrupts automatic tracing. Use Remove for a completed person. Undo does not delete a completed person.

Select a person, click Face reference and drag a circle across representative cheek and forehead areas. Avoid glare, glasses and the background. Click once in reference mode to clear it. Only pixels inside both the circle and the mask count. Without the circle, clothing may influence the reference level.

Compare transition radii 0, 8 and 20 px, keeping the other settings fixed. Inspect both zoom and print scale. If nothing changes, check whether masks touch horizontally or vertically. Try 3–5 px for details near the seam. Individual transitions leave the outer edge of an isolated person alone.

## Controls and defaults

| Control | Initial UI value | Interpretation |
|---|---:|---|
| Model and resolution | Small, 518 | New inference required. Preset targets the short side of each input. |
| Shared level | 0.66 | At 6 mm relief, the target median is 3.96 mm above the base before texture, blending and clipping. |
| Offset | 0 | Individual shift. Adding 0.05 adds 0.30 mm at 6 mm relief before clipping. |
| Amplitude | 0.6 | Distance from the reference level. In Individual, 0.6 is unity gain. |
| Local contrast | 0.78 | Depth detail bands in Individual. Inspect nose and chin after adjusting. |
| RGB texture | 0.29 mm | Maximum displacement in either direction. Strong settings reproduce glare, teeth, shadows and fabric. |
| Filter background by depth | Off | Global keeps the full scene by default. Check to restore earlier threshold behavior without rerunning the model. |
| Background threshold | 0.22 | Attenuates distant global depth. In Individual it still affects the background. |
| Transition radius | 8 px | Per side of an actual contact in Individual. Classic fades toward the underlying surface instead. |
| Clip min and max | 2 and 98 | Percentiles in Classic. Each region is clipped and rescaled independently. |
| Keep background and height | On, 0.15 | Classic only. Excluded background leaves a flat plate rather than cutting a silhouette out of the plate. |
| Filtered depth detail and local detail | 0 and 0 | Classic, across the selected area with no feature recognition. |
| Width, base, relief, XY pitch | 160, 2, 6, 0.20 mm | Set width to 100 explicitly for the print experiment. |

## Imported maps and background

Turning off background filtering preserves Global normalization, detail processing and optional texture. It does not expose raw neural output. A high threshold can erase a distant person or shoulder. For explicit control over all areas outside outlines, use Classic.

Map mode requires an 8-bit or 16-bit single-channel grayscale PNG. An RGB file that looks gray is still RGB. The optional aligned photo must match the EXIF-corrected width and be tall enough for the chosen top crop. No automatic registration is performed. Doubled eyes or mouth edges suggest misalignment. If reimporting a finished map, start at zero texture to avoid engraving details twice.

---

# 02 • Design decisions and alternatives

## D01 • Preserve identity
The user easily recognizes changes to a family member's expression. Depth Anything V2 estimates a relative surface and deterministic color filters supply local detail in the original coordinates. Hair, glasses and occlusion remain difficult. Do not promise scan accuracy or introduce generative facial replacement without discussion.

## D02 • Two complementary paths
Global was visually convincing at the cost of one prediction. Individual spends N+1 predictions for independent scaling when scene depth overwhelms faces. Compare using the same light and texture. Retain Classic for histogram control. A group photo alone does not require the more expensive method.

## D03 • One silhouette and an optional reference
Head-only experiments placed shoulders on another plane. Including the visible body improved continuity but gave faces less input area. A reference circle fixes the median without an additional prediction. There is no face detector, landmark pipeline or automatic segmentation. A second face pass remains an unapproved experiment.

## D04 • Rectangular input and precise ownership
The model consumes dense rectangular images. We extend each bounding rectangle for context and fade the exterior toward the median color instead of adding a hard black border that could become false geometry. The polygon controls the pixels written back. The global prediction includes people. No inpainted background is created.

## D05 • Robust local scaling
Relative predictions across crops are not calibrated together. Estimate range inside each mask and place its reference at a shared height. Allow intentional offsets. Aligning the maximum of every nose would let isolated glare or a protruding object dominate. Check local range and saturation before increasing contrast.

## D06 • Direct transitions
Early feathering toward the underlying global image created a dark stripe at contacts. Increasing the radius widened it. Exact ownership removed the shadow but left a visible step at high zoom. Interpolate only among visible neighbors. Keep a real gap. Test this by changing global depth and verifying unchanged shared geometry before texture.

## D07 • Color has a bounded role
Blond hair sometimes merged with the forehead in depth alone. Luminance and color differences restore cues after composition in physical millimetres. This is postprocessing, with no retraining. The same mechanism can emboss teeth or reflections. Compare zero texture first. Avoid rules specific to eyes, teeth or a single family.

## D08 • Precision versus detail
An 8-bit image can spend most of its range on differences between people. Converting that input to 16 bits cannot reconstruct lost gradations. The photo path retains floating-point predictions and exports 16-bit heights. The shaded and gray browser views are for inspection. STL comes from numerical heights directly.

## D09 • Independent model and resolution controls
The user preferred Base around the eyes at 518. Small at higher resolution also changed local results, but a physical advantage remains unproven. Doubling both dimensions can quadruple pixel count and increase attention cost further. Benchmark actual hardware before recommending higher settings.

## D10 • Preserve original proportions
Independent rounding to multiples of 14 distorted some shapes. V12 added uniform scaling, temporary padding, unpadding and the original EXIF-corrected aspect ratio for physical size. For extreme panoramas the memory cap lowers short-side resolution. Verify the plate fits the printer.

## D11 • Independent deployments, matched geometry
The offline app uses a single local process. The cloud edition separates static hosting and Python compute so phones avoid downloading weights. Separate source trees simplify distribution but risk drift. Compare modules and run the cross-edition test for shared changes.

## D12 • Reserve T4 for inference
The CPU job prepares inputs and sends a list to one GPU invocation. Sequential forward passes limit GPU memory while amortizing startup. The tradeoffs are tensor transport and a waiting CPU job. Cached predictions support sliders and exports. GPU allocation can include initialization, transfer and shutdown. A two-second scale-down window is not a prediction time.

## D13 • Public access deferred authentication
The user deferred app login. Random tokens separate results. Anyone holding a token can use it. CORS and a shared daily quota offer limited protection. Discuss authorization, budgets, deletion and licensing before broader release. Do not silently add accounts, billing or persistent photo storage.

## D14 • Optional filtering and implicit snapping
The apparent automatic selection in Global was a depth ramp. It is now opt-in. The editor stores clicks separately from expanded geometry so a single undo removes the complete borrowed segment. Closing subdivides matching edges. Pink is an editor overlay and never enters exported heights.

## D15 • English and storage compatibility
All product text and handoff material use English. Keep runtime-v11 and the deployment project identity stable. A new numbered release should not create another Python environment without a concrete compatibility reason. Temporary installs trade future bandwidth for lower persistent cache use. Cleanup requires a named action and confirmation. No global cache deletion, automatic model removal or recursive search of personal folders.

---

# 03 • Experiments and evidence

Visual judgments come from design discussions. Numerical comparisons come from saved measurements. Printer simulations approximate deposited geometry. None establishes identity accuracy against a scanned 3D subject.

## Development history

| Stage | Change | Result |
|---|---|---|
| V1 | Align four subjects from a supplied depth map | The user described a diffuse surface. Equalizing planes alone did not recover detail. |
| V2 | Independent normalization, references and multiscale depth | A clear improvement. The right child's tilted chin near the chest remained difficult. Still based on the supplied map. |
| V3–V4 | Smooth quantization steps before boosting differences between scales | Modest gain. Hair and forehead remained hard to separate. Image-specific experimental formulas were discarded. |
| V5 | Add original RGB texture and full bodies, evaluate Global | The strongest perceived change. Hair and bodies became legible. Shadows on the left and prominent teeth on the right deserved inspection. |
| V6 | Exact ownership | Reduced outline shadows. A step remained at high zoom. |
| V7 | Variable radius toward the underlying surface | At 8 and 20 px a dark line widened. The interpolation target was wrong. |
| V8 | Blend neighboring selections without the background | Real contacts share the transition. Tests cover gaps, overlaps and radius zero. |
| V9 | Snap and full silhouettes, then a genuine photo-only starting point | The user preferred full people despite some facial detail loss. Earlier supplied-map-plus-RGB examples did not prove the full photo path. |
| V10 | Compare Small at 518, 770, 1036 and Base at 518 | Measurable differences. Base preferred near the eyes. Physical superiority remains unproven. |
| V11 | Browser model selection, Apple Silicon installer and a second photograph | Models stay on the backend. The second scene had different lighting and background. |
| V12 | Aspect ratios, EXIF, zoom and STL grid | Extreme ratios exercised. Physical dimensions follow the original. |
| V13 | CPU and GPU separation, sessions and deployment | Real CPU run and simulated service tests. Live verification script included. |
| V14–V15 | Optional background threshold, automatic tracing, English and storage | Browser interaction, geometry regression and isolated storage tests. No production deployment implied. |

## A • The historical “nine levels” question

The supplied 1544 × 825 image was grayscale mode L with all 256 codes present across the full frame. Four circular regions of radius strictly below 45 pixels were measured in map coordinates. Each row gives the center, number of distinct codes and P5, median, P95.

| Center | Codes | P5 / P50 / P95 |
|---|---:|---|
| 235, 310 | 14 | 107 / 113 / 117 |
| 514, 506 | 30 | 155 / 163 / 181 |
| 940, 481 | 23 | 157 / 169 / 176 |
| 1360, 499 | 20 | 166 / 175 / 181 |

The first region used only 10 units between P5 and P95. Mapping all 255 intervals linearly onto 6 mm gives approximately 0.235 mm for that span. Nine is not a model limit. The count depends on region and processing. The private image is deliberately omitted.

## B • Resolution study on the first photograph

Historical protocol used the full 1544 × 926 photo, four silhouettes, five predictions, circular references, gain 0.6, offset zero, level 0.66, contrast 0.78, threshold 0.22, radius 20 px, texture 0.29 mm and relief 6 mm. Only the earlier alignment to the supplied map removed 90 px at the top and 11 below. Never transfer that crop to another image.

The regions were ellipses represented by center x, center y and radii x, y. The four tuples were (274,410,123,136), (522,598,114,121), (944,580,154,166) and (1344,580,128,121). They are analysis regions only. D is the height difference between 16-bit exports in mm. R subtracts a Gaussian-smoothed copy of D with sigma 10 px. The following statistics use absolute values over the union of the ellipses.

| Small comparison | D median | D P95 | R median | R P95 |
|---|---:|---:|---:|---:|
| 518 vs 770 | 0.0535 | 0.1726 | 0.0056 | 0.0437 |
| 770 vs 1036 | 0.0489 | 0.2137 | 0.0069 | 0.0530 |
| 518 vs 1036 | 0.0842 | 0.3165 | 0.0105 | 0.0746 |

Broad volumes accounted for much of the difference, including a change in shadow on the right. Difference magnitude is not a quality score. The earlier implementation rounded axes separately to multiples of 14. Later versions use padding, so exact numerical reproduction is not expected.

## C • P1S simulation

Small 518 was the baseline. Plate approximately 100 × 60 mm, 2 mm base, 6 mm relief, 501 × 301 grid and 0.20 mm nominal pitch. The model approximated a track with a Gaussian footprint of width 0.42 mm at half maximum and sampled internally at 16 points/mm. Flat orientation filtered in-plane and quantized Z. Upright orientation filtered horizontally and sampled rows according to layer height. The explored layers were 0.08, 0.12 and 0.20 mm.

At 0.12 mm layers, R removes a smooth component with sigma 0.65 mm after simulation. All values below are millimetres over the same face regions.

| Orientation | Compared with Small 518 | Median absolute D | P95 absolute R |
|---|---|---:|---:|
| Flat | Small 1036 | 0.1200 | 0.1077 |
| Flat | Base 518 | 0.0000 | 0.0986 |
| Upright | Small 1036 | 0.0836 | 0.0696 |
| Upright | Base 518 | 0.0444 | 0.0446 |

A zero median can coexist with visible eye detail. A small change on a flat plate may move a whole layer boundary. Upright printing changes the quantized axis and can introduce overhangs. Toolpaths, cooling, gloss, supports and vibration were not simulated. The docs/simulation.log in the full bundle file retains aggregates. Residual columns give P50, P90 and P95. IDs 0, 1, 2 are Small 518, Small 1036 and Base 518. Overhang rows count positive advances above 0.21 and 0.42 mm as fractions within face regions and then across the scene, followed by maxima. They do not predict failure probability.

## D • Second image and the 512 request

A 640 × 640 photo used two foreground silhouettes. Global and Individual were compared, including Individual thresholds 0.22 and 0.95. The higher threshold reduced a top border. The hair was distinct, with teeth and one ear edge still worth checking. These were shaded previews. An active 512 input with temporary padding was tried. The user clarified that 512 was shorthand for 518. Keep the standard presets.

## E • Geometry checks

V12 Base 518 CPU tests used 480 × 640, 640 × 360, 640 × 80 and 40 × 640 crops. Active inputs were 518 × 691, 921 × 518, 2044 × 256 and 128 × 2044 respectively. Separate STL tests included EXIF rotation of 4011 × 1277 inputs. Very tall images can preserve the correct proportions yet exceed the print bed.

---

# 04 • Numerical pipeline and geometry

Common code lives in PhotoSculpt-Mac/app and PhotoSculpt-Cloud/backend. Function names apply to both unless specified.

## Representations

| Stage | Convention |
|---|---|
| Editor | Normalized x to the right, y down, range 0–1. Reference radius relative to the short side. |
| PIL | Size (w,h). Crop (left,top,right,bottom), with exclusive upper bounds. |
| NumPy | [y,x]. RGB channels last. Boolean masks. |
| PyTorch | [1,3,H,W], normalized float32 input. Use predicted_depth[0]. |
| Layer | (box, raw, mask), with raw and mask matching. The first entry is the whole frame. |
| Relief | z in 0–1. Larger means closer. Top height in mm = base + relief × z. |
| Final PNG | Single channel, nearest integer in 0–65535. Base thickness is excluded. |

## 1. Orientation

Apply ImageOps.exif_transpose before recording the original ratio. Fit the working image inside 2048 × 2048. Compute on this image but derive physical proportions from the original. See main.run locally and pipeline.calculate in the cloud. Browser zoom, model input, exported pixels and mesh pitch are separate quantities.

## 2. Masks and context

engine.crop rounds x × (w−1) and y × (h−1). Extend bounds by about 12% of the larger selection dimension, at least 4 px, then intersect with the frame. The binary mask requires 64 pixels. Outside the polygon, distance to the mask drives a gradual blend toward median interior RGB. Ramp length is max(4 px, 5% of the crop short side). Interior pixels remain original. Map mode reads PNG values from the crop directly.

## 3. Depth Anything V2

model.active_size uses scale = min(resolution / min(w,h), 2044 / max(w,h)). Round active dimensions to pixels, at least 1 each. model.input_size pads to multiples of 14 with at least 56 per axis. Replicate edge pixels on both sides. Resize input bicubically. Divide by 255, subtract RGB means (0.485,0.456,0.406) and divide by (0.229,0.224,0.225). Remove padding before bilinear resizing back to crop size.

Local predict combines these phases. Cloud prepare, forward and restore split the work. install_models.py pins revisions and checksums. If changing checkpoints verify sign and scale by checking nose protrusion and background recession.

## 4. Global and Individual

scene.scene normalizes the full map from percentiles 1 and 99.9 to 0–220. It uses Gaussian filtering, an optional depth ramp and bounded detail. In Global with foreground false, gate equals 1. Otherwise cut controls the ramp over 26 units. The near end of the global surface is around 0.56 with local deviations. The entire 0–1 interval need not be occupied.

Individual computes distance transform d per mask. Set s = max(0.65, short working scene dimension / 825). This filter scale is independent of model input size. The core is d > min(28s, 0.45 × max(d)). Estimate P5 and P95 on the core. Extend the nearest interior depth into the exterior before filtering to prevent boundary contamination. Near-constant maps receive a divisor guard.

Clamp normalized local values and multiply by 34. Approximate a smooth surface by repeating 2G(r) − G(1.414r) at radii 12, 9, 6, 4 and 3 times s. Limit each result to ±1.1 from the normalized input. Fine, medium and broad filters use sigma 3.1s, 11s and 27s. Band differences pass through tanh and fade near the edge. No facial parts are identified.

For processed depth u and reference region R, the local value is

```text
v = level + offset + (gain / 0.6) × (u − median(u[R]))
```

R is the core or the intersection between a reference disk and the mask. Explicit references require 32 pixels. Gain zero produces a constant selection before texture and blending. Clipping, overlaps, seams and texture can subsequently move the final median.

## 5. Direct transitions in join_neighbors

1. Write visible ownership into owner. Zero means global scene. Last mask wins.
2. Mark both sides of horizontal or vertical contacts between distinct positive owners. Diagonal touching alone does not count.
3. Return unchanged at radius zero. Otherwise dilate ceil(radius)−1 iterations through positive owners only.
4. Update only that band. Each step weights the current height and the four neighbors by 0.2 each. Person pixels outside the band are fixed. A missing neighbor across background contributes the current height. No global height enters the solve.
5. Apply approximately 0.4 × radius² iterations, minimum one. At junctions several people may participate. Runtime scales with band area times the iteration count. Profile this before blaming model inference for slow sliders at radius 100.

The guarantee applies before RGB engraving. Color filters see the full photograph and may emphasize a genuine color boundary even when depth is smooth.

## 6. Classic

engine.compose computes percentile limits for each selection. Subtract the lower bound, divide by the span and clip to 0–1. A nearly zero span returns 0.5 and a warning. When keep is on, normalize visible background independently and extend nearest visible pixels under soft edges. Optional bands and detail apply filtered enhancement. Gain is used directly without Individual's divisor. Warn when more than 1% of local values are out of range. Feather blends with the underlying surface using distance to the edge. Do not copy this behavior into Individual.

## 7. Texture and light

scene.texture uses RGB in 0–1. Approximate luminance weights are 0.213, 0.715 and 0.072. A difference of Gaussian luminance filters isolates intermediate detail. The norm of chroma differences at two scales captures equal-brightness boundaries. A tanh limits amplitude. scene.engrave attenuates texture near low areas and adds the result times amount / relief. This keeps 0.29 mm a physical limit even when relief changes. Shadows can become depressions.

scene.illuminate computes gradients, directional shading and cavity darkening. A dark stripe can indicate a steep slope rather than a gap. Inspect the numerical PNG. Lighting changes should not change STL.

## 8. Closed solid

solid.grid uses at least three points per axis. Above 1,600,000 requested points it increases pitch by binary search. Physical height is width times original H/W. Resize bilinearly and reverse the rows for STL Y. Triangulate each top cell, add walls and a bottom fan to the center at Z=0. With P = 2(nx−1)+2(ny−1), the triangle count is 2(nx−1)(ny−1)+3P.

solid.binary writes little-endian float32 normals and vertices and checks degeneracy and positive oriented volume. File size is 84 + 50 × triangle count bytes. STL units are implicit. Import in mm. A closed mesh may still contain features too fine for a particular printer. Pitch is independent of layer height.

---

# 05 • Code map and API

| Responsibility | Local under PhotoSculpt-Mac | Cloud under PhotoSculpt-Cloud |
|---|---|---|
| Page and controls | app/web/index.html | frontend/index.html |
| State and drawing | app/web/app.js | frontend/app.js |
| Snapping | app/web/snap.js | frontend/snap.js |
| Transport | fetch in app.js | frontend/cloud.js and generated config.js |
| API | app/main.py | backend/main.py and backend/pipeline.py |
| Heights and mesh | app/engine.py, scene.py, solid.py | backend/engine.py, scene.py, solid.py |
| Model | app/model.py, install_models.py | backend/model.py, install_models.py |
| Runtime | app/common.sh and four launchers | backend/modal_app.py, deploy.command, verify.command |
| Tests | app/test_* | tests/ and shared checks/ |

Both trees use identical Python module names. Isolate processes to prevent sys.modules from silently reusing the wrong implementation. When changing a control, check HTML, cfg, range, the Pydantic schema, numerical functions and tests in both editions.

## Local

The frontend launcher starts the backend when necessary. One Uvicorn process serves the UI and API at http://127.0.0.1:8797. GET /health returns photosculpt-mac-v15. Keep runtime-v11 and .v11-ready for installation compatibility. A lock serializes numerical work. infer immediately returns a preview and token. A new calculation in any tab replaces the last session. prepared caches intermediate Individual components. Contrast changes invalidate them. One active model stays loaded until switching. MPS is attempted on Apple Silicon with fallback for supported errors. Set RELIEF_CPU=1 when starting the backend from Terminal for diagnosis.

## Cloud

1. The browser sends POST /api directly to Modal. Vercel serves static files. Check the generated site/config.js in the deployment directory.
2. The CPU web function validates origin, X-Relief, size and schema. On infer it atomically reserves a daily quota slot, issues an expiring random token and calls prepare_job.spawn.
3. The CPU job reads the image and prepares masks and tensors. For photos predict_batch.remote_gen receives a model name and a list. Only predict_batch requests a T4. It loads the model and performs one forward pass per tensor in sequence.
4. CPU restores dimensions and reports progress. It saves each layer separately in Modal Dict, then metadata and ready status. Imported maps bypass inference.
5. Browser polling intervals increase from about 1.1 to 3 seconds. On ready, the client asks for preview without sending the photo again. Each preview or export retrieves saved layers and recomposes on CPU. The local prepared cache is not retained between cloud calls.
6. Access expires 1,800 seconds after submission. Purge runs every five minutes while operational. Interrupted service can delay cleanup. Input photos are job arguments and may be subject to provider retention.

Maximum containers are one GPU, two preparation and two API. Timeouts are 420 seconds for inference, 900 for preparation and 145 for HTTP. Infrastructure timeout can leave status stale. There is no automatic cloud CPU inference fallback.

## Requests

POST /api uses application/json and X-Relief set to 1. Cloud checks Origin. Send raw base64 without a data URL prefix. Replace the sample image placeholder. Two rectangular contours are illustrative.

```json
{
  "action":"infer", "mode":"photo", "image":"PHOTO_BASE64",
  "network":"base", "resolution":518,
  "contours":[[[0,0],[0.5,0],[0.5,1],[0,1]],[[0.5,0],[1,0],[1,1],[0.5,1]]],
  "settings":{
    "pipeline":"individual",
    "people":[{"gain":0.6,"offset":0,"anchor":[0.25,0.42,0.06]},
              {"gain":0.6,"offset":0,"anchor":[0.75,0.42,0.06]}],
    "foreground":false,"feather":8,"amount":0.29,"level":0.66,
    "contrast":0.78,"cut":0.22
  },
  "width":100,"base":2,"relief":6,"pitch":0.2
}
```

Cloud initially returns token and expires in Unix seconds. Only the cloud API supports this next request.

```json
{"action":"status","token":"RECEIVED_TOKEN","settings":{"people":[]}}
```

States include queued, running, ready and failed. Progress may include label, done and total. For preview, png and stl replace action, include the token, preserve settings and dimensions, and omit image, rgb and contours. The server does not retain every control value. Different defaults can make exports disagree with previews.

| Response | Contents |
|---|---|
| Local infer and both previews | JSON with info, token, warnings, shape in H,W order and base64 png and lit previews. Gray preview is 8-bit. |
| png | Binary 16-bit grayscale PNG at working size. |
| stl | Binary model/stl. Potentially much larger than the photo. |
| Cloud GET /health | JSON with version 13 and origin. This does not test the GPU. |

The UI starts at level 0.66, amount 0.29 and relief 6. Python defaults are 0.55, 0 and 4. Set them explicitly for API comparisons. Unknown fields are rejected. Contours support 3–2,000 points each, normalized coordinates, up to 12 people. Provide people in matching order. For Global use empty lists. Legacy exact and blend modes are internal compatibility paths.

Width range 10–500 mm, base 0.5–20 mm, relief 0.1–35 mm and pitch 0.08–1 mm. Request cap 66,000,000 bytes. UI file limit 24 MB each, decoded image limit 25 MP. X-Relief is a marker, not a password. Keep session tokens out of URLs and reports.

The deployment script reuses a saved Vercel project name and the fixed Modal application. Different Macs deploying into the same workspace can overwrite backend configuration for one another. Inspect the active account and origin before publishing. Do not use deployment as a routine offline test.

---

# 06 • Release checks and print protocol

Run from the root with a dedicated Python 3.12 environment and Node. Installing test dependencies requires internet access. Tests themselves need no private images, cloud credentials or model weights. Existing users with little disk space can skip this developer setup.

```bash
python3.12 -m venv .venv-tests
source .venv-tests/bin/activate
python -m pip install -r PhotoSculpt-Cloud/tests/requirements.txt
(cd PhotoSculpt-Mac/app && python -m unittest && node test_snap.cjs)
(cd PhotoSculpt-Cloud && PYTHONPATH=backend python -m unittest discover -s tests)
(cd PhotoSculpt-Cloud && node tests/test_snap.cjs && node tests/test_web.cjs)
python checks/parity.py
python checks/storage_test.py
```

See checks/validation.log. Node drawing tests simulate the DOM. Cloud API tests use fake storage and inference. A T4 label in this test describes the configured target only. The storage test creates an isolated home, simulates the macOS disk check and inactive server and uses a real uv executable if available. It cannot verify Finder permissions.

## Parity

checks/parity.py builds a synthetic 16-bit PNG, RGB texture and two touching selections. Separate processes run Global, Individual at 0, 8 and 20 px, and Classic. It compares PNG and STL checksums for every pair and confirms different radii produce different heights. Results are in checks/parity.log. This checks CPU processing and serialization in one environment. It bypasses neural inference. PNG compression can differ across libraries, so inspect decoded arrays before treating mismatched hashes as a numerical regression. Check geometry and normals before replacing baselines.

## Invariants

- Map mode invokes no model. Global photo uses one prediction. Individual uses N+1 in one cloud batch. References, sliders and exports must reuse depth.
- At radius zero keep exact ownership. Changing global depth cannot affect an actual contact before texture. A one-pixel background gap remains a gap. Last selection wins at overlaps.
- Verify portrait, landscape, square, 8:1, 1:16 and EXIF-rotated input. Use asymmetric shapes to catch mirroring.
- STL needs finite vertices, positive volume, paired opposite edges and Euler characteristic 2 for a rectangular solid. Verify physical dimensions in the slicer.
- Two cloud sessions cannot overwrite each other. Expired and invalid tokens should fail without exposing image data.
- Verify active library and model folders remain intact after cleanup. Closing the storage report or declining either action must make no changes.

## Hardware checks

On Mac record the actual device, resolution, initial and repeated inference time, and memory pressure at 1036. On cloud, after an authorized deployment run verify.command. It uses one job and real resources. Inspect predict_batch in Modal. Try two selections, adjust contrast five times and export PNG and STL. GPU call count should remain constant during those adjustments. Record cold and warm timings separately and read actual provider usage.

Start cross-device comparisons with Global to eliminate drawing variance. Then use identical normalized contours, anchors and explicit parameters via a test client. The UI does not yet save editable projects. Do not share browser traffic dumps containing photos or tokens.

## Proposed physical experiment

1. Hold source, contours, references, lighting, 100 mm width, 2 mm base, 6 mm relief and 0.20 mm pitch fixed. A 1544 × 926 image produces a plate roughly 60 mm tall.
2. Compare Small 518 against Base 518. Then compare Base 518 against Base 1036 if justified. Change one variable at a time.
3. Separately compare RGB 0 and 0.29 mm and transition radii 0, 8 and 20. Use descriptive export names.
4. For economical tests crop identical areas from completed plates at 1:1 scale. Enlarging the crop to 100 mm would change the experiment.
5. In Bambu Studio check dimensions, orientation, islands and overhangs under noses and chins. Try two flat samples with identical filament, 0.4 mm nozzle and 0.12 mm layers. Try upright only after checking stability and toolpaths. This is a proposed test, not a validated printer profile.
6. Photograph samples at identical angles with oblique light from two directions. Inspect at ordinary viewing distance first. Show the full result and a matched close-up. Stronger shadows need not mean better likeness.

Score likeness, eyes, hair separation, mouth, neck continuity and seams independently from 1–5. Add print time, supports, material and defects. Record improvements visible only under magnification before changing recommended presets.

---

# 07 • Troubleshooting and next work

| Symptom | First check and action |
|---|---|
| Diffuse faces | Check the source bit depth. Compare Depth and Shaded relief, then RGB 0 and 0.29. Restart from the original photo and compare Global with anchored Individual. |
| Hair merges into the forehead | Check for color contrast. Increase texture gradually while watching teeth and glare. |
| Teeth or glasses protrude | If zero texture removes the effect, reduce RGB texture before altering facial amplitude. |
| Shadow on one face | Inspect the outline, depth distribution and reference circle. Move the circle off an edge and compare Global. |
| Black line between people | Inspect gaps with radius and texture at zero. Redraw with automatic snapping and compare 8 px. Classic blends differently. |
| Radius does nothing | Check for two horizontally or vertically adjacent masks in Individual. A one-pixel gap prevents blending. |
| Imported relief appears inverted | Inspect the input convention. Invert externally only if needed. No dedicated inversion control exists. |
| Plate looks compressed | Check units, original H/W and slicer dimensions. Base plus relief is the possible maximum. |
| Sliders lag | Check for preview requests only. Profile Dict transfers, filtering and join_neighbors. Reduce radius for comparison. |
| Local session expired | Another tab calculated or the backend restarted. Recalculate in the active tab. Export before replacing a project. |
| Old labels appear | Stop the old backend, start the new launcher and refresh. Check for Mac 15. For cloud check the deployed production version. |
| Low disk | Review the storage guide. Never remove runtime-v11 based on its name. |
| Cloud 403 or CORS | Compare /health origin, stable production domain and generated site/config.js. Leave origin checks enabled. |
| Cloud 410 or 429 | 410 means results unavailable or expired. 429 indicates the daily quota. Check usage and midnight UTC reset. |
| Stalled cloud job | Inspect prepare_job, predict_batch, model downloads and GPU image. Use synthetic verification if authorized and budgeted. |
| Deployment failed midway | Check Modal even if Vercel did not finish. Stop the service if unintended. |

## Candidate next steps

These are discussion topics rather than approved changes.

1. Establish actual GPU cost and timing for four people, separating startup from repeated work. Compare against M1.
2. Consider a versioned project file with original dimensions, orientation, model, resolution, polygon order, anchors, settings and physical size. Exclude session keys. Discuss embedding the photo versus requesting it again.
3. Measure CPU latency before adding caches. Any cache must be scoped per session and expire with it. Keep slider work off GPU unless the design changes explicitly.
4. Compare physical 100 mm samples before adopting larger models. Investigate glare only when reproducible across subjects and prints. Keep zero texture available.
5. Before wider access discuss authentication, per-user limits, export throttling, budgets, stalled jobs and voluntary deletion. Recheck model and hosting terms for commercial use.
6. Consider sharing numerical code only if both editions remain independently distributable.

## Experiment record

Copy these fields into a new entry. Preserve historical results.

- Date, author, version, question and hypothesis
- Single changed variable and baseline
- Anonymous input description, dimensions and orientation
- Mode, model, resolution, contours, ownership and references
- Level, gain, offsets, radius, contrast, texture, threshold and clip values
- Width, base, relief, requested pitch and actual pitch
- Platform, actual device, cold and warm time, memory and cost
- Numeric result, visual observation and user feedback
- Material, nozzle, layer height, orientation, print time and defects if printed
- Decision, rejected alternative, reason and condition for revisiting
- Test added, files changed and unresolved issues

Update the handoff, run the relevant checks and regenerate CONTEXT-AI.md using python checks/context.py. Exclude private media, secrets, session tokens, deployment state, virtual environments and downloaded weights from the archive.

---

# 08 • Managing storage on a Mac

## What remains after installation

The ZIP is mostly code. The installed software lives outside the extracted folder. In Finder press Command+Shift+G, paste the following path and press Return.

```text
~/Library/Application Support/PhotoSculpt
```

| Item | Purpose | What to do |
|---|---|---|
| runtime-v11 | Active Python environment shared by the Mac launchers from V11 through V15. Includes PyTorch, Transformers, NumPy, SciPy, Pillow, FastAPI, Uvicorn, Pydantic, safetensors and their dependencies. | Keep. The name is a compatibility identifier, not evidence of an unused installation. |
| python | Managed Python 3.12 interpreter used by the virtual environments | Keep. Removing the interpreter can break both the app and deployment tools. |
| models/small | Small weights, 99,173,660 bytes plus configuration | Keep for offline inference. |
| models/base | Base weights, 389,916,980 bytes plus configuration | Keep for offline inference. |
| cache | Application-specific uv package cache, potentially shared by the local installer and deployment setup | Can be cleared with option 1 while installation and deployment are idle. |
| uv-0.8.22 and .v11-ready | Installer utility and installation marker | Keep. The marker is tiny. |
| deploy-photosculpt | Separate deployment environment, Node, Vercel CLI, generated static site, project name and backend address | Present if deployment was attempted. Keep if maintaining a deployment. Deleting it can lose the project mapping and will not stop cloud billing. |

Files shown by du are estimates. macOS can share physical blocks between files, so the change in free space can be smaller than a folder size. Check the Mac itself before and after cleanup. The archive cannot report your actual disk use.

## A safe order of operations

1. Save exported files and stop any old backend using Control+C. Wait until installation and deployment have finished. Open 4 Storage.command. Its initial report is read-only. You can press Return to leave.
2. To clear the dedicated package cache, choose 1, check the displayed path and type CLEAR. It runs the installation's own uv cache clean with an explicit directory. Do not point it at another folder. The script refuses symlinks at the app root, uv executable and cache. It never uses the force option. A small directory or lock file may remain.
3. If you ever ran an older edition using start.sh, choose 2. In the folder picker select the old folder containing start.sh itself. The scanner checks known scripts, source files, pyvenv.cfg and the installation marker. It prints the .venv size. Only type MOVE if this is a retired copy and nothing personal is stored inside that environment. Cancel with Return. Repeat only for other retired copies. If you used only numbered .command launchers, skip this step.
4. Check that the current version still starts and renders. In Finder, inspect Trash and remove just the matching PhotoSculpt-legacy-venv item to reclaim space. Moving to Trash alone does not free the space. Before permanent removal you can restore the item manually to the original project and rename it .venv. Press Command+Shift+period in Finder to see hidden items. Starting an older copy again can recreate its libraries.
5. Review your own downloaded ZIPs, old source copies and large exported STLs separately. Preserve personal photos, project edits and results. The storage script never scans all of Downloads or removes exports.

If macOS denies Trash access or the folder is on a different drive, inspect the chosen retired project in Finder. Move only its verified .venv to Trash manually if appropriate. Leave unidentified folders alone. The utility deliberately avoids system Python, other applications, shared pip caches, shared Hugging Face model caches, npm caches and credentials.

## Reinstallation and temporary space

Closing the app releases working memory. Libraries and models stay installed between launches. The old installers removed the uv download archive after successful extraction but kept downloaded package caches. V15 requests temporary caching and independent installed copies for uv pip install. The next install may need to download packages again. The installer still requires working disk space while downloading and unpacking. This change does not clear an older cache retroactively. Model files are verified by checksum and reused when valid. Stopping a download may leave a partial file. Retry installation when there is sufficient space.

If your current launchers work, simply start the newer frontend. The application does not need a new Python environment for English labels or frontend changes. For an independent check, this read-only Terminal command lists the visible components.

```bash
du -sh "$HOME/Library/Application Support/PhotoSculpt/"*
```

For the cache command's behavior see [uv caching documentation](https://docs.astral.sh/uv/concepts/cache/).

Existing Mac installations keep using ~/Library/Application Support/AtelierRelief when its .v11-ready marker exists and the new runtime is not installed. Use that path for the disk checks above. Leave this folder in place.
