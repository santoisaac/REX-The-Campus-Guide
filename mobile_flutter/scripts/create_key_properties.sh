#!/usr/bin/env bash
set -euo pipefail

# Usage: export KEYSTORE_PASSWORD=...; export KEY_PASSWORD=...; export KEY_ALIAS=rex_key; ./create_key_properties.sh
KEYSTORE_PASSWORD=${KEYSTORE_PASSWORD:-}
KEY_PASSWORD=${KEY_PASSWORD:-}
KEY_ALIAS=${KEY_ALIAS:-rex_key}
STORE_FILE=${STORE_FILE:-../rex_release.jks}

if [ -z "$KEYSTORE_PASSWORD" ] || [ -z "$KEY_PASSWORD" ]; then
  echo "Please set KEYSTORE_PASSWORD and KEY_PASSWORD environment variables."
  exit 1
fi

mkdir -p "$(dirname "../android/key.properties")" || true
cat > android/key.properties <<EOF
storePassword=${KEYSTORE_PASSWORD}
keyPassword=${KEY_PASSWORD}
keyAlias=${KEY_ALIAS}
storeFile=${STORE_FILE}
EOF

echo "Created android/key.properties"
