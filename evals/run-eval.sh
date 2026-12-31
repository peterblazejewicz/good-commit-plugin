#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
#
# Runs `claude plugin eval` billed to the eval API key. The key is set only in
# the environment of the eval command and is never printed.
# ANTHROPIC_API_KEY_PATH names a file that holds only the key.
#
# Example:
#   ANTHROPIC_API_KEY_PATH=<path> evals/run-eval.sh --case <glob> --runs 1 --ablation none ...
set -euo pipefail
: "${ANTHROPIC_API_KEY_PATH:?Set ANTHROPIC_API_KEY_PATH to the path of a file that holds only the eval API key.}"
if [ ! -f "$ANTHROPIC_API_KEY_PATH" ]; then
  echo "ANTHROPIC_API_KEY_PATH does not name an existing file." >&2
  exit 1
fi
cd "$(dirname "$0")/.."
ANTHROPIC_API_KEY="$(tr -d '[:space:]' < "$ANTHROPIC_API_KEY_PATH")" \
  claude plugin eval . --trust-plugin "$@"
