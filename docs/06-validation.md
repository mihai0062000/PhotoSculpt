# 06 • Release checks and print protocol

Run from the root with a dedicated Python 3.12 environment and Node. Installing test dependencies requires internet access. Tests themselves need no private images, cloud credentials or model weights. Existing users with little disk space can skip this developer setup.

```bash
python3.12 -m venv .venv-tests
source .venv-tests/bin/activate
python -m pip install -r AtelierRelief-V13/tests/requirements.txt
(cd AtelierRelief-Mac/app && python -m unittest && node test_snap.cjs)
(cd AtelierRelief-V13 && PYTHONPATH=backend python -m unittest discover -s tests)
(cd AtelierRelief-V13 && node tests/test_snap.cjs && node tests/test_web.cjs)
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
