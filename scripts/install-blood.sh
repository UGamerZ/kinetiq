#!/bin/sh
# Extract the exact upstream release in a private directory. No system changes.
set -eu
version=0.0.28
dest=${BLOOD_HOME:-"$HOME/.local/kinetiq-blood"}

verify_install() {
    test -x "$1/blood" && test -s "$1/std-store/sysroot.k2" || return 1
    found=$("$1/blood" --version) || return 1
    case "$found" in
        "blood $version "*) printf '%s\n' "$found" ;;
        *) return 1 ;;
    esac
}

if [ -e "$dest" ] || [ -L "$dest" ]; then
    verify_install "$dest" || {
        echo "Expected Blood $version and std-store in $dest. Set BLOOD_HOME to an unused path." >&2
        exit 1
    }
    exit 0
fi

# From https://github.com/anomalyco/blood/releases/download/v0.0.28/SHA256SUMS.txt
case "$(uname -sm)" in
    "Linux x86_64")
        host=linux-x86_64
        hash=6722f48ec0407017595c0539682077132385607710f1657e3766884a6483365b ;;
    "Linux aarch64")
        host=linux-arm64
        hash=657610f36a2c0b04148a651f2f1308f58ef304e11f2991a4b7e0ad2207db1bce ;;
    "Darwin arm64")
        host=macos-arm64
        hash=67037f4b13d6e8eacfd9f320dac2a02f9f6fe393263bed06d02ba281db2d9ee1 ;;
    *) echo "No supported Blood $version build for $(uname -sm)" >&2; exit 1 ;;
esac

parent=$(dirname "$dest")
mkdir -p "$parent"
tmp=$(mktemp -d "$parent/.kinetiq-installer.XXXXXXXX")
cleanup() {
    # Only our private, temporary extraction may contain read-only directories.
    if [ -d "$tmp/release" ]; then
        find "$tmp/release" -type d -exec chmod u+w {} +
    fi
    rm -rf "$tmp"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
archive="blood-$version-$host.tar.gz"
url="https://github.com/anomalyco/blood/releases/download/v$version/$archive"
curl --proto '=https' --retry 2 -fsSL "$url" -o "$tmp/$archive"
(
    cd "$tmp"
    printf '%s  %s\n' "$hash" "$archive" > archive.sha256
    if command -v sha256sum >/dev/null; then
        sha256sum -c archive.sha256
    else
        shasum -a 256 -c archive.sha256
    fi
)
mkdir "$tmp/release"
tar -xzf "$tmp/$archive" -C "$tmp/release"
verify_install "$tmp/release"
mv "$tmp/release" "$dest"
