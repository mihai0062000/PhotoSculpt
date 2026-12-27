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
