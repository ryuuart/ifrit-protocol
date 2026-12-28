#!/usr/bin/env bash
# Makes this checkout ready to run sketches, in one step:
#
#     ./setup.sh              # everything a sketch needs
#     ./setup.sh --test       # the same, then both test suites
#     ./setup.sh --no-fonts   # leave the user's font directory alone
#
# It makes `.venv`, builds the extension into it, builds the page engine
# under `engines/blitz`, installs the instrument fonts for the current user
# and prints what this machine draws with. The environment is made and
# filled by uv where uv is on the PATH, which finds a Python by itself, and
# by the venv and pip of python3 where it is not. PYTHON names another
# Python either way. Every step is safe to repeat, so running it again after
# a pull rebuilds only what changed. On Windows setup.ps1 does the same.
#
# Nothing here asks for root. A missing compiler or toolchain stops the
# script with what to install; a missing graphics driver or `fc-cache` is
# only reported, because sketches that need neither still run.

set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

run_tests=false
install_fonts=true
for argument in "$@"; do
    case "$argument" in
        --test) run_tests=true ;;
        --no-fonts) install_fonts=false ;;
        -h|--help) sed -n '2,/^$/s/^# \{0,1\}//p' "$0"; exit 0 ;;
        *) echo "setup.sh: unknown argument: $argument (try --help)" >&2; exit 2 ;;
    esac
done

step() { printf '\n\033[1m== %s\033[0m\n' "$1"; }
stop() { echo "setup.sh: $1" >&2; exit 1; }
note() { echo "note: $1"; }

# True when version $1 is at least version $2.
at_least() { [ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | head -n 1)" = "$2" ]; }

# The version of the Python at $1, such as 3.12.
version_of() { "$1" -c 'import sys; print("%d.%d" % sys.version_info[:2])'; }

step "Checking what the build needs"

if command -v uv >/dev/null; then
    with_uv=true
    python="${PYTHON:->=3.11}"
else
    with_uv=false
    python="${PYTHON:-python3}"
    command -v "$python" >/dev/null || stop "$python was not found: install uv from https://docs.astral.sh/uv or Python 3.11 or newer, or name one with PYTHON=..."
    python_version="$(version_of "$python")" || stop "$python does not run: name another with PYTHON=..."
    at_least "$python_version" 3.11 || stop "$python is Python $python_version: 3.11 or newer is needed (name another with PYTHON=..., or install uv, which finds one)"
    "$python" -c 'import venv, ensurepip' 2>/dev/null \
        || stop "$python cannot make a virtual environment: on Debian and Ubuntu install python3-venv"
fi

if [ "$(uname)" = Darwin ]; then
    # A Mac has a cc that only offers to install one.
    xcode-select -p >/dev/null 2>&1 || stop "no C compiler was found: run xcode-select --install"
fi
command -v cc >/dev/null || stop "no C compiler was found: on Debian and Ubuntu install build-essential"
command -v cargo >/dev/null || stop "cargo was not found: install Rust from https://rustup.rs"

# The workspace states the oldest toolchain it builds with. With rustup that
# release is installed and used for this run alone; without it the script
# cannot change the toolchain and says so.
rust_needed="$(sed -n 's/^rust-version *= *"\(.*\)"/\1/p' Cargo.toml | head -n 1)"
rust_have="$(rustc --version | cut -d' ' -f2)" || stop "rustc does not run: install Rust from https://rustup.rs"
if ! at_least "$rust_have" "$rust_needed"; then
    command -v rustup >/dev/null \
        || stop "rustc is $rust_have and $rust_needed or newer is needed: update Rust"
    echo "rustc is $rust_have; installing $rust_needed for this build"
    rustup toolchain install "$rust_needed" --profile minimal \
        || stop "Rust $rust_needed could not be installed: mend what rustup says above and run this again"
    export RUSTUP_TOOLCHAIN="$rust_needed"
fi

if [ "$(uname)" = Linux ]; then
    if ! command -v fc-cache >/dev/null; then
        note "fc-cache was not found: pages and text find the machine's fonts through fontconfig (Debian and Ubuntu: fontconfig)"
    fi
    if ! ls /usr/share/vulkan/icd.d/*.json /etc/vulkan/icd.d/*.json >/dev/null 2>&1; then
        note "no Vulkan driver was found: sketches that need a graphics device will not run (Debian and Ubuntu: mesa-vulkan-drivers gives a software one)"
    fi
fi
if $with_uv; then echo "uv, rustc ${RUSTUP_TOOLCHAIN:-$rust_have}"; else echo "python $python_version, rustc ${RUSTUP_TOOLCHAIN:-$rust_have}"; fi

step "Making .venv"
packages=('maturin>=1.9,<2' pytest pyright numpy pillow)
if $with_uv; then
    [ -x .venv/bin/python ] || uv venv --allow-existing --python "$python" .venv \
        || stop "uv could not make .venv: mend what it says above, or name a Python with PYTHON=..., and run this again"
    uv pip install --quiet --python .venv/bin/python "${packages[@]}" \
        || stop "uv could not install the build's tools: mend what it says above and run this again"
else
    [ -x .venv/bin/python ] || "$python" -m venv .venv \
        || stop "$python could not make .venv: mend what it says above and run this again"
    # One that uv made has no pip.
    .venv/bin/python -c 'import pip' 2>/dev/null || .venv/bin/python -m ensurepip \
        || stop ".venv has no pip and cannot be given one: remove .venv and run this again"
    .venv/bin/python -m pip install --quiet --upgrade pip \
        && .venv/bin/python -m pip install --quiet "${packages[@]}" \
        || stop "pip could not install the build's tools: mend what it says above and run this again"
fi
python_version="$(version_of .venv/bin/python)" || stop "the Python of .venv does not run: remove .venv and run this again"
at_least "$python_version" 3.11 || stop ".venv has Python $python_version and 3.11 or newer is needed: remove .venv and run this again"
echo "python $python_version in .venv"

step "Building the extension into .venv"
VIRTUAL_ENV="$PWD/.venv" .venv/bin/maturin develop \
    || stop "the extension was not built: mend what is said above and run this again, which goes on from what was built"

step "Building the page engine"
# Its build runs a Python, which need not be on the PATH.
(export PYTHON3="${PYTHON3:-$PWD/.venv/bin/python}"; cd engines/blitz && cargo build --release) \
    || stop "the page engine was not built: mend what is said above and run this again; only sketches that show a sigil.page.Page need it"

if $install_fonts; then
    step "Installing the instrument fonts for this user"
    .venv/bin/python assets/fonts/install.py \
        || stop "the instrument fonts were not installed: only the tests need them, and --no-fonts leaves them out"
fi

if $run_tests; then
    step "Running the Python package's tests"
    .venv/bin/python -m pytest || stop "some of the package's tests failed: the build is done, and sketches can be run"
    step "Running the primitives' tests"
    cargo test --workspace || stop "some of the primitives' tests failed: the build is done, and sketches can be run"
fi

step "What this machine draws with"
.venv/bin/python -m sigil info || stop "the package does not run: remove .venv and run this again"

cat <<'EOF'

Ready. Try a sketch:

    .venv/bin/python -m sigil render sketches/hello_function.py -o hello.png
    .venv/bin/python -m sigil watch sketches/hello_function.py
EOF
