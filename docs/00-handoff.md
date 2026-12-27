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

The local line originated in V12. Real CPU inference was performed, including extreme image ratios. The user reported that the local app appeared to work. A controlled M1 timing study is still missing. V13 introduced separate cloud functions and session storage. The new processing path ran locally with real Base weights on CPU. The original deployment experiments used substitutes. Later, [PR #1](https://github.com/mihai0062000/PhotoSculpt/pull/1) introduced automatic production releases. [PR #2](https://github.com/mihai0062000/PhotoSculpt/pull/2) set the website title to PhotoSculpt. Both production jobs passed. The release checks verify connectivity and served files. Live GPU inference quality and actual cost require separate measurements.

V14 added automatic edge tracing, click-level undo and optional background filtering. V15 adds English throughout, a Mac storage report and targeted cleanup, plus temporary package caching for new uv package installations. The current model and geometry logic is inherited from V14. Folder names and service identifiers remain stable for compatibility.

The two editions produce matching synthetic PNG and STL output in the parity test. This bypasses neural inference. No family photos or their depth maps are included. Ask for the original photo if a real visual comparison is needed.

## Where to resume

Follow AGENTS.md for the release workflow. The production URL retains the original atelier-relief hostname. Look up current PRs and workflow runs in GitHub. Run verify.command only for an explicitly requested live inference test with the appropriate local settings. It consumes one calculation. Keep proposed features separate from approved work.
