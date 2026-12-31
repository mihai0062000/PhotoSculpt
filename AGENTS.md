# PhotoSculpt project instructions

A repository link and a requested change are enough to start. Work from the current GitHub main branch of [PhotoSculpt](https://github.com/mihai0062000/PhotoSculpt). Use the GitHub integration when available. Check access and the latest commit before editing. A local checkout or a prior chat can be out of date.

## Communication and context

- Speak Romanian with the maintainer. Keep code, comments, scripts, UI and documentation in English. Keep updates short and easy to read on a phone.
- Read START-HERE.md and CONTEXT-AI.md for the handoff. The latter includes the product goals in docs/00-handoff.md, decisions in docs/02-decisions.md, experiments in docs/03-experiments.md and deployment notes in docs/deployment.md. Check the relevant sources, tests and current workflow before deciding how to implement a change.
- Discuss fundamental changes to the relief algorithm with the maintainer before implementing them. For routine requested edits, carry the work through release within the access and authorization available. Questions about the product do not imply a request to change it.

## Product constraints

Preserve recognizable monochrome, printable portraits from original color photos, including groups. Keep the optional depth map input, fast Global mode with background filtering off by default, one whole-person outline per person in Individual, direct transitions at shared edges, optional RGB detail and model selection in the browser. Preserve the offline Apple Silicon M1 edition and the mobile cloud edition. Keep inference out of the browser. Never commit credentials, personal photos or model weights. Ask before sending private images off-device.

## Change and release workflow

1. Start a fresh branch from current main and open a separate PR for each independent change. Keep fixes for that change on its PR. Never push directly to main or bypass repository protections.
2. Update the relevant documentation with the change. Regenerate CONTEXT-AI.md with `python checks/context.py` when its inputs change. Run relevant tests and the checks in .github/workflows/photosculpt.yml, including checks/parity.py for shared processing. Distinguish simulations from live runs and physical print results.
3. The maintainer wants the agent to merge routine requested changes after the PR tests pass, without a manual merge step. Verify the reviewed head SHA, successful PhotoSculpt tests and mergeability. Respect any user request to pause or leave a PR open. If checks fail, investigate and fix the same PR before merging.
4. Monitor GitHub Actions for the resulting main commit. It deploys Modal first, checks the API and CORS, then publishes Vercel. Verify the Production job and live site checks at [PhotoSculpt](https://atelier-relief-5f89242ef336.vercel.app/). Do not deploy from PRs or run a second manual deployment. Follow docs/deployment.md for failures.
5. Report the PR link, tests and production status. If access or a check blocks progress, state what remains. Keep routine work possible from a phone without ZIP files, local commands or manual deployment.

## Photo sculpture acceptance

Always compare the exported photo sculpture against the finished relief STL with matching settings, crop, physical scale, view and light. At zero Face projection require exact retained front triangles. With projection enabled compare the depth change at landmarks and verify unchanged frame bounds. Check the silhouette, bottom extent, profile, rear and closed topology. Do not extend the frame downward, add a pedestal or synthesize the face. Keep private comparison images out of Git.

For each sculpture iteration test the maintainer's photo when available and a different public photo of two people. Record the public source. Keep all test photos and renders out of Git. Show three phone-friendly comparison images from different angles and omit STL attachments unless requested.
