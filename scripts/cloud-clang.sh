#!/usr/bin/env bash
# Debian 13 x86_64 cloud image already supplies libLLVM19, binutils and libc-dev.
# Hashes from trixie main/binary-amd64 Packages verified with Debian's sqv keyring.
set -euo pipefail
dest=${BLOOD_HOME:-/workspace/.blood-0.0.30}
if [[ -x "$dest/clang" ]] && LD_LIBRARY_PATH="$dest/usr/lib/x86_64-linux-gnu" "$dest/clang" --version | grep -q "19.1.7"; then exit 0; fi
mkdir -p "$dest"
work=$(mktemp -d)
cd "$work"
while read -r name digest; do
  file="${name}_19.1.7-3+b1_amd64.deb"
  curl -fsSL --retry 3 "https://deb.debian.org/debian/pool/main/l/llvm-toolchain-19/$file" -o "$file"
  echo "$digest  $file" | sha256sum -c -
  dpkg-deb -x "$file" "$dest"
  unlink "$file"
done <<'HASHES'
clang-19 bbb74458d782b7792b61b0eed92746df5e6d033778c045cf8c2b3835b7c4efc4
libclang-common-19-dev 4018e40e2d4144fe38c45822e68cca63c1bf6c7872c3073ebb262ad4b2f9b8bc
libclang-cpp19 a7d2b6df51050834f6ea5c0d5e34869c2298b0bcdaa91eff17ba3db2cd545c47
HASHES
cd "$dest"
rmdir "$work"
ln -sfn usr/lib/llvm-19/bin/clang clang
LD_LIBRARY_PATH="$dest/usr/lib/x86_64-linux-gnu" ./clang --version
