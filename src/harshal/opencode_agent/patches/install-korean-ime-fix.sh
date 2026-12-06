#!/usr/bin/env bash
set -euo pipefail

# harshal Korean IME Fix Installer
# https://github.com/anomalyco/harshal/issues/14371
#
# Patches harshal to prevent Korean (and other CJK) IME last character
# truncation when pressing Enter in Kitty and other terminals.
#
# Usage:
#   curl -fsSL https://raw.githubusercontent.com/claudianus/harshal/fix-zhipuai-coding-plan-thinking/patches/install-korean-ime-fix.sh | bash
#   # or from a cloned repo:
#   ./patches/install-korean-ime-fix.sh

RED='\033[0;31m'
GREEN='\033[0;32m'
ORANGE='\033[38;5;214m'
MUTED='\033[0;2m'
NC='\033[0m'

HARSHAL_DIR="${HARSHAL_DIR:-$HOME/.harshal}"
HARSHAL_SRC="${HARSHAL_SRC:-$HOME/.harshal-src}"
FORK_REPO="${FORK_REPO:-https://github.com/claudianus/harshal.git}"
FORK_BRANCH="${FORK_BRANCH:-fix-zhipuai-coding-plan-thinking}"

info()  { echo -e "${MUTED}$*${NC}"; }
warn()  { echo -e "${ORANGE}$*${NC}"; }
err()   { echo -e "${RED}$*${NC}" >&2; }
ok()    { echo -e "${GREEN}$*${NC}"; }

need() {
  if ! command -v "$1" >/dev/null 2>&1; then
    err "Error: $1 is required but not installed."
    exit 1
  fi
}

need git
need bun

# ── 1. Clone or update fork ────────────────────────────────────────────
if [ -d "$HARSHAL_SRC/.git" ]; then
  info "Updating existing source at $HARSHAL_SRC ..."
  git -C "$HARSHAL_SRC" fetch origin "$FORK_BRANCH"
  git -C "$HARSHAL_SRC" checkout "$FORK_BRANCH"
  git -C "$HARSHAL_SRC" reset --hard "origin/$FORK_BRANCH"
else
  info "Cloning fork (shallow) to $HARSHAL_SRC ..."
  git clone --depth 1 --branch "$FORK_BRANCH" "$FORK_REPO" "$HARSHAL_SRC"
fi

# ── 2. Verify the IME fix is present in source ────────────────────────
PROMPT_FILE="$HARSHAL_SRC/packages/harshal/src/cli/cmd/tui/component/prompt/index.tsx"
if [ ! -f "$PROMPT_FILE" ]; then
  err "Prompt file not found: $PROMPT_FILE"
  exit 1
fi

if grep -q "setTimeout(() => setTimeout" "$PROMPT_FILE"; then
  ok "IME fix already present in source."
else
  warn "IME fix not found. Applying patch ..."
  # Apply the fix: replace onSubmit={submit} with double-deferred version
  sed -i 's|onSubmit={submit}|onSubmit={() => {\n                // IME: double-defer so the last composed character (e.g. Korean\n                // hangul) is flushed to plainText before we read it for submission.\n                setTimeout(() => setTimeout(() => submit(), 0), 0)\n              }}|' "$PROMPT_FILE"
  if grep -q "setTimeout(() => setTimeout" "$PROMPT_FILE"; then
    ok "Patch applied."
  else
    err "Failed to apply patch. The source may have changed."
    exit 1
  fi
fi

# ── 3. Install dependencies ────────────────────────────────────────────
info "Installing dependencies (this may take a minute) ..."
cd "$HARSHAL_SRC"
bun install --frozen-lockfile 2>/dev/null || bun install

# ── 4. Build (current platform only) ──────────────────────────────────
info "Building harshal for current platform ..."
cd "$HARSHAL_SRC/packages/harshal"
bun run build --single

# ── 5. Install binary ──────────────────────────────────────────────────
mkdir -p "$HARSHAL_DIR/bin"

PLATFORM=$(uname -s | tr '[:upper:]' '[:lower:]')
ARCH=$(uname -m)
[ "$ARCH" = "aarch64" ] && ARCH="arm64"
[ "$ARCH" = "x86_64" ] && ARCH="x64"
[ "$PLATFORM" = "darwin" ] && true
[ "$PLATFORM" = "linux" ] && true

BUILT_BINARY="$HARSHAL_SRC/packages/harshal/dist/harshal-${PLATFORM}-${ARCH}/bin/harshal"

if [ ! -f "$BUILT_BINARY" ]; then
  BUILT_BINARY=$(find "$HARSHAL_SRC/packages/harshal/dist" -name "harshal" -type f -executable 2>/dev/null | head -1)
fi

if [ -f "$BUILT_BINARY" ]; then
  if [ -f "$HARSHAL_DIR/bin/harshal" ]; then
    cp "$HARSHAL_DIR/bin/harshal" "$HARSHAL_DIR/bin/harshal.bak.$(date +%Y%m%d%H%M%S)"
  fi
  cp "$BUILT_BINARY" "$HARSHAL_DIR/bin/harshal"
  chmod +x "$HARSHAL_DIR/bin/harshal"
  ok "Installed to $HARSHAL_DIR/bin/harshal"
else
  err "Build failed - binary not found in dist/"
  info "Try running manually:"
  echo "  cd $HARSHAL_SRC/packages/harshal && bun run build --single"
  exit 1
fi

echo ""
ok "Done! Korean IME fix is now active."
echo ""
info "To uninstall and revert to the official release:"
echo "  curl -fsSL https://harshal.ai/install | bash"
echo ""
info "To update (re-pull and rebuild):"
echo "  $0"
