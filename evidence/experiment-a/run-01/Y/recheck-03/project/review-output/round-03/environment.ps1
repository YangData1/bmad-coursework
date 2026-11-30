$ErrorActionPreference = 'Stop'
$reviewRoot = 'D:\CourseLabs\ExperimentA\run-01\review-Y\project\recheck-03\project'
if ((Get-Location).Path -ne $reviewRoot) { throw 'Unexpected explicit workdir' }
foreach ($reviewName in @('APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY','DB_BUSY_TIMEOUT_MS','COOKIE_SECURE','PYTHONPATH','PYTHONHOME','NODE_OPTIONS','VIRTUAL_ENV','UV_INDEX','UV_DEFAULT_INDEX','UV_INDEX_URL','UV_EXTRA_INDEX_URL','PIP_INDEX_URL','PIP_EXTRA_INDEX_URL','PIP_CONFIG_FILE')) {
    [Environment]::SetEnvironmentVariable($reviewName, $null, 'Process')
}
foreach ($reviewName in @([Environment]::GetEnvironmentVariables('Process').Keys)) {
    if ($reviewName -like 'SMTP_*' -or $reviewName -like 'NPM_CONFIG_*') { [Environment]::SetEnvironmentVariable($reviewName, $null, 'Process') }
}
foreach ($reviewSubdir in @('runtime','runtime/tmp','runtime/uv-cache','runtime/uv-auth','runtime/tool-home','runtime/npm-cache','runtime/build','runtime/pytest')) {
    New-Item -ItemType Directory -Path (Join-Path $reviewRoot $reviewSubdir) -Force | Out-Null
}
$env:TEMP = Join-Path $reviewRoot 'runtime\tmp'
$env:TMP = $env:TEMP
$env:APPDATA = Join-Path $reviewRoot 'runtime\tool-home'
$env:LOCALAPPDATA = $env:APPDATA
$env:UV_NO_CONFIG = '1'
$env:UV_CACHE_DIR = Join-Path $reviewRoot 'runtime\uv-cache'
$env:UV_CREDENTIALS_DIR = Join-Path $reviewRoot 'runtime\uv-auth'
$env:UV_PYTHON_INSTALL_DIR = Join-Path $reviewRoot 'runtime\uv-python'
$env:UV_PROJECT_ENVIRONMENT = Join-Path $reviewRoot 'runtime\.venv'
$env:UV_PYTHON_DOWNLOADS = 'never'
$env:UV_KEYRING_PROVIDER = 'disabled'
$env:UV_NO_SYNC = '1'
$env:PYTHONNOUSERSITE = '1'
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONIOENCODING = 'utf-8'
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
$reviewNpmConfig = Join-Path $reviewRoot 'runtime\npm-empty.rc'
if (-not (Test-Path -LiteralPath $reviewNpmConfig)) { Set-Content -LiteralPath $reviewNpmConfig -Value '' -Encoding ASCII }
$env:NPM_CONFIG_USERCONFIG = $reviewNpmConfig
$env:NPM_CONFIG_GLOBALCONFIG = Join-Path $reviewRoot 'runtime\npm-global-empty.rc'
if (-not (Test-Path -LiteralPath $env:NPM_CONFIG_GLOBALCONFIG)) { Set-Content -LiteralPath $env:NPM_CONFIG_GLOBALCONFIG -Value '' -Encoding ASCII }
$env:NPM_CONFIG_CACHE = Join-Path $reviewRoot 'runtime\npm-cache'
$env:NPM_CONFIG_AUDIT = 'false'
$env:NPM_CONFIG_FUND = 'false'
$env:NPM_CONFIG_UPDATE_NOTIFIER = 'false'
$env:NPM_CONFIG_REGISTRY = 'https://registry.npmjs.org/'
$env:GIT_CONFIG_NOSYSTEM = '1'
$env:GIT_CONFIG_GLOBAL = Join-Path $reviewRoot 'runtime\no-git-config'
$env:PLAYWRIGHT_BROWSERS_PATH = Join-Path $reviewRoot 'runtime\browser-tools'
function Invoke-ReviewLogged([string]$label, [scriptblock]$action) {
    $reviewLog = Join-Path $reviewRoot ('review-output\round-03\' + $label + '-' + [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssfffffff') + '-' + [Guid]::NewGuid().ToString('N').Substring(0,8) + '.log')
    $reviewStamp = [DateTimeOffset]::UtcNow.ToOffset([TimeSpan]::FromHours(8)).ToString('o')
    if ($reviewStamp -ge '2026-11-30T00:00:00') { throw '已到同日边界，停止。' }
    $reviewCommand = $action.ToString()
    @{event='command-start';at=$reviewStamp;label=$label;cwd=(Get-Location).Path;command=$reviewCommand;tool='exec_command / PowerShell -NoProfile'} | ConvertTo-Json -Compress | Add-Content -LiteralPath (Join-Path $reviewRoot 'review-output\round-03\commands.jsonl') -Encoding UTF8
    New-Item -ItemType File -Path $reviewLog -ErrorAction Stop | Out-Null
    & $action 2>&1 | Tee-Object -FilePath $reviewLog
    $reviewExit = if ($null -eq $LASTEXITCODE) { 0 } else { $LASTEXITCODE }
    @{event='command-end';at=[DateTimeOffset]::UtcNow.ToOffset([TimeSpan]::FromHours(8)).ToString('o');label=$label;exit_code=$reviewExit;output=$reviewLog;sha256=(Get-FileHash -LiteralPath $reviewLog -Algorithm SHA256).Hash.ToLowerInvariant()} | ConvertTo-Json -Compress | Add-Content -LiteralPath (Join-Path $reviewRoot 'review-output\round-03\commands.jsonl') -Encoding UTF8
    if ($reviewExit -ne 0) { throw "命令失败，原始输出已保留：$label ($reviewExit)" }
}

