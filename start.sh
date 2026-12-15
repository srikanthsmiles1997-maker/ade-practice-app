#!/usr/bin/env bash
# Start the ADE Practice App at http://localhost:8765 (set ADE_PORT to change the port).
set -euo pipefail
SRC="${BASH_SOURCE[0]}"
while [ -L "$SRC" ]; do
  DIR="$(cd -P "$(dirname "$SRC")" && pwd)"; SRC="$(readlink "$SRC")"
  [[ "$SRC" != /* ]] && SRC="$DIR/$SRC"
done
APP_DIR="$(cd -P "$(dirname "$SRC")" && pwd)"
cd "$APP_DIR"
if [ ! -x .venv/bin/python ]; then
  echo "The app isn't installed yet. Run the install command from the README first." >&2
  exit 1
fi
if [ -f .runtime/java_home ]; then
  export JAVA_HOME="$(cat .runtime/java_home)"
  export PATH="$JAVA_HOME/bin:$PATH"
fi
exec .venv/bin/python -m app.server "$@"
