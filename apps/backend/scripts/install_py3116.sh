#!/usr/bin/env bash
set -euo pipefail

PYTHON_VERSION=3.11.6
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
INSTALL_PREFIX="$REPO_ROOT/local/python-${PYTHON_VERSION}"
LOCAL_BIN="$REPO_ROOT/local/bin"
WORKDIR="$(mktemp -d)"
ARCHIVE="Python-${PYTHON_VERSION}.tgz"

cleanup() {
    rm -rf "$WORKDIR"
}
trap cleanup EXIT

mkdir -p "$LOCAL_BIN"

echo "Preparing build dependencies (requires sudo)..."
sudo apt-get update -qq
sudo apt-get install -y build-essential \
    libreadline-dev libncursesw5-dev libssl-dev \
    libsqlite3-dev tk-dev libgdbm-dev libc6-dev libbz2-dev libffi-dev \
    zlib1g-dev liblzma-dev uuid-dev

echo "Downloading CPython ${PYTHON_VERSION} sources..."
cd "$WORKDIR"
curl -fsSLO "https://www.python.org/ftp/python/${PYTHON_VERSION}/${ARCHIVE}"
tar -xzf "$ARCHIVE"

echo "Compiling Python ${PYTHON_VERSION} into ${INSTALL_PREFIX}..."
cd "Python-${PYTHON_VERSION}"
./configure --prefix="$INSTALL_PREFIX" --enable-optimizations
make -j"$(nproc)"
make install

ln -sf "$INSTALL_PREFIX/bin/python3.11" "$LOCAL_BIN/python3.11"
ln -sf "$INSTALL_PREFIX/bin/pip3.11" "$LOCAL_BIN/pip3.11"
ln -sf "$INSTALL_PREFIX/bin/python3.11" "$LOCAL_BIN/python"
ln -sf "$INSTALL_PREFIX/bin/pip3.11" "$LOCAL_BIN/pip"

echo "Python installation done:"
"$LOCAL_BIN/python" --version
"$LOCAL_BIN/pip" --version
# In Case of errors, look at these possible dependencies
# sqlite3 bzip2  zlib1g-dev openssl libgdbm-compat-dev liblzma-dev libreadline-dev uuid-dev
