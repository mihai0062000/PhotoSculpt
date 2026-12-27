# 01 • From a photo to a test piece

Hover over a setting or select its question mark to see how it affects the result. Press Escape to dismiss help. Per-person controls appear after closing a contour.

Select **Default** beside a slider to restore only that setting. The button is disabled at its original value. Offset and Amplitude reset only for the selected person. When a preview is available it updates automatically.

## Rotate the shaded relief

Choose **Shaded relief** after calculating depth. Drag horizontally or vertically with a mouse or one finger to rotate the surface, sides and back. Focus the canvas and use the arrow keys for 5° steps. The scale stays fixed while rotating. Corners may extend beyond the preview. **Reset view** restores the original shaded image and Fit zoom. Crop opens in the front view.

Rotation runs locally in the browser. The mesh samples the current 8-bit preview and uses the print width, aspect ratio, base and relief height. It uses fewer points during motion, then refines the view on release. The lighting and mesh are approximate. Rotation leaves the crop, depth data, 16-bit PNG and STL orientation unchanged.

## Remove an unwanted border

1. Calculate depth in any mode, then choose **Crop**. The frame opens on the full shaded relief.
2. Drag the top handle below the unwanted band or enter the number of rows to remove in **Top**. Drag corners for two edges, or drag inside to reposition the frame. Margins use processed depth pixels. Check the dimensions beside the controls.
3. Choose **Apply crop**. Depth, Shaded relief, the 16-bit PNG and the solid STL now use that same rectangle. Width stays fixed in millimetres. Trimming the sides therefore enlarges the remaining features at print scale.
4. Use **Edit crop** to revise it, **Cancel** to discard pending changes, or **Reset crop** to restore the full map without another inference. Source always shows the original image with its contours. Loading a new image or invalidating the depth calculation resets the crop.

Cropping removes geometry after depth estimation. It cannot undo any effect the border already had on the model prediction.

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
