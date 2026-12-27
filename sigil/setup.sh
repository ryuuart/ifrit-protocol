#!/usr/bin/env bash
# Makes this checkout ready to run sketches, in one step:
#
#     ./setup.sh              # everything a sketch needs
#     ./setup.sh --test       # the same, then both test suites
#     ./setup.sh --no-fonts   # leave the user's font directory alone
#
# It makes `.venv`, builds the extension into it, builds the page engine
# under `engines/blitz`, installs the instrument fonts for the current user
# and prints what this machine draws with. Every step is safe to repeat, so
# running it again after a pull rebuilds only what changed.
#
# Nothing here asks for root. A missing compiler or toolchain stops the
# script with what to install; a missing graphics device or `fc-cache` is
# only reported, because sketches that need neither still run.

set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

run_tests=false
install_fonts=true
for argument in "$@"; do
    case "$argument" in
        --test) run_tests=true ;;
        --no-fonts) install_fonts=false ;;
        -h|--help) sed -n '2,15s/^# \{0,1\}//p' "$0"; exit 0 ;;
        *) echo "setup.sh: unknown argument: $argument (try --help)" >&2; exit 2 ;;
    esac
done

step() { printf '\n\033[1m== %s\033[0m\n' "$1"; }
stop() { echo "setup.sh: $1" >&2; exit 1; }
note() { echo "note: $1"; }

# True when version $1 is at least version $2.
at_least() { [ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | head -n 1)" = "$2" ]; }

step "Checking what the build needs"

python="${PYTHON:-python3}"
command -v "$python" >/dev/null || stop "$python was not found: install Python 3.11 or newer, or name one with PYTHON=..."
python_version="$("$python" -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
at_least "$python_version" 3.11 || stop "$python is Python $python_version: 3.11 or newer is needed (name another with PYTHON=...)"
"$python" -c 'import venv, ensurepip' 2>/dev/null \
    || stop "$python cannot make a virtual environment: on Debian and Ubuntu install python3-venv"

command -v cc >/dev/null || stop "no C compiler was found: on Debian and Ubuntu install build-essential"
command -v cargo >/dev/null || stop "cargo was not found: install Rust from https://rustup.rs"

# The workspace states the oldest toolchain it builds with. With rustup that
# release is installed and used for this run alone; without it the script
# cannot change the toolchain and says so.
rust_needed="$(sed -n 's/^rust-version *= *"\(.*\)"/\1/p' Cargo.toml | head -n 1)"
rust_have="$(rustc --version | cut -d' ' -f2)"
if ! at_least "$rust_have" "$rust_needed"; then
    command -v rustup >/dev/null \
        || stop "rustc is $rust_have and $rust_needed or newer is needed: update Rust"
    echo "rustc is $rust_have; installing $rust_needed for this build"
    rustup toolchain install "$rust_needed" --profile minimal
    export RUSTUP_TOOLCHAIN="$rust_needed"
fi

if ! command -v fc-cache >/dev/null; then
    note "fc-cache was not found: pages and text find the machine's fonts through fontconfig (Debian and Ubuntu: fontconfig)"
fi
if ! ls /usr/share/vulkan/icd.d/*.json /etc/vulkan/icd.d/*.json >/dev/null 2>&1; then
    note "no Vulkan driver was found: sketches that need a graphics device will not run (Debian and Ubuntu: mesa-vulkan-drivers gives a software one)"
fi
echo "python $python_version, rustc ${RUSTUP_TOOLCHAIN:-$rust_have}"

step "Making .venv"
[ -x .venv/bin/python ] || "$python" -m venv .venv
.venv/bin/python -m pip install --quiet --upgrade pip
.venv/bin/python -m pip install --quiet 'maturin>=1.9,<2' pytest pyright numpy pillow

step "Building the extension into .venv"
VIRTUAL_ENV="$PWD/.venv" .venv/bin/maturin develop

step "Building the page engine"
(cd engines/blitz && cargo build --release)

if $install_fonts; then
    step "Installing the instrument fonts for this user"
    .venv/bin/python assets/fonts/install.py
fi

if $run_tests; then
    step "Running the Python package's tests"
    .venv/bin/python -m pytest
    step "Running the primitives' tests"
    cargo test --workspace
fi

step "What this machine draws with"
.venv/bin/python -m sigil info

cat <<'EOF'

Ready. Try a sketch:

    .venv/bin/python -m sigil render sketches/hello_function.py -o hello.png
    .venv/bin/python -m sigil watch sketches/hello_function.py
EOF
