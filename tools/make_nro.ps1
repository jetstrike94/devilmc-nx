# devilmc-nx (2026-12-20): makes devilmc-nx.nro from your own copy of the game. Nothing is downloaded or uploaded.
#
#   make_nro.bat "C:\games\Devil May Cry 4.iso"        a disc image,
#   make_nro.bat C:\games\dmc4                         or the folder it was extracted to (the one with default.xex)
#
#   -Jobs N    compile N files at once (default: by the processor and the free memory)
#   -NoPgo     do not make the profile's path (see step 5); the NRO is slower
#   -CheckOnly look for the tools and the game, build nothing
#
# The steps, each with its log in out\make_nro\, each left out when an earlier run has finished it:
#   1. the tools and the game's default.xex are checked;
#   2. the shader compiler of the renderer's own shaders (glslang) and 3. the code generator (rexglue) are built for this PC;
#   4. the code generator translates default.xex to C++ (app\generated) and tools\post_codegen.py goes over it;
#   5. devkitA64 builds the Switch program from that code, with LTO and this repository's profile (pgo-inplace\).
# The result holds the game's code: it is for your own Switch. Do not share it.
param([Parameter(Position = 0)][string]$Game = "", [int]$Jobs = 0, [switch]$NoPgo, [switch]$CheckOnly)
$ErrorActionPreference = "Stop"
$XexSha = "73472b0348d4abf23a27c80ee6c5ec7f3894783c6b816d38f670af4fe74b0a38"
# GCC finds a function in a profile by its source file's path too (docs/building.md, section 4): the path the profile was
# trained at. Step 5 builds through a junction of that name when the repository is somewhere else.
$Trained = "D:\360ports\X360-Games\DMC4\dmc4-nx"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path.TrimEnd("\")
$logs = Join-Path $root "out\make_nro"
$cmd = Join-Path $env:SystemRoot "System32\cmd.exe"

function Stop-Build([string]$Text) { Write-Host ""; Write-Host "STOPPED: $Text" -ForegroundColor Red; exit 1 }

function Invoke-Python {
    # its exit code; what it says is kept in $said (Windows PowerShell would turn a warning into an error)
    $ErrorActionPreference = "Continue"
    $script:said = & "$py\python.exe" @args 2>&1 | ForEach-Object { "$_" }
    return $LASTEXITCODE
}

function Invoke-Step([string]$Name, [string]$Log, [string]$Command) {
    $file = Join-Path $logs $Log
    Write-Host ("{0:HH:mm}  {1}" -f (Get-Date), $Name)
    $start = Get-Date
    # through a file: cmd takes quotes out of a command line of its own accord
    $step = Join-Path $logs "step.cmd"
    Set-Content -Encoding ascii $step "@echo off", $Command, "exit /b %ERRORLEVEL%"
    & $cmd /d /c "$step > $file 2>&1"
    if ($LASTEXITCODE -ne 0) {
        Get-Content $file -Tail 25 | ForEach-Object { Write-Host "    $_" }
        Stop-Build "$Name failed. The whole log: $file"
    }
    Write-Host ("       done in {0:N0} min" -f [math]::Ceiling(((Get-Date) - $start).TotalMinutes))
}

# --- 1. the tools -----------------------------------------------------------------------------------------------------
if ($root -match "[ '&()]") { Stop-Build "the folder's path has a space or a special character ($root). Move it to a short path such as C:\devilmc-nx." }
if ($root.Length -gt 60) { Stop-Build "the folder's path is too long ($root). Move it to a short path such as C:\devilmc-nx." }
$missing = @()

$vs = $env:VSROOT
if (-not $vs) {
    $vswhere = Join-Path ${env:ProgramFiles(x86)} "Microsoft Visual Studio\Installer\vswhere.exe"
    if (Test-Path $vswhere) {
        $vs = & $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath | Select-Object -First 1
    }
}
if (-not $vs -or -not (Test-Path "$vs\VC\Auxiliary\Build\vcvars64.bat")) {
    $missing += "Visual Studio or its Build Tools, with `"Desktop development with C++`" (https://visualstudio.microsoft.com/downloads/)"
} else {
    if (-not (Test-Path "$vs\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe")) { $missing += "Visual Studio's component `"C++ CMake tools for Windows`"" }
    $clang = @("C:\devkitPro\msys2\clang64\bin", "C:\Program Files\LLVM\bin", "$vs\VC\Tools\Llvm\x64\bin") | Where-Object { Test-Path "$_\clang++.exe" } | Select-Object -First 1
    if (-not $clang) { $missing += "Visual Studio's component `"C++ Clang Compiler for Windows`"" }
}

foreach ($f in "devkitA64\bin\aarch64-none-elf-g++.exe", "libnx\lib\libdeko3d.a", "libnx\lib\libnx.a", "tools\bin\elf2nro.exe", "tools\bin\nacptool.exe", "tools\bin\uam.exe") {
    if (-not (Test-Path "C:\devkitPro\$f")) { $missing += "devkitPro's Switch tools in C:\devkitPro (https://devkitpro.org/wiki/Getting_Started; choose Switch Development). Not found: $f"; break }
}

$py = $env:PYDIR
if (-not $py) {
    $candidates = @()
    foreach ($v in "3.11", "3.12", "3.13", "3.14") {
        $candidates += "$env:LOCALAPPDATA\Programs\Python\Python$($v.Replace('.', ''))"
        $candidates += "$env:ProgramFiles\Python$($v.Replace('.', ''))"
    }
    $py = $candidates | Where-Object { Test-Path "$_\python.exe" } | Select-Object -First 1
}
if (-not $py -or -not (Test-Path "$py\python.exe")) {
    $missing += "Python 3.11 or later from https://www.python.org/downloads/ (or set PYDIR to its folder)"
} else {
    if ((Invoke-Python "-c" "import numpy, xxhash, PIL") -ne 0) { $missing += "three Python packages. Install them with:  & `"$py\python.exe`" -m pip install numpy xxhash pillow" }
}

$free = [math]::Floor((Get-PSDrive $root.Substring(0, 1)).Free / 1GB)
if ($free -lt 15) { $missing += "free disk space: $free GB on $($root.Substring(0, 2)), the build needs 15 GB" }
if ($missing) {
    Write-Host "Still needed:" -ForegroundColor Yellow
    $missing | ForEach-Object { Write-Host "  - $_" }
    exit 1
}
Write-Host "Tools:  $vs"; Write-Host "        C:\devkitPro"; Write-Host "        $py"

# --- 1. the game ------------------------------------------------------------------------------------------------------
$xex = Join-Path $root "app\assets\default.xex"
New-Item -ItemType Directory -Force $logs | Out-Null
function Test-Xex([string]$Path) { (Test-Path -LiteralPath $Path) -and ((Get-FileHash -Algorithm SHA256 -LiteralPath $Path).Hash -eq $XexSha) }
if ($Game) {
    if (-not (Test-Path -LiteralPath $Game)) { Stop-Build "there is no $Game" }
    $from = Join-Path $root "out\make_nro\xex"
    if (Test-Path -LiteralPath $Game -PathType Container) {
        $source = Join-Path $Game "default.xex"
        if (-not (Test-Path -LiteralPath $source)) { Stop-Build "there is no default.xex in $Game" }
    } else {
        Write-Host "Reading default.xex from the disc image..."
        $read = Invoke-Python "$root\tools\extract_iso.py" $Game "-o" $from "--xex-only"
        $source = Join-Path $from "default.xex"
        if ($read -ne 0 -or -not (Test-Path $source)) { $script:said | Select-Object -Last 5; Stop-Build "default.xex could not be read from $Game" }
    }
    if (-not (Test-Xex $source)) { Stop-Build "this default.xex is not the version the port is made for (the Xbox 360 disc, without a title update)" }
    if (-not (Test-Xex $xex)) {
        New-Item -ItemType Directory -Force (Split-Path $xex) | Out-Null
        Copy-Item -LiteralPath $source $xex
        (Get-Item $xex).IsReadOnly = $false
    }
}
if (-not (Test-Xex $xex)) { Stop-Build "give your copy of the game:  make_nro.bat `"C:\games\Devil May Cry 4.iso`"  (or the folder with default.xex)" }
Write-Host "Game:   default.xex is the right version"

if ($Jobs -le 0) {
    $memory = [math]::Floor((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB)
    $Jobs = [math]::Max(2, [math]::Min([Environment]::ProcessorCount - 2, [math]::Floor($memory / 1.5)))
}
Write-Host "Jobs:   $Jobs"
if ($CheckOnly) { Write-Host "Everything needed is here."; exit 0 }

$env:VSROOT = $vs
$env:PYDIR = $py
$env:DEVKITPRO = "C:/devkitPro"
$begin = Get-Date

# --- 2. and 3. the PC tools -------------------------------------------------------------------------------------------
if (-not (Test-Path "$root\out\glslang\StandAlone\glslangValidator.exe")) {
    Invoke-Step "Building the shader compiler (glslang)" "glslang.log" "call ""$root\tools\build_glslang.bat"""
}
$rexglue = "$root\sdk\out\win-amd64\rexglue.exe"
if (-not (Test-Path $rexglue)) {
    Invoke-Step "Setting up the code generator" "host_configure.log" "call ""$root\tools\cfg_host.bat"""
    Invoke-Step "Building the code generator" "host_build.log" "call ""$root\tools\pc_env.bat"" && cmake --build ""$root\out\host"" --target rexglue -j $Jobs"
}

# --- 4. the game's code -----------------------------------------------------------------------------------------------
$done = Join-Path $logs "code.done"
if (-not (Test-Path $done)) {
    Invoke-Step "Translating the game's code" "codegen.log" "powershell -NoProfile -ExecutionPolicy Bypass -File ""$root\tools\codegen.ps1"" -Log ""$logs\rexglue.log"""
    Invoke-Step "Going over the translated code (the longest silent step)" "post_codegen.log" "call ""$root\tools\pc_env.bat"" && python ""$root\tools\post_codegen.py"""
    Set-Content -Encoding ascii $done (Get-Date -Format s)
}

# --- 5. the Switch program --------------------------------------------------------------------------------------------
New-Item -ItemType Directory -Force "$root\app\out\renut_switch_release" | Out-Null
$table = "$root\app\out\renut_switch_release\shader_cache_switch.cpp"
if (-not (Test-Path $table) -or (Get-FileHash $table).Hash -ne (Get-FileHash "$root\app\config\shader_table.cpp").Hash) { Copy-Item "$root\app\config\shader_table.cpp" $table }

$at = $root
$extra = "-DBANJO_PGO=use -DBANJO_SWITCH_LTO=ON -DBANJO_RENUT_RELEASE_SHADERS=ON -DREX_SWITCH_OPUS=OFF"
$junction = $false
$drive = $false
if ($root -ne $Trained) {
    if (-not $NoPgo -and -not (Test-Path $Trained)) {
        try {
            if (-not (Test-Path "D:\")) {
                # no drive D: on this PC: the letter means a folder of this repository until the build ends
                New-Item -ItemType Directory -Force "$root\out\make_nro\drive" | Out-Null
                & subst.exe D: "$root\out\make_nro\drive"
                if ($LASTEXITCODE -eq 0) { $drive = $true }
            }
            New-Item -ItemType Directory -Force (Split-Path $Trained) | Out-Null
            New-Item -ItemType Junction -Path $Trained -Target $root | Out-Null
            $junction = $true
            $at = $Trained
            Write-Host "       $Trained means this folder until the build ends (the profile was made at that path)"
        } catch {
            Write-Host "       $Trained cannot be made here: $($_.Exception.Message)" -ForegroundColor Yellow
        }
    }
    if ($at -eq $root) {
        Write-Host "       building without most of the profile: the game runs slower" -ForegroundColor Yellow
        $extra += " -DRENUT_PGO_OTHER_PATH=ON"
    }
}
try {
    # a folder configured at another path cannot be used again
    $build = "$at\app\out\switch-pgo-use"
    $cache = "$root\app\out\switch-pgo-use\CMakeCache.txt"
    if ((Test-Path $cache) -and -not (Select-String -Quiet -SimpleMatch -Path $cache -Pattern ("CMAKE_HOME_DIRECTORY:INTERNAL=" + ("$at\app").Replace("\", "/")))) {
        Stop-Build "app\out\switch-pgo-use was made at another path: delete that folder and run this again"
    }
    $env:BUILD_DIR = $build
    $env:CMAKE_EXTRA = $extra
    $env:GUARD_FORMS = "OFF"
    $env:IN_PLACE = "ON"
    $env:JOBS = "$Jobs"
    $env:PATH = "$env:PATH;C:\devkitPro\msys2\usr\bin"  # make, for GCC's side by side link; last, so nothing of the build's is replaced
    Invoke-Step "Building the Switch program" "switch.log" "call ""$at\tools\build_switch.bat"""
} finally {
    if ($junction) { & $cmd /d /c "rmdir ""$Trained""" }  # the junction only, not what it points at
    if ($drive) { & subst.exe D: /D }
}
$nro = "$root\app\out\switch-pgo-use\renut.nro"
if (-not (Test-Path $nro)) { Stop-Build "the build made no NRO (see $logs\switch.log)" }
Copy-Item $nro "$root\devilmc-nx.nro"
Write-Host ""
Write-Host ("DONE in {0:N0} min: {1}" -f ((Get-Date) - $begin).TotalMinutes, "$root\devilmc-nx.nro") -ForegroundColor Green
Write-Host "Give this file to the web installer. It holds the game's code: keep it for yourself."
