# 08 • Managing storage on a Mac

## What remains after installation

The ZIP is mostly code. The installed software lives outside the extracted folder. In Finder press Command+Shift+G, paste the following path and press Return.

```text
~/Library/Application Support/PhotoSculpt
```

| Item | Purpose | What to do |
|---|---|---|
| runtime-v11 | Active Python environment shared by the Mac launchers from V11 through V15. Includes PyTorch, Transformers, NumPy, SciPy, Pillow, FastAPI, Uvicorn, Pydantic, safetensors and their dependencies. | Keep. The name is a compatibility identifier, not evidence of an unused installation. |
| python | Managed Python 3.12 interpreter used by the virtual environments | Keep. Removing the interpreter can break both the app and deployment tools. |
| models/small | Small weights, 99,173,660 bytes plus configuration | Keep for offline inference. |
| models/base | Base weights, 389,916,980 bytes plus configuration | Keep for offline inference. |
| cache | Application-specific uv package cache, potentially shared by the local installer and deployment setup | Can be cleared with option 1 while installation and deployment are idle. |
| uv-0.8.22 and .v11-ready | Installer utility and installation marker | Keep. The marker is tiny. |
| deploy-photosculpt | Separate deployment environment, Node, Vercel CLI, generated static site, project name and backend address | Present if deployment was attempted. Keep if maintaining a deployment. Deleting it can lose the project mapping and will not stop cloud billing. |

Files shown by du are estimates. macOS can share physical blocks between files, so the change in free space can be smaller than a folder size. Check the Mac itself before and after cleanup. The archive cannot report your actual disk use.

## A safe order of operations

1. Save exported files and stop any old backend using Control+C. Wait until installation and deployment have finished. Open 4 Storage.command. Its initial report is read-only. You can press Return to leave.
2. To clear the dedicated package cache, choose 1, check the displayed path and type CLEAR. It runs the installation's own uv cache clean with an explicit directory. Do not point it at another folder. The script refuses symlinks at the app root, uv executable and cache. It never uses the force option. A small directory or lock file may remain.
3. If you ever ran an older edition using start.sh, choose 2. In the folder picker select the old folder containing start.sh itself. The scanner checks known scripts, source files, pyvenv.cfg and the installation marker. It prints the .venv size. Only type MOVE if this is a retired copy and nothing personal is stored inside that environment. Cancel with Return. Repeat only for other retired copies. If you used only numbered .command launchers, skip this step.
4. Check that the current version still starts and renders. In Finder, inspect Trash and remove just the matching PhotoSculpt-legacy-venv item to reclaim space. Moving to Trash alone does not free the space. Before permanent removal you can restore the item manually to the original project and rename it .venv. Press Command+Shift+period in Finder to see hidden items. Starting an older copy again can recreate its libraries.
5. Review your own downloaded ZIPs, old source copies and large exported STLs separately. Preserve personal photos, project edits and results. The storage script never scans all of Downloads or removes exports.

If macOS denies Trash access or the folder is on a different drive, inspect the chosen retired project in Finder. Move only its verified .venv to Trash manually if appropriate. Leave unidentified folders alone. The utility deliberately avoids system Python, other applications, shared pip caches, shared Hugging Face model caches, npm caches and credentials.

## Reinstallation and temporary space

Closing the app releases working memory. Libraries and models stay installed between launches. The old installers removed the uv download archive after successful extraction but kept downloaded package caches. V15 requests temporary caching and independent installed copies for uv pip install. The next install may need to download packages again. The installer still requires working disk space while downloading and unpacking. This change does not clear an older cache retroactively. Model files are verified by checksum and reused when valid. Stopping a download may leave a partial file. Retry installation when there is sufficient space.

If your current launchers work, simply start the newer frontend. The application does not need a new Python environment for English labels or frontend changes. For an independent check, this read-only Terminal command lists the visible components.

```bash
du -sh "$HOME/Library/Application Support/PhotoSculpt/"*
```

For the cache command's behavior see [uv caching documentation](https://docs.astral.sh/uv/concepts/cache/).

Existing Mac installations keep using ~/Library/Application Support/AtelierRelief when its .v11-ready marker exists and the new runtime is not installed. Use that path for the disk checks above. Leave this folder in place.
