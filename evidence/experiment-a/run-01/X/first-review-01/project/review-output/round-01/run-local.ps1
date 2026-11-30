param([Parameter(Mandatory=$true)][string]$Label,[Parameter(Mandatory=$true)][string]$Program,[string[]]$Arguments=@())
$ErrorActionPreference='Stop'
$root='D:\CourseLabs\ExperimentA\run-01\review-X\project'
Set-Location -LiteralPath $root
$rt=Join-Path $root 'runtime'
foreach($name in @('tmp','uv-cache','uv-python','tool-config','npm-cache','pycache')) { [IO.Directory]::CreateDirectory((Join-Path $rt $name)) | Out-Null }
foreach($name in @('npm-user.npmrc','npm-global.npmrc')) { $p=Join-Path $rt ('tool-config\'+$name); if(-not (Test-Path -LiteralPath $p)) { [IO.File]::WriteAllText($p,'') } }
foreach($entry in @(Get-ChildItem Env:)) { if($entry.Name -match '^(SMTP_|UV_|NPM_CONFIG_|PYTEST_|PYTHON|APP_MODE$|DATABASE_PATH$|SECRET_KEY$|OTP_HMAC_KEY$|COOKIE_SECURE$|DB_BUSY_TIMEOUT_MS$|NODE_OPTIONS$|VIRTUAL_ENV$)') { [Environment]::SetEnvironmentVariable($entry.Name,$null,'Process') } }
$env:UV_NO_CONFIG='1'; $env:UV_NO_ENV_FILE='1'; $env:UV_CACHE_DIR=Join-Path $rt 'uv-cache'; $env:UV_PYTHON_INSTALL_DIR=Join-Path $rt 'uv-python'
$env:UV_PYTHON_DOWNLOADS='never'; $env:UV_PYTHON='D:\experiments\python3145\python.exe'; $env:UV_PROJECT_ENVIRONMENT=Join-Path $root '.venv'
$env:NPM_CONFIG_USERCONFIG=Join-Path $rt 'tool-config\npm-user.npmrc'; $env:NPM_CONFIG_GLOBALCONFIG=Join-Path $rt 'tool-config\npm-global.npmrc'; $env:NPM_CONFIG_CACHE=Join-Path $rt 'npm-cache'
$env:NPM_CONFIG_AUDIT='false'; $env:NPM_CONFIG_FUND='false'; $env:NPM_CONFIG_UPDATE_NOTIFIER='false'
$env:TEMP=Join-Path $rt 'tmp'; $env:TMP=$env:TEMP; $env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONNOUSERSITE='1'; $env:PYTHONUTF8='1'; $env:PYTHONIOENCODING='utf-8'
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'; $env:PYTHONPYCACHEPREFIX=Join-Path $rt 'pycache'
$log=Join-Path $root ('review-output\round-01\'+$Label+'.log')
if(Test-Path -LiteralPath $log) { throw 'Refuse to overwrite command evidence' }
$started=[DateTimeOffset]::Now.ToString('o')
$ErrorActionPreference='Continue'
& $Program @Arguments 2>&1 | Tee-Object -FilePath $log
$code=$LASTEXITCODE
$ErrorActionPreference='Stop'
$record=[ordered]@{started_at=$started;ended_at=[DateTimeOffset]::Now.ToString('o');cwd=$root;tool='exec_command / run-local.ps1';program=$Program;arguments=$Arguments;exit_code=$code;output=('review-output/round-01/'+$Label+'.log');configuration='PowerShell -NoProfile; uv no-config/no-env-file; npm user/global empty config; cache/tmp under runtime; Python no user site/bytecode; pytest plugin autoload disabled; inherited application/SMTP/tool overrides cleared'}
[IO.File]::AppendAllText((Join-Path $root 'review-output\round-01\commands.jsonl'),($record | ConvertTo-Json -Depth 5 -Compress)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
exit $code
