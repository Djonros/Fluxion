# Install llama-cpp-python (CPU, AVX2) into the current Python environment.
# Roadmap 18.5: no prebuilt wheels exist for Python 3.14, so we build from
# source with the VS2022 toolchain (cl.exe + bundled CMake).
# Interpreter: $env:FLUXION_PYTHON (set by fluxion-setup.bat) or python from
# PATH. Inside a virtual environment pip's --user is not allowed, so it is
# only used for a system interpreter.
param([switch]$Gpu)

$ErrorActionPreference = "Stop"
$py = if ($env:FLUXION_PYTHON) { $env:FLUXION_PYTHON } else { "python" }
$inVenv = (& $py -c "import sys; print(sys.prefix != sys.base_prefix)").Trim() -eq "True"
$userFlag = if ($inVenv) { "" } else { "--user" }
$vs = "C:\Program Files\Microsoft Visual Studio\2022\Community"
$vcvars = Join-Path $vs "VC\Auxiliary\Build\vcvars64.bat"
$cmakeDir = Join-Path $vs "Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin"
if (-not (Test-Path $vcvars)) { throw "vcvars64.bat not found: $vcvars" }

# Windows MAX_PATH workaround: pip extracts the sdist into TMP under a name
# longer than 260 chars (vendored llama.cpp web-ui). Keep TMP short.
New-Item -ItemType Directory -Force -Path "C:\t" | Out-Null

if ($Gpu) {
    # GPU pack (CUDA): prebuilt wheel from the llama-cpp-python extra index.
    # Requires a matching CUDA runtime; fails with a clear error if absent.
    Write-Host "[llamacpp] installing GPU pack (CUDA wheel)..." -ForegroundColor Cyan
    cmd /c "`"$vcvars`" && set PATH=$cmakeDir;%PATH% && set TMP=C:\t&& set TEMP=C:\t&& `"$py`" -m pip install $userFlag --upgrade llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cu124"
    if ($LASTEXITCODE -ne 0) { throw "pip install failed with code $LASTEXITCODE" }
} else {
    Write-Host "[llamacpp] building CPU (AVX2) from source - 10-15 min..." -ForegroundColor Cyan
    # Fast path first (a prebuilt wheel may exist for this Python version).
    cmd /c "`"$vcvars`" && set PATH=$cmakeDir;%PATH% && set TMP=C:\t&& set TEMP=C:\t&& `"$py`" -m pip install $userFlag --upgrade llama-cpp-python"
    if ($LASTEXITCODE -eq 0) {
        # Done via wheel, nothing else to do.
    } else {
        Write-Host "[llamacpp] wheel unavailable - staging the sdist (MAX_PATH-safe)..." -ForegroundColor Cyan
        $stage = "C:\t\llcp"
        $dist = "C:\t\llcp_dist"
        Remove-Item -LiteralPath $stage, $dist -Recurse -Force -ErrorAction SilentlyContinue
        New-Item -ItemType Directory -Force -Path $dist | Out-Null
        $json = Invoke-RestMethod -Uri "https://pypi.org/pypi/llama-cpp-python/json" -TimeoutSec 60
        $url = ($json.urls | Where-Object { $_.packagetype -eq "sdist" } | Select-Object -First 1).url
        if (-not $url) { throw "sdist not found on PyPI" }
        Invoke-WebRequest -Uri $url -OutFile "$dist\sdist.tar.gz" -TimeoutSec 600
        # Extract with Python tarfile, skipping entries whose path exceeds the
        # Windows limit; only vendored web-ui sources are affected, the build
        # does not need them.
        Set-Content -LiteralPath "C:\t\fluxion_extract_sdist.py" -Encoding Ascii -Value @'
import os
import sys
import tarfile

src, dest = sys.argv[1], sys.argv[2]
limit = 250
os.makedirs(dest, exist_ok=True)
skipped = 0
with tarfile.open(src, "r:gz") as tf:
    for m in tf:
        target = os.path.join(dest, m.name)
        if len(target) > limit:
            skipped += 1
            continue
        if m.isdir():
            os.makedirs(target, exist_ok=True)
        elif m.isfile():
            os.makedirs(os.path.dirname(target), exist_ok=True)
            f = tf.extractfile(m)
            if f is None:
                continue
            with f, open(target, "wb") as out:
                out.write(f.read())
print("extracted, skipped:", skipped)
'@
        & $py "C:\t\fluxion_extract_sdist.py" "$dist\sdist.tar.gz" $stage
        if ($LASTEXITCODE -ne 0) { throw "sdist extraction failed" }
        $srcDir = Get-ChildItem -LiteralPath $stage -Directory | Select-Object -First 1
        if (-not $srcDir) { throw "sdist extraction produced no directory" }
        cmd /c "`"$vcvars`" && set PATH=$cmakeDir;%PATH% && set TMP=C:\t&& set TEMP=C:\t&& `"$py`" -m pip install $userFlag --upgrade `"$($srcDir.FullName)`""
        if ($LASTEXITCODE -ne 0) { throw "pip install failed with code $LASTEXITCODE" }
    }
}

& $py -c "import llama_cpp; print('llama_cpp', llama_cpp.__version__, 'OK')"
