# 第一次使用前双击「安装.bat」会运行这个脚本：准备 Python 3.11、安装依赖、下载浏览器内核。重复运行也没关系。
Set-Location -LiteralPath $PSScriptRoot
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}

function Step($text) { Write-Host ""; Write-Host $text -ForegroundColor Cyan }
function Fail($text) {
    Write-Host ""
    Write-Host "安装没有完成：$text" -ForegroundColor Red
    Write-Host "可以把这个窗口截图，拿去问帮你装的人或 AI 助手。"
    exit 1
}

Write-Host "=============================================="
Write-Host "  多平台视频发布工具：安装运行环境（只需要做一次）"
Write-Host "  大约 5~10 分钟，看网速。请不要关这个窗口。"
Write-Host "=============================================="

# 1. uv：负责下载 Python 和依赖
Step "[1/4] 检查 uv（Python 环境管理工具）"
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Host "没找到 uv，正在从官方地址安装（https://astral.sh/uv）……"
    powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
    $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
    if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
        Fail "uv 没装上。请检查网络，或按 https://docs.astral.sh/uv/getting-started/installation/ 手动安装后，再双击「安装.bat」。"
    }
}
Write-Host "uv 已就绪。"

# 2. Python 3.11：装在项目里的 .venv 文件夹，不影响电脑上别的 Python
Step "[2/4] 准备 Python 3.11"
if (-not (Test-Path -LiteralPath ".venv\Scripts\python.exe")) {
    uv venv --python 3.11
    if ($LASTEXITCODE -ne 0) { Fail "Python 环境没建好。请检查网络后再双击「安装.bat」。" }
}
Write-Host "Python 环境已就绪（.venv 文件夹）。"

# 3. 依赖（pyproject.toml 里列的那些）
Step "[3/4] 安装依赖（第一次比较慢）"
uv pip install --python ".venv\Scripts\python.exe" -e .
if ($LASTEXITCODE -ne 0) { Fail "依赖没装上。请检查网络后再双击「安装.bat」。" }

# 4. 浏览器内核：patchright 和 TikTok 用的 playwright 共用同一版 Chromium；国内先走镜像，不行再走官方
Step "[4/4] 下载浏览器内核 Chromium（约 150MB）"
$env:PLAYWRIGHT_DOWNLOAD_HOST = "https://npmmirror.com/mirrors/playwright"
& ".venv\Scripts\patchright.exe" install chromium
if ($LASTEXITCODE -ne 0) {
    Write-Host "国内镜像没下载成功，换官方地址再试一次……"
    Remove-Item Env:PLAYWRIGHT_DOWNLOAD_HOST -ErrorAction SilentlyContinue
    & ".venv\Scripts\patchright.exe" install chromium
    if ($LASTEXITCODE -ne 0) { Fail "浏览器内核没下载下来。请检查网络后再双击「安装.bat」。" }
}
& ".venv\Scripts\playwright.exe" install chromium
if ($LASTEXITCODE -ne 0) { Fail "TikTok 用的浏览器内核没装好。请检查网络后再双击「安装.bat」。" }

if (-not (Test-Path -LiteralPath "conf.py")) { Copy-Item -LiteralPath "conf.example.py" -Destination "conf.py" }

Write-Host ""
Write-Host "==============================================" -ForegroundColor Green
Write-Host "  安装完成！以后双击「发视频.bat」就能用。" -ForegroundColor Green
Write-Host "  第一次用：先选菜单 3，把要发的平台逐个登录一遍。" -ForegroundColor Green
Write-Host "  发 YouTube 需要电脑上装有 Google Chrome 浏览器。" -ForegroundColor Green
Write-Host "==============================================" -ForegroundColor Green
