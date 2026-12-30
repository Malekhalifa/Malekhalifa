#!/bin/zsh
set -euo pipefail
export PATH="/opt/homebrew/bin:/Users/m6l9k/.local/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export HOME="${HOME:-/Users/m6l9k}"
export LANG="en_US.UTF-8"
cd "$(dirname "$0")/.."
exec /opt/homebrew/bin/python3 scripts/refresh_profile.py "$@"
