#!/usr/bin/env bash
# Run once after cloning. Wires up the notebook-output stripping filter
# referenced by .gitattributes. Filter config is per-clone (lives in
# .git/config), so it's not committed and must be re-run on each clone.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
git config filter.stripout.clean "python3 scripts/nbstripout.py"
git config filter.stripout.smudge cat
echo "stripout filter wired up."
