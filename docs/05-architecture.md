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

The editors share relief-view.js. It builds an orthographic preview mesh with a closed perimeter and a flat back, using at most 180 samples on the longest side during drag and 640 at rest. The software depth buffer resolves overlapping triangles. The renderer requires no external libraries or network calls. Keep the script in both deployment file lists.

An optional top-level `crop_box` on preview, png and stl requests contains integer pixel boundaries [left, top, right, bottom] on the full processed map, with exclusive right and bottom. Each axis must retain at least two pixels. Send the rectangle on each request. Omit it to restore the full field. Composition and RGB engraving use full coordinates. Slicing precedes lighting and meshing, so the mesh has a new closed perimeter. Preview responses include full_shape in height, width order and a full_lit overview for editing when cropped.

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
