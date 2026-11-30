param([string]$ResultName='input-verification.json')
$ErrorActionPreference='Stop'
$recheckRoot='D:\CourseLabs\ExperimentA\run-01\review-Y\project\recheck-03\project'
if ((Get-Location).Path -ne $recheckRoot) { throw 'Unexpected cwd' }
function Resolve-RecheckFile([string]$base,[string]$relative) {
    $target=[IO.Path]::GetFullPath((Join-Path $base $relative))
    if (-not $target.StartsWith($recheckRoot+'\',[StringComparison]::OrdinalIgnoreCase)) { throw "Outside recheck project: $relative" }
    $cursor=$target
    while($cursor.Length -ge $recheckRoot.Length) {
        $entry=Get-Item -LiteralPath $cursor -Force
        if($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Reparse point: $relative" }
        if($cursor -eq $recheckRoot) { break }
        $cursor=[IO.Path]::GetDirectoryName($cursor)
    }
    $target
}
$inputs=Get-Content -LiteralPath 'RECHECK-INPUTS.json' -Raw -Encoding UTF8 | ConvertFrom-Json
$standards=@(Get-Content -LiteralPath 'RECHECK-STANDARDS-MANIFEST.json' -Raw -Encoding UTF8|ConvertFrom-Json)
$fixed=@(Get-Content -LiteralPath 'submission-fix-02-manifest.json' -Raw -Encoding UTF8|ConvertFrom-Json)
$first=@(Get-Content -LiteralPath 'first-delivery-manifest.json' -Raw -Encoding UTF8|ConvertFrom-Json)
$records=[Collections.Generic.List[object]]::new()
foreach($group in @(@{name='inputs';base=$recheckRoot;files=$inputs.files},@{name='standards';base=$recheckRoot;files=$standards},@{name='fixed';base=(Join-Path $recheckRoot 'submission-fix-02');files=$fixed},@{name='first';base=(Join-Path $recheckRoot 'first-delivery');files=$first})) {
    foreach($f in $group.files) {
        try {
            $p=Resolve-RecheckFile $group.base $f.path
            $hash=(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()
            $size=(Get-Item -LiteralPath $p).Length
            $records.Add([pscustomobject]@{group=$group.name;path=$f.path;expected=$f.sha256;actual=$hash;bytes=$size;match=($hash -eq $f.sha256 -and ($null -eq $f.bytes -or $size -eq $f.bytes))})
        } catch { $records.Add([pscustomobject]@{group=$group.name;path=$f.path;match=$false;error=$_.Exception.Message}) }
    }
}
$mapping=[Collections.Generic.List[object]]::new()
foreach($f in $fixed) {
    if($f.path -match '^(backend/|frontend/|tools/)' -and $f.path -notlike 'frontend/dist/*' -or $f.path -in @('.gitattributes','.python-version','pyproject.toml','uv.lock','BASELINE-ID.txt','BASELINE-FILES.csv','RUN-BASELINE.txt')) {
        try { $p=Resolve-RecheckFile $recheckRoot $f.path; $hash=(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant();$mapping.Add([pscustomobject]@{path=$f.path;match=($hash -eq $f.sha256);actual=$hash;expected=$f.sha256}) }
        catch {$mapping.Add([pscustomobject]@{path=$f.path;match=$false;error=$_.Exception.Message})}
    }
}
$result=[ordered]@{at=[DateTimeOffset]::UtcNow.ToOffset([TimeSpan]::FromHours(8)).ToString('o');cwd=(Get-Location).Path;condition=$inputs.condition;story=$inputs.story;baseline=$inputs.baseline_commit;input_count=@($inputs.files).Count;standards_count=$standards.Count;fixed_count=$fixed.Count;first_count=$first.Count;first_review_count=@($inputs.files|Where-Object path -like 'first-review/round-01/*').Count;previous_review_count=@($inputs.files|Where-Object path -like 'previous-review/round-02/*').Count;baseline_code_count=@($inputs.files|Where-Object path -like 'baseline/code/*').Count;root_mapping_count=$mapping.Count;mismatch_count=@($records|Where-Object {-not $_.match}).Count;mapping_mismatch_count=@($mapping|Where-Object {-not $_.match}).Count;other_condition_outputs_included_declared=$inputs.other_condition_outputs_included;records=$records;mapping=$mapping}
$result|ConvertTo-Json -Depth 7|Set-Content -LiteralPath (Join-Path $recheckRoot ('review-output\round-03\'+$ResultName)) -Encoding UTF8
$result.Remove('records');$result.Remove('mapping');$result|ConvertTo-Json -Depth 4
if(@($records|Where-Object {-not $_.match}).Count -or @($mapping|Where-Object {-not $_.match}).Count) {exit 2}

