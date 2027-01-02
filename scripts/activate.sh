# Source from a POSIX shell after installation.
export BLOOD_HOME=${BLOOD_HOME:-$HOME/.local/hemoflux-blood-0.0.30}
export PATH="$BLOOD_HOME:$PATH"
if [ -x "$BLOOD_HOME/clang" ]; then
    export LD_LIBRARY_PATH="$BLOOD_HOME/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi
export BLOOD_TOOLCHAIN_AUTO=0
