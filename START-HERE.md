# PhotoSculpt • Start here

The Mac and cloud editions share an English editor and the same relief calculations. This bundle contains source code, launchers, guides, historical measurements and tests. It contains no personal photos, model weights, login credentials or private deployment settings.

**Already running the Mac edition from V11–V15?** Save your exports, stop the old server with Control+C, open the new PhotoSculpt-Mac folder and double-click 3 Run Frontend.command. Reload the page if needed. The header should say PhotoSculpt · Mac. Skip installation if your existing setup works.

**Low on disk space?** Open 4 Storage.command in the same folder. It displays sizes before offering any changes. Read the [storage guide](docs/08-storage.md) before removing files. Keep runtime-v11, python and models.

**First installation?** Follow the [Mac instructions](PhotoSculpt-Mac/README.txt). To publish, read the [cloud guide](PhotoSculpt-Cloud/README.md) first. Deployment is optional and can incur charges.

## New sessions

Share the repository URL and the requested change. Start with [AGENTS.md](AGENTS.md) and [the consolidated project context](CONTEXT-AI.md). Use current main for implementation details.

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
- [Production deployment and rollback](docs/deployment.md)

Run `python checks/context.py` from the repository root after changing AGENTS.md, the numbered chapters or docs/deployment.md.
