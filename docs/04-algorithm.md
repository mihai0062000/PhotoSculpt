# 04 • Numerical pipeline and geometry

Common code lives in AtelierRelief-Mac/app and AtelierRelief-V13/backend. Function names apply to both unless specified.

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
