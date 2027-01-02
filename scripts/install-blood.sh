#!/bin/sh
# Extract the exact upstream release in a private directory. No system changes.
set -eu
version=0.0.30
dest=${BLOOD_HOME:-"$HOME/.local/hemoflux-blood-0.0.30"}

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

# From https://github.com/anomalyco/blood/releases/download/v0.0.30/SHA256SUMS.txt
case "$(uname -sm)" in
    "Linux x86_64")
        host=linux-x86_64
        hash=634709a5df3dcea0b6922ad6d48c426cfe92987f1457c4a13e678ab4915cf1ab ;;
    "Linux aarch64")
        host=linux-arm64
        hash=db755c912a1de54152ba1cb7bebcc0cf7266356416df4f29e650df3bae96a387 ;;
    "Darwin arm64")
        host=macos-arm64
        hash=302e8fa1c7cdf15822870f8c4577eb7fd1f4796f06beedba6f545f2ac55007ed ;;
    *) echo "No supported Blood $version build for $(uname -sm)" >&2; exit 1 ;;
esac

parent=$(dirname "$dest")
mkdir -p "$parent"
tmp=$(mktemp -d "$parent/.hemoflux-installer.XXXXXXXX")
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
