#!/usr/bin/env bash
# ADE Practice App installer.
#
#   curl -fsSL https://raw.githubusercontent.com/srikanthsmiles1997-maker/ade-practice-app/main/install.sh | bash
#
# Installs everything into ~/ade-practice-app (override with ADE_HOME=/path):
#   - the app source (downloaded from GitHub)
#   - a private Python 3.11 (via uv) and the Python packages
#   - a private Java 17 runtime (only if you don't already have Java 17+)
# Nothing is installed system-wide and no admin password is needed.
# Re-running the command updates the app and keeps your progress.
set -euo pipefail

REPO="${ADE_REPO:-srikanthsmiles1997-maker/ade-practice-app}"
BRANCH="${ADE_BRANCH:-main}"
APP_DIR="${ADE_HOME:-$HOME/ade-practice-app}"
RT="$APP_DIR/.runtime"

say()  { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m!!\033[0m %s\n' "$*"; }
die()  { printf '\033[1;31mxx\033[0m %s\n' "$*" >&2; exit 1; }

command -v curl >/dev/null || die "curl is required"
command -v tar  >/dev/null || die "tar is required"

OS="$(uname -s)"; ARCH="$(uname -m)"
case "$OS" in Darwin) A_OS=mac ;; Linux) A_OS=linux ;; *) die "Unsupported OS: $OS" ;; esac
case "$ARCH" in arm64|aarch64) A_ARCH=aarch64 ;; x86_64|amd64) A_ARCH=x64 ;; *) die "Unsupported CPU: $ARCH" ;; esac

# ------------------------------------------------------------------ 1. app source
say "Downloading the app into $APP_DIR"
mkdir -p "$APP_DIR" "$RT"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
if [ -n "${ADE_SOURCE_DIR:-}" ]; then
  cp -R "$ADE_SOURCE_DIR"/. "$TMP/src"
else
  curl -fsSL "https://github.com/$REPO/archive/refs/heads/$BRANCH.tar.gz" -o "$TMP/src.tgz"
  mkdir -p "$TMP/src" && tar -xzf "$TMP/src.tgz" -C "$TMP/src" --strip-components=1
fi
# Replace code and question files; keep .runtime/, .venv/ and userdata/ (your progress).
for item in app data tests requirements.txt install.sh start.sh README.md; do
  rm -rf "${APP_DIR:?}/$item"
  [ -e "$TMP/src/$item" ] && cp -R "$TMP/src/$item" "$APP_DIR/$item"
done
chmod +x "$APP_DIR/start.sh" "$APP_DIR/install.sh"

# ------------------------------------------------------------------ 2. Python
export UV_INSTALL_DIR="$RT/uv" UV_NO_MODIFY_PATH=1 UV_PYTHON_INSTALL_DIR="$RT/python" UV_CACHE_DIR="$RT/uv-cache"
UV="$RT/uv/uv"
if [ ! -x "$UV" ]; then
  say "Installing uv (private Python manager)"
  case "$A_OS-$A_ARCH" in
    mac-aarch64) UVT=aarch64-apple-darwin ;; mac-x64) UVT=x86_64-apple-darwin ;;
    linux-aarch64) UVT=aarch64-unknown-linux-gnu ;; linux-x64) UVT=x86_64-unknown-linux-gnu ;;
  esac
  curl -fsSL "https://github.com/astral-sh/uv/releases/latest/download/uv-$UVT.tar.gz" -o "$TMP/uv.tgz"
  mkdir -p "$RT/uv" && tar -xzf "$TMP/uv.tgz" -C "$RT/uv" --strip-components=1
fi
if [ ! -x "$APP_DIR/.venv/bin/python" ]; then
  say "Setting up a private Python 3.11"
  "$UV" venv --quiet --python 3.11 --managed-python "$APP_DIR/.venv" 2>/dev/null \
    || "$UV" venv --quiet --python 3.11 "$APP_DIR/.venv"
fi
say "Installing Python packages (Flask, DuckDB, PySpark). First time takes a minute or two"
"$UV" pip install --quiet --python "$APP_DIR/.venv/bin/python" -r "$APP_DIR/requirements.txt"

# ------------------------------------------------------------------ 3. Java
java_ok() {  # $1 = java binary; true if version >= 17 and <= 21
  local v; v="$("$1" -version 2>&1 | awk -F'"' '/version/ {print $2; exit}')"
  local major="${v%%.*}"; [ "$major" = "1" ] && major=8
  [ -n "$major" ] && [ "$major" -ge 17 ] 2>/dev/null && [ "$major" -le 21 ]
}
JAVA_HOME_FOUND=""
if [ -x "$RT/java/bin/java" ]; then
  JAVA_HOME_FOUND="$RT/java"
elif [ "$A_OS" = mac ] && /usr/libexec/java_home -v 17 >/dev/null 2>&1 && java_ok "$(/usr/libexec/java_home -v 17)/bin/java"; then
  JAVA_HOME_FOUND="$(/usr/libexec/java_home -v 17)"
elif [ -n "${JAVA_HOME:-}" ] && [ -x "$JAVA_HOME/bin/java" ] && java_ok "$JAVA_HOME/bin/java"; then
  JAVA_HOME_FOUND="$JAVA_HOME"
fi
if [ -z "$JAVA_HOME_FOUND" ]; then
  say "Downloading a private Java 17 runtime (Eclipse Temurin, about 50 MB)"
  URL="https://api.adoptium.net/v3/binary/latest/17/ga/$A_OS/$A_ARCH/jre/hotspot/normal/eclipse"
  if ! curl -fsSL "$URL" -o "$TMP/jre.tgz" 2>/dev/null; then
    # Fallback: the same Temurin build straight from its GitHub release.
    URL="$(curl -fsSL https://api.github.com/repos/adoptium/temurin17-binaries/releases/latest \
           | grep -o "https://[^\"]*OpenJDK17U-jre_${A_ARCH}_${A_OS}_hotspot_[^\"]*\.tar\.gz" | head -1)"
    [ -n "$URL" ] || die "Could not find a Java 17 download. Install Java 17 yourself and re-run."
    curl -fsSL "$URL" -o "$TMP/jre.tgz"
  fi
  rm -rf "$RT/jre-extract" && mkdir -p "$RT/jre-extract"
  tar -xzf "$TMP/jre.tgz" -C "$RT/jre-extract"
  JDIR="$(find "$RT/jre-extract" -maxdepth 1 -mindepth 1 -type d | head -1)"
  [ -d "$JDIR/Contents/Home" ] && JDIR="$JDIR/Contents/Home"
  rm -rf "$RT/java" && mv "$JDIR" "$RT/java" && rm -rf "$RT/jre-extract"
  [ "$A_OS" = mac ] && xattr -dr com.apple.quarantine "$RT/java" 2>/dev/null || true
  JAVA_HOME_FOUND="$RT/java"
fi
echo "$JAVA_HOME_FOUND" > "$RT/java_home"
say "Using Java at $JAVA_HOME_FOUND"

# ------------------------------------------------------------------ 4. command shortcut
mkdir -p "$HOME/.local/bin"
ln -sf "$APP_DIR/start.sh" "$HOME/.local/bin/ade-practice"

say "Checking the install"
JAVA_HOME="$JAVA_HOME_FOUND" "$APP_DIR/.venv/bin/python" -c "import flask, duckdb, pyspark; print('   packages OK, PySpark', pyspark.__version__)"

cat <<EOF

  ✅ Installed in $APP_DIR

  Start it any time with:
      $APP_DIR/start.sh
  (or just 'ade-practice' if ~/.local/bin is on your PATH)

  Then open http://localhost:8765 in your browser.
  Update later by running the same install command again; your progress is kept.

EOF

if [ "${ADE_NO_START:-0}" != "1" ] && [ -t 1 -o -e /dev/tty ]; then
  say "Starting the app (press Ctrl+C to stop)"
  exec "$APP_DIR/start.sh" </dev/tty
fi
