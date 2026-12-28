<#
.SYNOPSIS
Makes this checkout ready to run sketches on Windows, in one step.

.DESCRIPTION
The same as setup.sh does elsewhere. It makes .venv, builds the extension
into it, builds the page engine under engines\blitz and prints what this
machine draws with. The environment is made and filled by uv where uv is on
the PATH, which finds a Python by itself, and by the venv and pip of python
where it is not. The variable PYTHON names another Python either way. Every
step is safe to repeat, so running it again after a pull rebuilds only what
changed.

The instrument fonts are not installed: the script says how to do it by hand.

Nothing here asks for an administrator. A missing toolchain stops the script
with what to install.

.PARAMETER Test
Runs both test suites as well.

.EXAMPLE
powershell -ExecutionPolicy Bypass -File setup.ps1
Everything a sketch needs. Until it is told otherwise Windows runs no script without -ExecutionPolicy Bypass.

.EXAMPLE
powershell -ExecutionPolicy Bypass -File setup.ps1 -Test
The same, then both test suites.
#>
[CmdletBinding()]
param([switch] $Test)

$ErrorActionPreference = 'Stop'
# What a program answered is looked at after each, which says what to do.
$PSNativeCommandUseErrorActionPreference = $false

function Write-Step([string] $text) { Write-Host "`n== $text" -ForegroundColor White }
function Write-Note([string] $text) { Write-Host "note: $text" }
function Stop-Setup([string] $text) { [Console]::Error.WriteLine("setup.ps1: $text"); exit 1 }
function Test-Program([string] $name) { [bool] (Get-Command $name -CommandType Application -ErrorAction SilentlyContinue) }

# The version of a Python, or nothing where it does not run. Windows PowerShell hands no double quotes on to a program.
function Get-PythonVersion([string] $python) {
    $said = & $python -c "import sys; print('%d.%d' % sys.version_info[:2])"
    if ($LASTEXITCODE -eq 0) { [version] "$said" }
}

# The variables this sets are of the session that called it, which has them back in the end.
$variables = @{}
foreach ($name in 'VIRTUAL_ENV', 'PYTHON3', 'RUSTUP_TOOLCHAIN') { $variables[$name] = [Environment]::GetEnvironmentVariable($name) }
Push-Location -LiteralPath $PSScriptRoot
try {
    Write-Step 'Checking what the build needs'

    $withUv = Test-Program 'uv'
    if (-not $withUv) {
        $python = if ($env:PYTHON) { $env:PYTHON } else { 'python' }
        if (-not (Test-Program $python)) { Stop-Setup "$python was not found: install uv from https://docs.astral.sh/uv or Python 3.11 or newer, or name one in the variable PYTHON" }
        # Where no Python is installed, Windows has a python that only leads to its Store.
        $pythonVersion = Get-PythonVersion $python
        if (-not $pythonVersion) { Stop-Setup "$python does not run: install uv from https://docs.astral.sh/uv or Python 3.11 or newer, or name one in the variable PYTHON" }
        if ($pythonVersion -lt [version] '3.11') { Stop-Setup "$python is Python ${pythonVersion}: 3.11 or newer is needed (name another in the variable PYTHON, or install uv, which finds one)" }
    }

    if (-not (Test-Program 'cargo')) { Stop-Setup 'cargo was not found: install Rust from https://rustup.rs' }
    # Rust finds the linker of Visual Studio by itself, off the PATH, and a toolchain of another kind needs none of it.
    $finder = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
    $linker = if (Test-Path -LiteralPath $finder) { & $finder -products '*' -find 'VC\Tools\MSVC\**\link.exe' }
    if (-not $linker) { Write-Note 'no C++ build tools of Visual Studio were found: where the build says that link.exe is missing, install them with "Desktop development with C++" chosen, from https://visualstudio.microsoft.com/visual-cpp-build-tools' }

    # The workspace states the oldest toolchain it builds with. With rustup that release is installed and used for this
    # run alone; without it the script cannot change the toolchain and says so.
    $rustNeeded = (Select-String -LiteralPath 'Cargo.toml' -Pattern '^rust-version *= *"(.*)"' | Select-Object -First 1).Matches[0].Groups[1].Value
    if (-not (Test-Program 'rustc')) { Stop-Setup 'rustc was not found: install Rust from https://rustup.rs' }
    $rustSaid = & rustc --version
    if ($LASTEXITCODE -ne 0) { Stop-Setup 'rustc does not run: install Rust from https://rustup.rs' }
    $rustHave = ("$rustSaid" -split ' ')[1]
    if ([version] ($rustHave -replace '-.*') -lt [version] $rustNeeded) {
        if (-not (Test-Program 'rustup')) { Stop-Setup "rustc is $rustHave and $rustNeeded or newer is needed: update Rust" }
        Write-Host "rustc is $rustHave; installing $rustNeeded for this build"
        & rustup toolchain install $rustNeeded --profile minimal
        if ($LASTEXITCODE -ne 0) { Stop-Setup "Rust $rustNeeded could not be installed: mend what rustup says above and run this again" }
        $env:RUSTUP_TOOLCHAIN = $rustHave = $rustNeeded
    }
    if ($withUv) { Write-Host "uv, rustc $rustHave" } else { Write-Host "python $pythonVersion, rustc $rustHave" }

    Write-Step 'Making .venv'
    $inside = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    # maturin from 1.9 and below 2, said without the signs that a program started by way of cmd would take for a file's.
    $packages = 'maturin~=1.9', 'pytest', 'pyright', 'numpy', 'pillow'
    if ($withUv) {
        if (-not (Test-Path -LiteralPath $inside)) {
            # With no Python named, uv takes one that pyproject.toml allows.
            $named = @(if ($env:PYTHON) { '--python', $env:PYTHON })
            & uv venv --allow-existing @named .venv
            if ($LASTEXITCODE -ne 0) { Stop-Setup 'uv could not make .venv: mend what it says above, or name a Python in the variable PYTHON, and run this again' }
        }
        & uv pip install --quiet --python $inside @packages
        if ($LASTEXITCODE -ne 0) { Stop-Setup "uv could not install the build's tools: mend what it says above and run this again" }
    } else {
        if (-not (Test-Path -LiteralPath $inside)) {
            & $python -m venv .venv
            if ($LASTEXITCODE -ne 0) { Stop-Setup "$python could not make .venv: mend what it says above and run this again" }
        }
        # One that uv made has no pip.
        & $inside -c "import importlib.util, sys; sys.exit(importlib.util.find_spec('pip') is None)"
        if ($LASTEXITCODE -ne 0) {
            & $inside -m ensurepip
            if ($LASTEXITCODE -ne 0) { Stop-Setup '.venv has no pip and cannot be given one: remove .venv and run this again' }
        }
        & $inside -m pip install --quiet --upgrade pip
        if ($LASTEXITCODE -eq 0) { & $inside -m pip install --quiet @packages }
        if ($LASTEXITCODE -ne 0) { Stop-Setup "pip could not install the build's tools: mend what it says above and run this again" }
    }
    $pythonVersion = Get-PythonVersion $inside
    if (-not $pythonVersion) { Stop-Setup 'the Python of .venv does not run: remove .venv and run this again' }
    if ($pythonVersion -lt [version] '3.11') { Stop-Setup ".venv has Python $pythonVersion and 3.11 or newer is needed: remove .venv and run this again" }
    Write-Host "python $pythonVersion in .venv"

    Write-Step 'Building the extension into .venv'
    $env:VIRTUAL_ENV = Join-Path $PSScriptRoot '.venv'
    & (Join-Path $PSScriptRoot '.venv\Scripts\maturin.exe') develop
    if ($LASTEXITCODE -ne 0) { Stop-Setup 'the extension was not built: mend what is said above, close what runs a sketch, since Windows writes over no file that is in use, and run this again, which goes on from what was built' }

    Write-Step 'Building the page engine'
    # Its build runs a Python, which need not be on the PATH.
    if (-not $env:PYTHON3) { $env:PYTHON3 = $inside }
    Push-Location -LiteralPath 'engines\blitz'
    try { & cargo build --release } finally { Pop-Location }
    if ($LASTEXITCODE -ne 0) { Stop-Setup 'the page engine was not built: mend what is said above and run this again; only sketches that show a sigil.page.Page need it' }

    Write-Step 'Installing the instrument fonts for this user'
    Write-Note 'this step is left out, since assets\fonts\install.py knows no Windows. Only the tests need the fonts, and those that do fail without them: to install them select the .ttf files in assets\fonts in the Explorer and choose Install'

    if ($Test) {
        Write-Step "Running the Python package's tests"
        & $inside -m pytest
        if ($LASTEXITCODE -ne 0) { Stop-Setup "some of the package's tests failed: the build is done, and sketches can be run" }
        Write-Step "Running the primitives' tests"
        & cargo test --workspace
        if ($LASTEXITCODE -ne 0) { Stop-Setup "some of the primitives' tests failed: the build is done, and sketches can be run" }
    }

    Write-Step 'What this machine draws with'
    & $inside -m sigil info
    if ($LASTEXITCODE -ne 0) { Stop-Setup 'the package does not run: remove .venv and run this again' }

    Write-Host @'

Ready. Try a sketch:

    .venv\Scripts\python.exe -m sigil render sketches/hello_function.py -o hello.png
    .venv\Scripts\python.exe -m sigil watch sketches/hello_function.py
'@
} finally {
    Pop-Location
    foreach ($name in $variables.Keys) {
        if ($null -eq $variables[$name]) { Remove-Item "Env:$name" -ErrorAction SilentlyContinue } else { Set-Item "Env:$name" $variables[$name] }
    }
}
