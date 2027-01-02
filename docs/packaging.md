# Install and import Hemoflux

## Development tools

Use Linux x86-64 (Haswell or AMD Zen or newer, glibc 2.27+, Clang 16+) or macOS 15+ on Apple silicon with Apple Clang 17+ from Xcode Command Line Tools. Linux arm64 requires Clang 18+. Use a POSIX shell, Bash, Git, curl, tar, sha256sum or shasum, and Python 3.10+ for the test runners and measurement scripts. The installer pins the [Blood 0.0.30 release](https://github.com/anomalyco/blood/releases/tag/v0.0.30). It checks the SHA-256 digest before extracting a new compiler alongside its standard library. It reuses an existing matching version in the destination and refuses to overwrite an incompatible install. Set `BLOOD_HOME` to a private unused absolute path to override the default `$HOME/.local/hemoflux-blood-0.0.30`.

From the repository root, with Clang already available, run the following.

```sh
scripts/install-blood.sh
. scripts/activate.sh
blood --version
clang --version
blood --frozen check
blood --frozen run hello_events.main
scripts/external.sh
```

In new shells, source `scripts/activate.sh` again using the same `BLOOD_HOME`. The cloud Debian 13 x86-64 image includes libLLVM19 and development headers but lacks Clang on PATH. For that image use the sequence below. The Clang helper extracts digest-pinned Debian packages locally without root privileges. Blood requires a writable cache outside the checkout.

```sh
export BLOOD_HOME=/workspace/.blood-0.0.30 XDG_CACHE_HOME=/tmp/hemoflux-cache
scripts/install-blood.sh
scripts/cloud-clang.sh
. scripts/activate.sh
blood --frozen check
```

## Independent local consumer

The public package lives at `pkg/core` under the name `hemoflux`. It includes pure contracts and the runtime. Core grants only `.Scheduler` for scoped tasks and `.Clock` for timestamp stamping. Grant both on the dependency and in the parent application's capability ceiling. The quickstart also needs `.Stdio` to print. Neither Core nor this consumer requires `.Net` or `.Fs`. Blood 0.0.28 allowed caller-supplied services with empty grants inside a workspace but refused that layout after Git fetch. Testing a fetched package caught this difference.

Run `scripts/external.sh` to create a fresh workspace outside this repository, lock the dependency, check and build the public quickstart, and assert the output. To keep a runnable consumer, run the equivalent commands from the repository root.

```sh
consumer=$(mktemp -d)
cp -R pkg/core "$consumer/core"
mkdir "$consumer/app"
cp examples/hello_events/main.blood "$consumer/app/"
cd "$consumer"
echo 'Workspace { members: ["core", "app"], toolchain: "0.0.30" }' > workspace.blood
cat > app/package.blood <<'MANIFEST'
Package {
    name: "hello_events"
    entry: "hello_events.main"
    caps: [.Stdio, .Scheduler, .Clock]
    deps: [Dep { name: "hemoflux", source: .Path { path: "../core" }, caps: [.Clock, .Scheduler] }]
}
MANIFEST
blood pkg lock
blood --frozen check
blood --frozen build hello_events.main -o ./hello
./hello
```

Expect `orders.created: 2 deliveries completed`. A local `.Path` source requires both packages in one workspace. The root lockfile contains no fetched dependencies. The optional [admission model](../model/README.md) and RabbitMQ experiments have separate dependency graphs.

## Git distribution

Blood selects the package directory given by `path`. In this layout, `pkg/core` contains the manifest and runtime sources, including [`hemoflux.binding.on`](api.md#single-handler-binding). The [project tests](../tests) and benchmarks live outside all distributed packages. The optional [`hemoflux_testing` package](../pkg/testing) provides recording layers and assertions for applications that need them. The standalone check also runs the compact example.

`scripts/external.sh --git` tests a standalone consumer against the current local HEAD through a `.Git` dependency. It starts with an empty package cache, checks the URL, path, version, commit, hash format and capability grants in the resulting lock, restores from that lock into a second empty cache, verifies an identical lock, builds the application and verifies both deliveries. An uncommitted change is visible only to the local workspace mode.

With an existing local `v0.1.0` tag at HEAD, run `scripts/external.sh --tag` to verify the tag and resolved commit through the local Git transport. Neither mode creates a tag or commit. For a full GitHub Release from `main`, the hosted checks verify the public commit with `scripts/external.sh --git --github`. For `v0.1.0` they also run `scripts/external.sh --tag --github`. Both fetch through HTTPS and require that the matching revision is available on GitHub.

No remote release is assumed. Once the owner has published a verified `v0.1.0` tag, use a standalone manifest with the same grants as above and replace only the dependency source with `.Git { url: "https://github.com/UGamerZ/hemoflux.git", path: "pkg/core", tag: "v0.1.0" }`. That tag installation remains unverified until the release exists. Review the resolved commit and content hash in `package.lock` before accepting changes. Pin the compiler in the application's standalone `package.blood` or its enclosing `workspace.blood` with `blood toolchain use 0.0.30`.
