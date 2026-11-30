param([Parameter(Mandatory=$true)][string]$Command)
$logPath = Join-Path $PSScriptRoot 'commands.log'
$stamp = [DateTimeOffset]::UtcNow.ToOffset([TimeSpan]::FromHours(8))
if ($stamp.Date -ge [datetime]'2026-11-30') { throw '已跨过北京时间截止边界，停止执行。' }
$outputDirectory = Join-Path $PSScriptRoot 'command-output'
New-Item -ItemType Directory -Force -Path $outputDirectory | Out-Null
$outputPath = Join-Path $outputDirectory ($stamp.ToString('yyyyMMdd-HHmmss-fff') + '-' + [guid]::NewGuid().ToString('N').Substring(0,8) + '.log')
Add-Content -LiteralPath $logPath -Encoding utf8 -Value ("`n## " + $stamp.ToString('yyyy-MM-dd HH:mm:ss zzz') + "`n" + $Command + "`nOutput: command-output/" + [IO.Path]::GetFileName($outputPath))
$global:LASTEXITCODE = 0
try {
    & ([scriptblock]::Create($Command)) *>&1 | Tee-Object -FilePath $outputPath
    $code = $LASTEXITCODE
    Add-Content -LiteralPath $logPath -Encoding utf8 -Value ("Exit code: " + $code)
    if ($code -ne 0) { exit $code }
} catch {
    Add-Content -LiteralPath $logPath -Encoding utf8 -Value $_.ToString()
    throw
}
