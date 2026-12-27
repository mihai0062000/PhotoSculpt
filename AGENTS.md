# Repository workflow

Use a fresh branch from current main and a dedicated pull request for each independent change. Keep fixes for that change on the same PR. Never push directly to main. Leave merging to the maintainer unless explicitly asked to merge. Run the tests listed in .github/workflows/photosculpt.yml. Production is released automatically from main. Do not deploy from pull requests. Keep credentials, photographs and model weights out of Git.
