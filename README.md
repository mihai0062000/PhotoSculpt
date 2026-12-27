# PhotoSculpt

Turn a color photograph into a printable bas-relief. See [Start here](START-HERE.md) for the editor, setup, design decisions and print tests.

## Continuing in a new chat

Send the repository URL and the requested change. Agents should start with [AGENTS.md](AGENTS.md) for the workflow and [CONTEXT-AI.md](CONTEXT-AI.md) for project history and design decisions.

## Mac updates

Keep one checkout of main. Save your exports and stop the backend with Control+C. Double-click Update.command in the repository root or use Fetch origin and Pull origin in GitHub Desktop. Then open PhotoSculpt-Mac and double-click 3 Run Frontend.command. Reload the page. Models and Python packages are stored separately and reused.

The updater needs a GitHub remote named origin. If you cloned a local Git bundle, replace its origin URL with your repository URL first. Cloud sources are in PhotoSculpt-Cloud. Updates do not deploy anything.

## Editor help

Hover over a control or tap its question mark. Press Escape to close the explanation. Both editions use help.js in their respective frontend directories. Keep the two copies aligned when adding controls.

## Production

Merging a tested PR into main triggers [GitHub Actions](https://github.com/mihai0062000/PhotoSculpt/actions) for [PhotoSculpt production](https://atelier-relief-5f89242ef336.vercel.app/). See [deployment and rollback](docs/deployment.md).
