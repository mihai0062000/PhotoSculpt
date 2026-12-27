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
