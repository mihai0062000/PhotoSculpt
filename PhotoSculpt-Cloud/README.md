# PhotoSculpt • Vercel and Modal

For automatic updates from main, follow [production setup](../docs/deployment.md). Use the Mac deployment below only for initial manual setup.

The directory name, API version 13 and fixed Modal service name preserve the deployment identity. This edition uses the English V15 editor. Updating local files does not publish them. Existing sites need a new deployment for the changes to appear.

## First deployment from Apple Silicon

1. Set up [Vercel](https://vercel.com/) and [Modal](https://modal.com/) accounts. Check usage terms and your workspace budget before deploying. Public requests can incur charges. The application has no user sign-in.
2. Extract the complete folder on an Apple Silicon Mac running macOS 13 or later. Review the unsigned scripts before allowing them under Privacy & Security. Leave system security enabled.
3. Double-click deploy.command. It sets up a separate deployment environment under ~/Library/Application Support/PhotoSculpt/deploy-photosculpt. You do not need a GitHub repository or an existing system Node installation.
4. Sign in to the provider accounts in your browser when requested. The active CLI workspace and Vercel team determine where the app runs. The first GPU image build downloads both models and verifies their checksums. It can take several minutes.
5. The script deploys the fixed Modal app photosculpt and a Vercel project whose generated name is saved locally. It checks API health, CORS and the final public configuration before opening the production site. Use that address on your phone. Preview domains are not on the allowed origin list.
6. Optionally run verify.command. This submits a synthetic 320 × 240 image, uses Base 518 and checks preview, 16-bit PNG and STL. It consumes one calculation and Modal resources. Check portrait quality separately.

## Operations

Start with Global, then try Individual with one outline per person. The browser sends the photo directly to Modal over HTTPS. Models run on the server. Images are limited to 24 MB and 25 MP each. Up to 12 contours are allowed with a combined budget of 24 million crop pixels including the full scene. Export within 30 minutes. Page reload loses the session token and drawings.

The global limit in daily-limit.txt defaults to 25 new calculations daily, resetting at midnight UTC. Accepted map jobs and attempts that later fail also count. Set it to 0 and redeploy to stop new calculations. A single job can contain 13 predictions. Status, previews and exports use CPU outside this limit. The limit cannot guarantee a zero bill.

A random session token separates results. Anyone with the token can request those results. CORS controls browser origins, not direct clients. Avoid sensitive uploads. Storage in Modal Dict includes depth, masks, derived texture and status. Access expires after 30 minutes. Scheduled deletion runs every five minutes while operational. Interrupted service can delay cleanup. Input data and infrastructure records remain subject to provider policies. Use the Mac edition for offline processing.

## Updates and shutdown

Run deploy.command again with the same accounts and Mac. Keep the saved project and api files. The deployed address is written into site/config.js in the deployment directory. The frontend/config.js template in the bundle is intentionally blank. Never copy secrets into that file.

If deployment stops after the backend step, check Modal Apps for photosculpt. To stop the service, stop that app in Modal and disable or remove the Vercel project separately. Disabling only Vercel leaves the backend reachable. If cleanup has stopped, review photosculpt-sessions in Modal Dict after finishing exports. Removing it also clears the quota counters.

For origin errors compare the final domain with /health. For inference failures inspect prepare_job and predict_batch logs. Redact session tokens, photos and credentials before reporting problems. The API contract is in ../docs/05-architecture.md. Editor controls are in ../docs/01-editor.md.

The first PhotoSculpt deployment creates new cloud resources. Earlier deployments remain independent and may still receive traffic and incur costs.
