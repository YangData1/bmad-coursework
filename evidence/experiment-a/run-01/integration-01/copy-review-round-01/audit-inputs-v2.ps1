param([ValidateSet('start','end')][string]$Phase='start')
$ErrorActionPreference='Stop'
$reviewRoot=(Get-Location).Path
if ($reviewRoot -ne 'D:\CourseLabs\ExperimentA\run-01\integration-copy-review\project') { throw 'cwd mismatch' }
$reviewOut=Join-Path $reviewRoot 'review-output/copy-round-01'
$initial=Get-Content -LiteralPath (Join-Path $reviewOut 'initial-index.json') -Raw | ConvertFrom-Json
$index=Get-Content -LiteralPath 'REVIEW-INPUTS.json' -Raw | ConvertFrom-Json
$standards=Get-Content -LiteralPath 'REVIEW-STANDARDS-MANIFEST.json' -Raw | ConvertFrom-Json
$submission=Get-Content -LiteralPath 'SUBMISSION-MANIFEST.json' -Raw | ConvertFrom-Json
$rootPrefix=$reviewRoot.TrimEnd('\')+'\'
$items=@()
$problems=@()
foreach ($entry in $index.files) {
    $full=[IO.Path]::GetFullPath((Join-Path $reviewRoot $entry.path))
    if (-not $full.StartsWith($rootPrefix,[StringComparison]::OrdinalIgnoreCase)) { throw "Outside project: $($entry.path)" }
    $checkPath=$full
    while ($checkPath -ne $reviewRoot) {
        if (Test-Path -LiteralPath $checkPath) {
            $component=Get-Item -LiteralPath $checkPath -Force
            if ($component.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Reparse point: $($entry.path)" }
        }
        $checkPath=[IO.Path]::GetDirectoryName($checkPath)
    }
    $exists=Test-Path -LiteralPath $full -PathType Leaf
    $length=$null; $hash=$null
    if ($exists) { $length=(Get-Item -LiteralPath $full -Force).Length; $hash=(Get-FileHash -LiteralPath $full -Algorithm SHA256).Hash.ToLowerInvariant() }
    $ok=$exists -and $length -eq $entry.bytes -and $hash -eq $entry.sha256
    $row=[ordered]@{path=$entry.path;exists=$exists;expected_bytes=$entry.bytes;actual_bytes=$length;expected_sha256=$entry.sha256;actual_sha256=$hash;match=$ok}
    $items+=,$row
    if (-not $ok) { $problems+=,$row }
}
$indexHash=(Get-FileHash -LiteralPath 'REVIEW-INPUTS.json' -Algorithm SHA256).Hash.ToLowerInvariant()
$counts=[ordered]@{product=@($submission.product_files).Count;standards=@($standards).Count;baseline=@($index.files | Where-Object {$_.path.StartsWith('baseline/code/')}).Count;supporting=@($submission.supporting_files).Count;protected=@($index.files).Count;protected_unique=@($index.files.path | Sort-Object -Unique).Count}
$declaredChecks=($index.condition -eq 'integration-copy-closeout') -and ($index.round -eq 'copy-round-01') -and (($index.stories -join '+') -eq '1.7+2.1') -and ($index.baseline_commit -eq '7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5') -and ((Get-Content -LiteralPath 'BASELINE-ID.txt' -Raw).Trim() -eq $index.baseline_commit) -and ($counts.product -eq 134) -and ($counts.standards -eq 202) -and ($counts.baseline -eq 111) -and ($counts.supporting -eq 30) -and ($counts.protected -eq 481) -and ($counts.protected_unique -eq 481)
$lookup=@{}; foreach($entry in $index.files){$lookup[$entry.path]=$entry}
$crossErrors=@()
foreach($entry in (@($submission.product_files)+@($standards)+@($submission.supporting_files))){ $other=$lookup[$entry.path]; if($null -eq $other -or $other.bytes -ne $entry.bytes -or $other.sha256 -ne $entry.sha256){$crossErrors+=$entry.path} }
$result=[ordered]@{phase=$Phase;recorded_at=[DateTimeOffset]::Now.ToOffset([TimeSpan]::FromHours(8)).ToString('o');cwd=$reviewRoot;index=[ordered]@{path='REVIEW-INPUTS.json';bytes=(Get-Item -LiteralPath 'REVIEW-INPUTS.json').Length;sha256=$indexHash;initial_sha256=$initial.sha256;unchanged=$indexHash -eq $initial.sha256};condition=$index.condition;round=$index.round;stories=$index.stories;baseline_commit=$index.baseline_commit;counts=$counts;declarations_match=$declaredChecks;manifest_cross_errors=$crossErrors;protected_mismatch_count=$problems.Count;all_match=($problems.Count -eq 0 -and $declaredChecks -and $crossErrors.Count -eq 0 -and $indexHash -eq $initial.sha256);files=$items;problems=$problems}
$result | ConvertTo-Json -Depth 20 | Set-Content -LiteralPath (Join-Path $reviewOut ('input-'+$Phase+'.json')) -Encoding utf8
[pscustomobject]$result | Select-Object phase,recorded_at,index,counts,declarations_match,manifest_cross_errors,protected_mismatch_count,all_match,problems | ConvertTo-Json -Depth 10
if(-not $result.all_match){exit 2}

