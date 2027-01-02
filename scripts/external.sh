#!/usr/bin/env bash
# T14. Build the explicit and compact examples with only the Core dependency.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
usage() {
    echo "usage: scripts/external.sh [--git|--tag] [--github]" >&2
    exit 2
}
if (( $# > 2 )) || { (( $# == 2 )) && [[ $2 != --github || -z $1 ]]; }; then usage; fi
tmp=$(mktemp -d "${TMPDIR:-/tmp}/hemoflux-import.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/app"

case ${1:-} in
    "")
        cp "$root/examples/hello_events/main.blood" "$tmp/app/"
        cp "$root/examples/compact_binding/main.blood" "$tmp/app/compact_binding.blood"
        cp -R "$root/pkg/core" "$tmp/core"
        cd "$tmp"
        echo 'Workspace { members: ["core", "app"], toolchain: "0.0.30" }' > workspace.blood
        pin=''
        source='.Path { path: "../core" }'
        ;;
    --git|--tag)
        # In CI this exercises fetched-package enforcement on the actual commit.
        url="file://$root"
        if [[ ${2:-} == --github ]]; then url='https://github.com/UGamerZ/hemoflux.git'; fi
        rev=$(git -C "$root" rev-parse --verify HEAD)
        # Match the consumer to the installed revision, even with local edits.
        git -C "$root" show "$rev:examples/hello_events/main.blood" > "$tmp/app/main.blood"
        if [[ $1 == --tag ]] || git -C "$root" cat-file -e "$rev:pkg/core/binding.blood" 2>/dev/null ||
            git -C "$root" cat-file -e "$rev:examples/compact_binding/main.blood" 2>/dev/null; then
            git -C "$root" show "$rev:examples/compact_binding/main.blood" > "$tmp/app/compact_binding.blood"
        else
            echo "No compact binding example in $rev. Checking hello_events only." >&2
        fi
        ref="rev: \"$rev\""
        if [[ $1 == --tag ]]; then
            tagged=$(git -C "$root" rev-parse --verify 'refs/tags/v0.1.0^{commit}')
            [[ "$tagged" == "$rev" ]] || { echo "v0.1.0 must point to HEAD" >&2; exit 1; }
            ref='tag: "v0.1.0"'
        fi
        cd "$tmp/app"
        # Scope Blood's checkout discovery to app/, even under a shared temp root.
        git init --quiet
        export BLOOD_PKG_CACHE="$tmp/cache"
        pin='toolchain: "0.0.30"'
        source=".Git { url: \"$url\", path: \"pkg/core\", $ref }"
        ;;
    *) usage ;;
esac

cat > "$tmp/app/package.blood" <<MANIFEST
Package {
    name: "hello_events"
    entry: "hello_events.main"
    $pin
    caps: [.Stdio, .Scheduler, .Clock]
    deps: [Dep { name: "hemoflux", source: $source, caps: [.Clock, .Scheduler] }]
}
MANIFEST
blood pkg lock
test -s package.lock
if [[ -n "$pin" ]]; then
    grep -F "url: \"$url\"" package.lock
    grep -F 'version: "0.1.0"' package.lock
    grep -F 'path: "pkg/core"' package.lock
    grep -F "commit: \"$rev\"" package.lock
    grep -Eq 'hash: "blake3:[0-9a-f]{64}"' package.lock
    grep -F 'caps: [.Clock, .Scheduler]' package.lock
    if [[ $1 == --tag ]]; then grep -F 'ref: "refs/tags/v0.1.0"' package.lock; fi
    # A second machine has the lockfile, but no dependency checkout or receipt.
    cp package.lock "$tmp/original.lock"
    export BLOOD_PKG_CACHE="$tmp/second-cache"
    blood pkg fetch
    cmp "$tmp/original.lock" package.lock
fi
blood --frozen check
blood --frozen build hello_events.main -o "$tmp/hello"
output=$("$tmp/hello")
printf '%s\n' "$output"
[[ "$output" == "orders.created: 2 deliveries completed" ]]
if [[ -f "$tmp/app/compact_binding.blood" ]]; then
    blood --frozen build compact_binding.main -o "$tmp/compact"
    output=$("$tmp/compact")
    printf '%s\n' "$output"
    [[ "$output" == "completed=1 attempts=2 retries=1" ]]
fi
