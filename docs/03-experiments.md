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

A zero median can coexist with visible eye detail. A small change on a flat plate may move a whole layer boundary. Upright printing changes the quantized axis and can introduce overhangs. Toolpaths, cooling, gloss, supports and vibration were not simulated. The [simulation.log](simulation.log) file retains aggregates. Residual columns give P50, P90 and P95. IDs 0, 1, 2 are Small 518, Small 1036 and Base 518. Overhang rows count positive advances above 0.21 and 0.42 mm as fractions within face regions and then across the scene, followed by maxima. They do not predict failure probability.

## D • Second image and the 512 request

A 640 × 640 photo used two foreground silhouettes. Global and Individual were compared, including Individual thresholds 0.22 and 0.95. The higher threshold reduced a top border. The hair was distinct, with teeth and one ear edge still worth checking. These were shaded previews. An active 512 input with temporary padding was tried. The user clarified that 512 was shorthand for 518. Keep the standard presets.

## E • Geometry checks

V12 Base 518 CPU tests used 480 × 640, 640 × 360, 640 × 80 and 40 × 640 crops. Active inputs were 518 × 691, 921 × 518, 2044 × 256 and 128 × 2044 respectively. Separate STL tests included EXIF rotation of 4011 × 1277 inputs. Very tall images can preserve the correct proportions yet exceed the print bed.
