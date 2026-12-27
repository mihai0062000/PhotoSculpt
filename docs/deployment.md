# Automatic production releases

Open one PR per independent change. Keep the GitHub Actions workflow as the only production deployer. A separate Vercel Git integration could publish the empty config.js before the backend is ready. This workflow targets an existing static Vercel project with the default root directory and production domain. It deploys the Modal app named photosculpt in the token's default environment. If the previous app has a different name, stop it manually after verifying the new app.

## One-time setup before merging the first PR

Use the repository owner's Mac. With [GitHub CLI](https://cli.github.com/) installed, check out the PR branch in GitHub Desktop, review Configure GitHub.command and double-click it. The script signs in using gh if necessary, adds an active main ruleset if missing, and prompts for the production URL and five values. It lists rule types and checks secret names. It cannot verify token validity until deployment. Do not send tokens in chat or commit them.

| GitHub setting | Source |
| --- | --- |
| RELIEF_ORIGIN (Actions variable) | Exact production origin such as https://photosculpt-example.vercel.app without a path or trailing slash |
| MODAL_TOKEN_ID and MODAL_TOKEN_SECRET | Create a dedicated deployment token in [Modal](https://modal.com/settings/tokens) for the workspace with T4 access |
| VERCEL_TOKEN | [Vercel access token](https://vercel.com/account/tokens) scoped to the owner of the production project |
| VERCEL_ORG_ID | Team ID in Vercel team settings or orgId from the linked site's .vercel/project.json |
| VERCEL_PROJECT_ID | Project ID from Vercel project settings or projectId in the same JSON file |

To configure manually use [Actions secrets](https://github.com/mihai0062000/PhotoSculpt/settings/secrets/actions), [Actions variables](https://github.com/mihai0062000/PhotoSculpt/settings/variables/actions) and [rulesets](https://github.com/mihai0062000/PhotoSculpt/settings/rules). Require a PR on main, zero additional approvals for a solo owner, no bypass, no force pushes or deletion, and the up-to-date PhotoSculpt tests check from GitHub Actions. Verify rules are active before merging. Only grant write access to people trusted with production.

## Verification and rollback

Review the PR test result before merging. Watch [Actions](https://github.com/mihai0062000/PhotoSculpt/actions) after merge. Tests run without provider secrets. The production job serializes releases, skips superseded commits, deploys Modal, checks health and CORS, writes the returned endpoint into a temporary frontend directory, deploys to Vercel and verifies the live files. Production can incur charges. The checks send no photos and run no prediction.

If Vercel fails after Modal succeeds, the new API can remain live with the previous frontend. Keep API changes backward compatible. Correct settings and run PhotoSculpt from Actions on main, or revert through a new pull request. Never paste secrets into a workflow or logs.
