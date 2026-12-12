#!/usr/bin/env bash
# Upload a git ref (default: master) to a Hugging Face Space (Docker SDK).
#
# One-time setup (do this yourself first):
#   1. hf auth login
#   2. Create the Space at https://huggingface.co/new-space (SDK: Docker, hardware: CPU basic)
#
# Usage:
#   ./deploy/push_to_space.sh <your-username>/<space-name> [git-ref]
#
# Ships only files tracked at <git-ref>, with README.md prefixed by the Space
# frontmatter (deploy/space_readme_header.md); the repo's own README is untouched.
# Uses `hf upload`, not `git push`: HF rejects plain-git files over 10 MB and
# models/clause_classifier.pkl is ~14 MB.

set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

SPACE="${1:?usage: $0 <user>/<space> [git-ref]}"
REF="${2:-master}"

STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

git archive "$REF" | tar -x -C "$STAGE"
cat deploy/space_readme_header.md "$STAGE/README.md" > "$STAGE/README.space"
mv "$STAGE/README.space" "$STAGE/README.md"

hf upload "$SPACE" "$STAGE" . --repo-type space --delete "*" \
  --commit-message "Deploy $(git rev-parse --short "$REF")"

echo "Uploaded. Build log: https://huggingface.co/spaces/$SPACE"
