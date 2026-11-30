param([string]$ResultName = 'input-verification.json')
$ErrorActionPreference = 'Stop'
$reviewRoot = 'D:\CourseLabs\ExperimentA\run-01\review-Y\project'
function Resolve-ReviewFile([string]$base, [string]$relative) {
    $target = [IO.Path]::GetFullPath((Join-Path $base $relative))
    if (-not $target.StartsWith($reviewRoot + '\', [StringComparison]::OrdinalIgnoreCase)) { throw "Outside review project: $relative" }
    $cursor = $target
    while ($cursor.Length -ge $reviewRoot.Length) {
        $entry = Get-Item -LiteralPath $cursor -Force
        if ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Reparse point: $relative" }
        if ($cursor -eq $reviewRoot) { break }
        $cursor = [IO.Path]::GetDirectoryName($cursor)
    }
    return $target
}
$inputs = Get-Content -LiteralPath (Join-Path $reviewRoot 'REVIEW-INPUTS.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$standards = @(Get-Content -LiteralPath (Join-Path $reviewRoot 'REVIEW-STANDARDS-MANIFEST.json') -Raw -Encoding UTF8 | ConvertFrom-Json)
$submission = @(Get-Content -LiteralPath (Join-Path $reviewRoot 'SUBMISSION-MANIFEST.json') -Raw -Encoding UTF8 | ConvertFrom-Json)
$records = [Collections.Generic.List[object]]::new()
foreach ($group in @(
    @{ name='inputs'; base=$reviewRoot; files=$inputs.files },
    @{ name='standards'; base=$reviewRoot; files=$standards },
    @{ name='submission'; base=(Join-Path $reviewRoot 'submission'); files=$submission }
)) {
    foreach ($file in $group.files) {
        try {
            $path = Resolve-ReviewFile $group.base $file.path
            $actual = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
            $size = (Get-Item -LiteralPath $path).Length
            $records.Add([pscustomobject]@{group=$group.name;path=$file.path;expected_sha256=$file.sha256;actual_sha256=$actual;actual_bytes=$size;match=($actual -eq $file.sha256 -and ($null -eq $file.bytes -or $size -eq $file.bytes));error=$null})
        } catch {
            $records.Add([pscustomobject]@{group=$group.name;path=$file.path;match=$false;error=$_.Exception.Message})
        }
    }
}
$rootMap = [Collections.Generic.List[object]]::new()
foreach ($file in $submission) {
    if ($file.path -match '^(backend/|frontend/|tools/)' -or $file.path -in @('pyproject.toml','uv.lock','.python-version','.gitattributes')) {
        try {
            $path = Resolve-ReviewFile $reviewRoot $file.path
            $actual = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
            $rootMap.Add([pscustomobject]@{path=$file.path;expected_sha256=$file.sha256;actual_sha256=$actual;match=($actual -eq $file.sha256)})
        } catch { $rootMap.Add([pscustomobject]@{path=$file.path;match=$false;error=$_.Exception.Message}) }
    }
}
$result = [ordered]@{
    checked_at = [DateTimeOffset]::UtcNow.ToOffset([TimeSpan]::FromHours(8)).ToString('o')
    baseline_declared = $inputs.baseline_commit
    baseline_id = (Get-Content -LiteralPath (Join-Path $reviewRoot 'BASELINE-ID.txt') -Raw).Trim()
    condition = $inputs.condition
    story = $inputs.story
    standards_count = $standards.Count
    submission_count = $submission.Count
    baseline_code_count = @($inputs.files | Where-Object path -like 'baseline/code/*').Count
    input_count = @($inputs.files).Count
    records = $records
    root_submission_mapping = $rootMap
    mismatch_count = @($records | Where-Object { -not $_.match }).Count
    root_mapping_mismatch_count = @($rootMap | Where-Object { -not $_.match }).Count
    other_condition_outputs_included_declared = $inputs.other_condition_outputs_included
}
$result | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $reviewRoot ('review-output\round-01\' + $ResultName)) -Encoding UTF8
$result.Remove('records')
$result.Remove('root_submission_mapping')
$result | ConvertTo-Json -Depth 4
if (@($records | Where-Object { -not $_.match }).Count -or @($rootMap | Where-Object { -not $_.match }).Count) { exit 2 }
