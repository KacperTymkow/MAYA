# Maya installer for Windows 10/11 (Windows PowerShell 5.1 or PowerShell 7).
#
#   irm https://<this-site>/install.ps1 | iex
#
# What it does, in order (the same steps as install.sh):
#   1. checks the system (Windows, 64-bit, free disk);
#   2. installs uv (Python tool manager) if it is missing;
#   3. installs Ollama (runs the language model locally) if it is missing;
#   4. starts Ollama if it is not running;
#   5. downloads Maya and builds its model;
#   6. installs the `maya` command with the tested dependency versions (uv.lock) and checks that it starts.
# It is safe to run again: it updates Maya and skips what is already installed.
#
# Settings (environment variables, all optional):
#   MAYA_SOURCE_URL  zip with the Maya source, URL or local path (default: main branch of the GitHub repository)
#   MAYA_PYTHON      Python version for Maya (default: 3.14, the one Maya is tested on)
#   MAYA_MODEL       name of the model to create in Ollama (default: maya-bielik-1.5b)
#
# Rules for editing this file:
#   - ASCII only: Windows PowerShell 5.1 misreads UTF-8 without a BOM;
#   - never `exit`: with `irm | iex` it would close the user's terminal window, so errors are thrown;
#   - everything stays inside `& { ... }`: a cut-off download does not parse, and nothing leaks into the user's session.

& {
    $ErrorActionPreference = "Stop"
    $ProgressPreference = "SilentlyContinue"  # the progress bar makes downloads very slow in PowerShell 5.1

    $SourceUrl = if ($env:MAYA_SOURCE_URL) { $env:MAYA_SOURCE_URL } else { "https://github.com/KacperTymkow/MAYA/archive/refs/heads/main.zip" }
    $PythonVersion = if ($env:MAYA_PYTHON) { $env:MAYA_PYTHON } else { "3.14" }
    $Model = if ($env:MAYA_MODEL) { $env:MAYA_MODEL } else { "maya-bielik-1.5b" }
    $Modelfile = "modelfiles/bielik-1.5b.Modelfile"
    $MinFreeMB = 6000
    $OllamaUrl = "http://127.0.0.1:11434"

    function Say([string]$Text) { Write-Host "==> $Text" -ForegroundColor Green }
    function Note([string]$Text) { Write-Host "    $Text" }
    function Test-Tool([string]$Name) { [bool](Get-Command $Name -ErrorAction SilentlyContinue) }

    # A native program reports failure only through its exit code, and in 5.1 its stderr (progress messages) would
    # count as an error under "Stop".
    function Invoke-Native([string]$Failure, [scriptblock]$Command) {
        $ErrorActionPreference = "Continue"
        $global:LASTEXITCODE = 0
        & $Command
        if ($LASTEXITCODE -ne 0) { throw "$Failure (exit code $LASTEXITCODE)" }
    }

    # Programs installed a moment ago are not on this session's PATH yet.
    function Add-ToolPaths {
        $dirs = @((Join-Path $HOME ".local\bin"))
        if ($env:LOCALAPPDATA) { $dirs += Join-Path $env:LOCALAPPDATA "Programs\Ollama" }
        foreach ($dir in $dirs) {
            if (($env:PATH -split [IO.Path]::PathSeparator) -notcontains $dir) {
                $env:PATH = $dir + [IO.Path]::PathSeparator + $env:PATH
            }
        }
    }

    # Other installers may call `exit` or change preferences, so each runs in its own PowerShell process.
    function Get-PowerShellExe { if ($PSVersionTable.PSEdition -eq "Core") { "pwsh" } else { "powershell" } }

    function Test-System {
        Say "Checking your system"
        if ($env:OS -ne "Windows_NT") { throw "This installer is for Windows. On Linux use install.sh." }
        if (-not [Environment]::Is64BitOperatingSystem) { throw "Maya needs 64-bit Windows (Ollama does not run on 32-bit)." }
        $freeMB = [math]::Floor((Get-Item -Force $HOME).PSDrive.Free / 1MB)
        if ($freeMB -lt $MinFreeMB) {
            throw "Not enough free disk space for your user folder: $freeMB MB free, about $MinFreeMB MB needed."
        }
        Note "Windows, $freeMB MB free: OK"
    }

    function Install-Uv {
        if (Test-Tool "uv") { Say "uv is already installed"; return }
        Say "Installing uv (Python tool manager, from astral.sh)"
        $shell = Get-PowerShellExe
        # The command from uv's documentation. The execution policy applies to that child process only.
        Invoke-Native "uv could not be installed" { & $shell -NoProfile -ExecutionPolicy ByPass -Command "irm https://astral.sh/uv/install.ps1 | iex" }
        Add-ToolPaths
        if (-not (Test-Tool "uv")) { throw "uv was installed but is not on PATH. Open a new terminal and run this command again." }
    }

    function Install-Ollama {
        if (Test-Tool "ollama") { Say "Ollama is already installed"; return }
        Say "Installing Ollama (runs the language model on your computer, from ollama.com)"
        $shell = Get-PowerShellExe
        # Ollama's own script checks the signature of the installer it downloads; no administrator rights needed.
        Invoke-Native "Ollama could not be installed" { & $shell -NoProfile -Command "irm https://ollama.com/install.ps1 | iex" }
        Add-ToolPaths
        if (-not (Test-Tool "ollama")) { throw "Ollama was installed but is not on PATH. Open a new terminal and run this command again." }
    }

    function Test-OllamaUp {
        try { Invoke-RestMethod "$OllamaUrl/api/version" -TimeoutSec 2 | Out-Null; return $true } catch { return $false }
    }

    function Start-Ollama {
        if (Test-OllamaUp) { Say "Ollama is running"; return }
        Say "Starting Ollama"
        Start-Process -FilePath "ollama" -ArgumentList "serve" -WindowStyle Hidden
        for ($i = 0; $i -lt 60; $i++) {
            Start-Sleep -Seconds 1
            if (Test-OllamaUp) { Note "Ollama started"; return }
        }
        throw "Ollama did not start within a minute. Start it from the Start menu and run this command again."
    }

    function Get-MayaSource([string]$Work) {
        Say "Downloading Maya"
        $zip = Join-Path $Work "maya.zip"
        if (Test-Path -LiteralPath $SourceUrl -PathType Leaf) {
            Copy-Item -LiteralPath $SourceUrl -Destination $zip
        } else {
            try { Invoke-WebRequest -Uri $SourceUrl -OutFile $zip -UseBasicParsing }
            catch { throw "Could not download ${SourceUrl}: $($_.Exception.Message)" }
        }
        $unpacked = Join-Path $Work "src"
        Expand-Archive -LiteralPath $zip -DestinationPath $unpacked
        $project = Get-ChildItem -LiteralPath $unpacked -Directory | Select-Object -First 1
        if (-not $project -or -not (Test-Path (Join-Path $project.FullName "pyproject.toml"))) {
            throw "The downloaded archive does not look like Maya (no pyproject.toml)."
        }
        $project.FullName
    }

    function New-MayaModel([string]$Source) {
        $names = @(Invoke-Native "Could not list Ollama models" { ollama list } | ForEach-Object { ("$_" -split "\s+")[0] })
        if (($names -contains $Model) -or ($names -contains "${Model}:latest")) { Say "Model $Model already exists"; return }
        Say "Building the language model $Model (downloads about 2 GB, once)"
        $file = Join-Path $Source $Modelfile
        Invoke-Native "The language model could not be built" { ollama create $Model -f $file }
    }

    function Install-Maya([string]$Source, [string]$Work) {
        Say "Installing the maya command"
        $pins = Join-Path $Work "constraints.txt"
        # Without the constraints uv would pick the newest dependencies, which nobody tested or audited.
        Invoke-Native "Could not read the tested dependency versions" {
            uv export --quiet --frozen --no-dev --no-emit-project --no-hashes --project $Source --output-file $pins
        }
        Invoke-Native "Maya could not be installed (if Maya is open, close it and run this command again)" {
            uv tool install --force --python $PythonVersion --constraints $pins $Source
        }
        Invoke-Native "Could not add Maya to PATH" { uv tool update-shell }
        $bin = Invoke-Native "Could not find uv's tool folder" { uv tool dir --bin }
        $env:PATH = "$bin" + [IO.Path]::PathSeparator + $env:PATH
        Invoke-Native "The maya command was installed but does not start. Run 'maya --help' to see the error" { maya --help | Out-Null }
    }

    # Windows PowerShell 5.1 may default to TLS versions that GitHub refuses.
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

    $work = Join-Path ([IO.Path]::GetTempPath()) ("maya-install-" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Path $work | Out-Null
    try {
        Test-System
        Add-ToolPaths
        Install-Uv
        Install-Ollama
        Start-Ollama
        $source = Get-MayaSource $work
        New-MayaModel $source
        Install-Maya $source $work
        Say "Maya is installed."
        Note "Open a new terminal (Windows Terminal looks best) and type:  maya"
        Note "On first start Maya asks where to create your archive and what your name is in documents; everything stays on this computer."
        Note "To update later, run the same installer command again."
    } finally {
        Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue
    }
}
