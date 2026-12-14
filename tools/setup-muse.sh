#!/usr/bin/env bash
set -euo pipefail

# Install separately from the application's dependencies; pairing stays elsewhere.
sdk_venv="${VOXMATE_MUSE_VENV:-$HOME/.local/share/voxmate/muse-sdk/venv}"
sdk_revision=66dd8c418700cb7f8a6503d8fd2e17be2524b841
uv venv "$sdk_venv"
uv pip install --python "$sdk_venv/bin/python" \
  "git+https://github.com/facebookincubator/muse-gadget-sdk.git@$sdk_revision#subdirectory=linux"
printf 'Muse SDK installed at %s\n' "$sdk_venv"
