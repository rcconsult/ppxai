#!/bin/bash
#
# Build and upload macOS Intel executables to GitHub release
#
# Builds:
#   - ppxai (TUI application)
#   - ppxai-server (HTTP server for VSCode extension)
#   - ppxai-desktop (Desktop launcher for web UI)
#   - ppxaide (Textual TUI application)
#   - ppxai-VERSION-macos-intel.dmg (DMG installer with app bundle)
#
# Usage:
#   ./scripts/build-intel.sh v1.9.0    # Build and upload to specific release
#   ./scripts/build-intel.sh           # Build only (no upload)
#

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
cd "$PROJECT_ROOT"

# Load GitHub token if available
if [ -f ".github/gh-tokenv.env" ]; then
    source .github/gh-tokenv.env
    export GH_TOKEN
fi

VERSION="$1"

# The version for file names: the argument, or pyproject.toml's when building
# without one (as create-macos-app.sh does). Upload still needs the argument.
BUILD_VERSION="${VERSION#v}"
if [ -z "$BUILD_VERSION" ]; then
    BUILD_VERSION=$(grep 'version = ' pyproject.toml | head -1 | sed 's/.*"\(.*\)".*/\1/')
fi

# Check if running on macOS Intel
OS=$(uname -s)
ARCH=$(uname -m)

if [ "$OS" != "Darwin" ]; then
    echo "========================================"
    echo "NOTICE: Skipping macOS Intel build"
    echo "========================================"
    echo "Current OS: $OS"
    echo "macOS Intel build requires macOS (Darwin)"
    echo ""
    echo "The release will proceed without macOS Intel asset."
    exit 0
fi

if [ "$ARCH" != "x86_64" ]; then
    echo "========================================"
    echo "NOTICE: Skipping macOS Intel build"
    echo "========================================"
    echo "Current architecture: $ARCH"
    echo "macOS Intel build requires x86_64 architecture"
    echo ""
    echo "The release will proceed without macOS Intel asset."
    exit 0
fi

echo "========================================"
echo "Building ppxai for macOS Intel (x86_64)"
echo "========================================"

# Build with the same exact uv and Python as CI (scripts/bootstrap.py declares
# both), and only with uv's own Python: Homebrew's links gettext's libintl,
# OpenSSL, SQLite and mpdecimal as separate libraries, and PyInstaller then
# ships them in the binaries.
UV_PIN=$(sed -n 's/^UV_VERSION = "\(.*\)"$/\1/p' scripts/bootstrap.py)
PYTHON_PIN=$(sed -n 's/^BUILD_PYTHON_VERSION = "\(.*\)"$/\1/p' scripts/bootstrap.py)
if [ -z "$UV_PIN" ] || [ -z "$PYTHON_PIN" ]; then
    echo "Error: could not read the uv and Python versions from scripts/bootstrap.py"
    exit 1
fi
UV_FOUND=$(uv --version | awk '{print $2}')
if [ "$UV_FOUND" != "$UV_PIN" ]; then
    echo "Error: release builds need uv $UV_PIN, found ${UV_FOUND:-none}."
    echo "Run: uv self update $UV_PIN (this changes uv for every project on this machine)"
    exit 1
fi
export UV_MANAGED_PYTHON=1
export UV_PYTHON="$PYTHON_PIN"
uv python install --no-bin "$PYTHON_PIN"  # no python3.X link in ~/.local/bin

# Install every extra, as CI's build jobs do (uv sync --frozen --all-extras).
# PyInstaller bundles only what the venv holds: v1.19.5's Intel binaries were
# built with just --extra build --extra server and shipped without anthropic,
# the office readers (pypdf, openpyxl, python-pptx, pypdfium2), textual-image
# and mcp, while --version and /health still worked.
echo ""
echo "Installing dependencies..."
# --no-build: only ready-made wheels. PyYAML 6.0.3 had none for Python 3.15 and
# was compiled here against Homebrew's libyaml, which then shipped.
uv sync --frozen --all-extras --no-build

# Build TUI executable
echo ""
echo "Building TUI executable with PyInstaller..."
uv run pyinstaller ppxai.spec

# Verify TUI build
if [ ! -f "dist/ppxai" ]; then
    echo "Error: TUI build failed - dist/ppxai not found"
    exit 1
fi

echo ""
echo "TUI build successful!"
ls -lh dist/ppxai
file dist/ppxai

# Build server executable
echo ""
echo "Building server executable with PyInstaller..."
uv run pyinstaller ppxai-server.spec

# Verify server build
if [ ! -f "dist/ppxai-server" ]; then
    echo "Error: Server build failed - dist/ppxai-server not found"
    exit 1
fi

echo ""
echo "Server build successful!"
ls -lh dist/ppxai-server
file dist/ppxai-server

# Build desktop executable
echo ""
echo "Building desktop executable with PyInstaller..."
uv run pyinstaller ppxai-desktop.spec

# Verify desktop build
if [ ! -f "dist/ppxai-desktop" ]; then
    echo "Error: Desktop build failed - dist/ppxai-desktop not found"
    exit 1
fi

echo ""
echo "Desktop build successful!"
ls -lh dist/ppxai-desktop
file dist/ppxai-desktop

# Build ppxaide executable
echo ""
echo "Building ppxaide executable with PyInstaller..."
uv run pyinstaller ppxaide.spec

# Verify ppxaide build
if [ ! -f "dist/ppxaide" ]; then
    echo "Error: ppxaide build failed - dist/ppxaide not found"
    exit 1
fi

echo ""
echo "ppxaide build successful!"
ls -lh dist/ppxaide
file dist/ppxaide

# Rename for release
TUI_ASSET="ppxai-macos-intel"
SERVER_ASSET="ppxai-server-macos-intel"
DESKTOP_ASSET="ppxai-desktop-macos-intel"
AIDE_ASSET="ppxaide-macos-intel"
cp dist/ppxai "dist/$TUI_ASSET"
cp dist/ppxai-server "dist/$SERVER_ASSET"
cp dist/ppxai-desktop "dist/$DESKTOP_ASSET"
cp dist/ppxaide "dist/$AIDE_ASSET"
echo ""
echo "Created: dist/$TUI_ASSET"
echo "Created: dist/$SERVER_ASSET"
echo "Created: dist/$DESKTOP_ASSET"
echo "Created: dist/$AIDE_ASSET"

# Licence notices: each spec writes dist/<binary>.THIRD-PARTY-LICENSES.txt
# (scripts/third_party_licenses.py). Zip them under the release-asset names.
# A tag older than the notices has none; then nothing is zipped.
LICENSES_ZIP=""
if ls dist/*.THIRD-PARTY-LICENSES.txt &> /dev/null; then
    rm -rf dist/licenses-intel && mkdir -p dist/licenses-intel
    for pair in "ppxai:$TUI_ASSET" "ppxai-server:$SERVER_ASSET" "ppxai-desktop:$DESKTOP_ASSET" "ppxaide:$AIDE_ASSET"; do
        src="dist/${pair%%:*}.THIRD-PARTY-LICENSES.txt"
        if [ ! -f "$src" ]; then
            echo "Error: $src not found (the spec should have written it)"
            exit 1
        fi
        cp "$src" "dist/licenses-intel/${pair##*:}.THIRD-PARTY-LICENSES.txt"
    done
    LICENSES_ZIP="dist/ppxai-${BUILD_VERSION}-macos-intel-third-party-licenses.zip"
    rm -f "$LICENSES_ZIP"
    (cd dist/licenses-intel && zip -q "../$(basename "$LICENSES_ZIP")" *.txt)
    echo "Created: $LICENSES_ZIP"
fi

# Upload to release if version specified
if [ -n "$VERSION" ]; then
    echo ""
    echo "========================================"
    echo "Uploading to release $VERSION"
    echo "========================================"

    # Check if gh is available
    if ! command -v gh &> /dev/null; then
        echo "Error: gh CLI not found. Install with: brew install gh"
        exit 1
    fi

    # Check authentication
    if ! gh auth status &> /dev/null; then
        echo "Error: Not authenticated. Run: gh auth login"
        exit 1
    fi

    # Upload all four assets
    gh release upload "$VERSION" "dist/$TUI_ASSET" "dist/$SERVER_ASSET" "dist/$DESKTOP_ASSET" "dist/$AIDE_ASSET" --clobber
    if [ -n "$LICENSES_ZIP" ]; then
        gh release upload "$VERSION" "$LICENSES_ZIP" --clobber
    fi

    echo ""
    echo "Binaries uploaded!"

    # Create and upload DMG installer
    echo ""
    echo "========================================"
    echo "Creating macOS Intel DMG installer"
    echo "========================================"
    bash "$SCRIPT_DIR/create-macos-app.sh" "$VERSION"

    # Upload the DMG (strip leading 'v' for filename match)
    VERSION_NUM="${VERSION#v}"
    DMG_PATH="dist/ppxai-${VERSION_NUM}-macos-intel.dmg"
    if [ -f "$DMG_PATH" ]; then
        gh release upload "$VERSION" "$DMG_PATH" --clobber
        echo "DMG uploaded: $DMG_PATH"
    else
        echo "Warning: DMG not found at $DMG_PATH — skipping upload"
    fi

    echo ""
    echo "Upload complete!"
    echo "View release: gh release view $VERSION"
else
    echo ""
    echo "To upload to a release, run:"
    echo "  gh release upload <version> dist/$TUI_ASSET dist/$SERVER_ASSET dist/$DESKTOP_ASSET dist/$AIDE_ASSET"
    echo ""
    echo "Example:"
    echo "  gh release upload v1.9.0 dist/$TUI_ASSET dist/$SERVER_ASSET dist/$DESKTOP_ASSET dist/$AIDE_ASSET"
fi
