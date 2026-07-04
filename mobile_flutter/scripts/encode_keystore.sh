#!/usr/bin/env bash
set -euo pipefail

# Usage: ./encode_keystore.sh path/to/rex_release.jks > rex_release.jks.base64
KEYSTORE=${1:-rex_release.jks}
if [ ! -f "$KEYSTORE" ]; then
  echo "Keystore not found: $KEYSTORE" >&2
  exit 1
fi

base64 "$KEYSTORE"
