# PhotoSculpt

Turn a color photograph into a printable bas-relief. See [Start here](START-HERE.md) for the editor, setup, design decisions and print tests.

## Mac updates

Keep one checkout of main. Save your exports and stop the backend with Control+C. Double-click Update.command in the repository root or use Fetch origin and Pull origin in GitHub Desktop. Then open PhotoSculpt-Mac and double-click 3 Run Frontend.command. Reload the page. Models and Python packages are stored separately and reused.

The updater needs a GitHub remote named origin. If you cloned a local Git bundle, replace its origin URL with your repository URL first. The v15 tag preserves the last archive release. Cloud sources are in PhotoSculpt-Cloud. Updates do not deploy anything.

## Editor help

Hover over a control or tap its question mark. Press Escape to close the explanation. Both editions use help.js in their respective frontend directories. Keep the two copies aligned when adding controls.

## Production

Use one pull request per change. See [production setup and rollback](docs/deployment.md) before merging the first release workflow.
