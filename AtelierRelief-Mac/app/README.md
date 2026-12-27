# Atelier Relief • Mac 15

Read [the launcher guide](../README.txt) for installation and [the editor guide](../../docs/01-editor.md) for all settings. For disk space see [Mac storage](../../docs/08-storage.md).

Start with Global, Base 518, a 100 mm wide plate, 2 mm base, 6 mm relief and 0.20 mm XY pitch. The interface defaults to Small and 160 mm width. Filter background by depth is off by default. Switch to Individual and use one outline per visible person for independent alignment. Start at an 8 px transition and compare 0 and 20 px. Option-click bypasses snapping. Command+Z undoes a click while drawing.

RGB texture adds bounded fine detail. Compare 0 and 0.29 mm. RGB can also reproduce glare, shadows and patterned fabrics. Shaded relief shows continuous geometry. It does not simulate printer layers.

Only RGB photo mode runs a neural model. PNG depth map mode accepts 8-bit or 16-bit grayscale input. An optional aligned photo supplies RGB detail. Use the same width and specify any crop from the top in original pixels. Preserve the underlying 16-bit output for inspection.

Local API and model files are described in [architecture](../../docs/05-architecture.md). Run python -m unittest and node test_snap.cjs here with the test dependencies installed.
