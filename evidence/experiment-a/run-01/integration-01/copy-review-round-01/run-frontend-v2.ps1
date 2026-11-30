param([ValidateSet('prepare','versions','install','test','build')][string]$Action)
$ErrorActionPreference='Stop'
$root=(Get-Location).Path
if($root -ne 'D:\CourseLabs\ExperimentA\run-01\integration-copy-review\project'){throw 'cwd mismatch'}
$out=Join-Path $root 'review-output/copy-round-01'
$runtime=Join-Path $root 'runtime/copy-round-01'
$frontend=Join-Path $runtime 'frontend'
if($Action -eq 'prepare'){
  if(Test-Path -LiteralPath $runtime){throw 'Runtime already exists; refusing to overwrite'}
  New-Item -ItemType Directory -Path $frontend | Out-Null
  $manifest=Get-Content -LiteralPath 'PRODUCT-MANIFEST.json' -Raw | ConvertFrom-Json
  $copied=@()
  foreach($row in $manifest){
    if(-not $row.path.StartsWith('frontend/')){continue}
    $destination=Join-Path $runtime $row.path
    New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($destination)) -Force | Out-Null
    Copy-Item -LiteralPath (Join-Path $root $row.path) -Destination $destination
    $hash=(Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash.ToLowerInvariant()
    if($hash -ne $row.sha256){throw "Copy mismatch $($row.path)"}
    $copied+=[ordered]@{path=$row.path;bytes=$row.bytes;sha256=$hash}
  }
  foreach($folder in @('home','appdata','localappdata','temp','npm-cache','config')){New-Item -ItemType Directory -Path (Join-Path $runtime $folder) | Out-Null}
  [IO.File]::WriteAllText((Join-Path $runtime 'config/user.npmrc'),'')
  [IO.File]::WriteAllText((Join-Path $runtime 'config/global.npmrc'),'')
  [ordered]@{runtime=$runtime;files=$copied;copied_count=$copied.Count;source='PRODUCT-MANIFEST.json frontend whitelist';old_dependencies_reused=$false} | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath (Join-Path $out 'runtime-preparation.json') -Encoding utf8
  Write-Output "Prepared $($copied.Count) frontend files; no existing dependencies copied."
  exit 0
}
if(-not(Test-Path -LiteralPath $frontend)){throw 'prepare required'}
$node=(Get-Command node.exe).Source
$npmCli=Join-Path ([IO.Path]::GetDirectoryName($node)) 'node_modules/npm/bin/npm-cli.js'
$argsByAction=@{
  versions=@('--version');
  install=@('ci','--ignore-scripts','--no-audit','--no-fund');
  test=@('test','--','--test-reporter=tap');
  build=@('run','build')
}
$start=[Diagnostics.ProcessStartInfo]::new()
$start.FileName=$node
$start.WorkingDirectory=$frontend
$start.UseShellExecute=$false
$start.CreateNoWindow=$true
$start.RedirectStandardOutput=$true
$start.RedirectStandardError=$true
$start.StandardOutputEncoding=[Text.Encoding]::UTF8
$start.StandardErrorEncoding=[Text.Encoding]::UTF8
$start.ArgumentList.Add($npmCli)
foreach($arg in $argsByAction[$Action]){$start.ArgumentList.Add($arg)}
$start.Environment.Clear()
$start.Environment['SystemRoot']=$env:SystemRoot
$start.Environment['WINDIR']=$env:SystemRoot
$start.Environment['ComSpec']=Join-Path $env:SystemRoot 'System32/cmd.exe'
$start.Environment['Path']=([IO.Path]::GetDirectoryName($node))+';'+(Join-Path $env:SystemRoot 'System32')+';'+$env:SystemRoot
$start.Environment['PATHEXT']='.COM;.EXE;.BAT;.CMD'
$start.Environment['HOME']=Join-Path $runtime 'home'
$start.Environment['USERPROFILE']=Join-Path $runtime 'home'
$start.Environment['APPDATA']=Join-Path $runtime 'appdata'
$start.Environment['LOCALAPPDATA']=Join-Path $runtime 'localappdata'
$start.Environment['TEMP']=Join-Path $runtime 'temp'
$start.Environment['TMP']=Join-Path $runtime 'temp'
$start.Environment['npm_config_userconfig']=Join-Path $runtime 'config/user.npmrc'
$start.Environment['npm_config_globalconfig']=Join-Path $runtime 'config/global.npmrc'
$start.Environment['npm_config_cache']=Join-Path $runtime 'npm-cache'
$start.Environment['npm_config_registry']='https://registry.npmjs.org/'
$start.Environment['npm_config_update_notifier']='false'
$start.Environment['npm_config_audit']='false'
$start.Environment['npm_config_fund']='false'
$start.Environment['npm_config_ignore_scripts']='true'
$start.Environment['NO_COLOR']='1'
$started=[DateTimeOffset]::Now.ToOffset([TimeSpan]::FromHours(8)).ToString('o')
$process=[Diagnostics.Process]::Start($start)
$stdoutTask=$process.StandardOutput.ReadToEndAsync()
$stderrTask=$process.StandardError.ReadToEndAsync()
$process.WaitForExit()
$stdout=$stdoutTask.GetAwaiter().GetResult()
$stderr=$stderrTask.GetAwaiter().GetResult()
[IO.File]::WriteAllText((Join-Path $out ("frontend-$Action.stdout.log")),$stdout,[Text.UTF8Encoding]::new($false))
[IO.File]::WriteAllText((Join-Path $out ("frontend-$Action.stderr.log")),$stderr,[Text.UTF8Encoding]::new($false))
$metadata=[ordered]@{action=$Action;started_at=$started;ended_at=[DateTimeOffset]::Now.ToOffset([TimeSpan]::FromHours(8)).ToString('o');cwd=$frontend;executable=$node;arguments=@($npmCli)+$argsByAction[$Action];exit_code=$process.ExitCode;environment_inheritance=$false;personal_config_read=$false;stdout="frontend-$Action.stdout.log";stderr="frontend-$Action.stderr.log"}
if($Action -eq 'test'){
  $summary=@{}
  foreach($line in ($stdout -split "`n")){if($line -match '^(?:#|ℹ) (tests|suites|pass|fail|cancelled|skipped|todo|duration_ms) (.+)'){$summary[$matches[1]]=$matches[2].Trim()}}
  $metadata['summary']=$summary
}
$metadata | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath (Join-Path $out ("frontend-$Action.json")) -Encoding utf8
$metadata | ConvertTo-Json -Depth 10
if($Action -ne 'test'){Write-Output $stdout;Write-Output $stderr}
exit $process.ExitCode
