ATELIER RELIEF • Apple Silicon Mac

Upgrading from a working V11–V15 installation
Save your exports. Stop the old backend with Control+C in its Terminal window. Double-click 3 Run Frontend.command in this new folder. Reload the browser if necessary. You should see Atelier Relief · Mac. Existing models and Python libraries are reused. Do not run Install for every update.

First use
1. Open AtelierRelief-Mac in the repository. Keep the four command files next to the app directory.
2. Double-click 1 Install.command. This downloads uv, Python 3.12, required packages and the verified Small and Base weights. The weights alone total about 489 MB. Wait for the completion message.
3. Double-click 3 Run Frontend.command. It starts 2 Run Backend.command if needed and opens http://127.0.0.1:8797. If macOS asks about the second script, open the backend separately first. The launchers are unsigned. Review scripts before allowing them in Privacy & Security. Leave system security enabled.
4. Choose RGB photo, Small or Base and a preset. Load an image and click Calculate depth. Export the result before closing the page. One local session is supported. A second calculation in another tab replaces it.
5. Press Control+C in the backend Terminal to stop the server. Closing the browser alone does not stop it.

Storage
Open 4 Storage.command to review disk usage. Return exits without changes. Option 1 offers to clear only the application-specific uv cache. Option 2 checks an old start.sh project containing a private .venv. Only MOVE sends that environment to Trash. Never select the current runtime for removal. Read ../docs/08-storage.md. Storage review works without installing V15.

The local app uses the installed models offline. MPS indicates Apple Metal acceleration. CPU fallback is available. The cloud edition is separate and optional. For controls see app/README.md.
