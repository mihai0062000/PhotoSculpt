# Atelier Relief • Start here

The Mac and cloud editions share an English editor and the same relief calculations. This bundle contains source code, launchers, guides, historical measurements and tests. It contains no personal photos, model weights, login credentials or private deployment settings.

**Already running the Mac edition from V11–V15?** Save your exports, stop the old server with Control+C, open the new AtelierRelief-Mac folder and double-click 3 Run Frontend.command. Reload the page if needed. The header should say Atelier Relief · Mac. Skip installation if your existing setup works.

**Low on disk space?** Open 4 Storage.command in the same folder. It displays sizes before offering any changes. Read the [storage guide](docs/08-storage.md) before removing files. Keep runtime-v11, python and models.

**First installation?** Follow the [Mac instructions](AtelierRelief-Mac/README.txt). To publish, read the [cloud guide](AtelierRelief-V13/README.md) first. Deployment is optional and can incur charges.

## Handoff prompt

> Continue Atelier Relief in English. Read START-HERE.md, docs/00-handoff.md and docs/02-decisions.md, then inspect the relevant code. Keep the offline Mac edition working. We want recognizable monochrome reliefs from original color photos, including groups. Discuss changes to the underlying image method with me before implementing them. Keep one outline per person, direct transitions at shared edges, Global without background filtering by default, optional RGB detail and model selection in the browser. Run checks/parity.py for common processing changes. Separate actual measurements, visual preferences, simulations and untested assumptions in your report. Do not deploy, send personal photos off-device or delete files unless I ask. My next task is …

## Contents

- [00 • Product goals, preferences and status](docs/00-handoff.md)
- [01 • Editor walkthrough and controls](docs/01-editor.md)
- [02 • Design decisions and rejected alternatives](docs/02-decisions.md)
- [03 • Experiments and measurements](docs/03-experiments.md)
- [04 • Numerical pipeline and geometry](docs/04-algorithm.md)
- [05 • Architecture and API](docs/05-architecture.md)
- [06 • Tests and print protocol](docs/06-validation.md)
- [07 • Troubleshooting, roadmap and experiment record](docs/07-next.md)
- [08 • Mac storage and cleanup](docs/08-storage.md)

For a new AI session, share this repository and the prompt. If the assistant cannot open archives, start with [CONTEXT-AI.md](CONTEXT-AI.md) and provide the relevant sources separately. To update the standalone text from these guides, run python checks/context.py in the bundle root.
