$ErrorActionPreference = 'Stop'
$root = 'D:\CourseLabs\ExperimentA\run-01\review-X\project'
Set-Location -LiteralPath $root
function Assert-Local([string]$relative) {
  $target = [IO.Path]::GetFullPath([IO.Path]::Combine($root,$relative))
  if (-not $target.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)) { throw "Outside project: $relative" }
  $cursor=$root
  foreach ($part in $target.Substring($root.Length+1).Split('\')) {
    $cursor=Join-Path $cursor $part
    $item=Get-Item -LiteralPath $cursor -Force
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Reparse point denied: $relative" }
  }
  return $target
}
$inputs=Get-Content -LiteralPath (Assert-Local 'REVIEW-INPUTS.json') -Raw | ConvertFrom-Json
$results=@()
foreach ($entry in $inputs.files) {
  $path=Assert-Local $entry.path
  $actualBytes=(Get-Item -LiteralPath $path).Length
  $actualHash=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
  $results += [pscustomobject]@{path=$entry.path;expected_bytes=$entry.bytes;actual_bytes=$actualBytes;expected_sha256=$entry.sha256;actual_sha256=$actualHash;match=($actualBytes -eq $entry.bytes -and $actualHash -eq $entry.sha256)}
}
$results | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $root 'review-output\round-01\input-hash-results-final.json') -Encoding utf8
$standards=@(Get-Content -LiteralPath (Assert-Local 'REVIEW-STANDARDS-MANIFEST.json') -Raw | ConvertFrom-Json)
$submission=@(Get-Content -LiteralPath (Assert-Local 'SUBMISSION-MANIFEST.json') -Raw | ConvertFrom-Json)
$declarationErrors=@()
foreach ($entry in $standards) {
  if (@($results | Where-Object { $_.path -eq $entry.path -and $_.actual_sha256 -eq $entry.sha256 }).Count -ne 1) { $declarationErrors += 'standards/'+$entry.path }
}
foreach ($entry in $submission) {
  if (@($results | Where-Object { $_.path -eq ('submission/'+$entry.path) -and $_.actual_sha256 -eq $entry.sha256 -and $_.actual_bytes -eq $entry.bytes }).Count -ne 1) { $declarationErrors += 'submission/'+$entry.path }
}
$executable=@($results | Where-Object { $_.path -match '^(backend/|frontend/|tools/)' -or $_.path -in @('pyproject.toml','uv.lock','.python-version','.gitattributes','README.md','RUN-BASELINE.txt','BASELINE-ID.txt') })
$copyErrors=@()
foreach ($entry in $executable) {
  if (@($results | Where-Object { $_.path -eq ('submission/'+$entry.path) -and $_.actual_sha256 -eq $entry.actual_sha256 }).Count -ne 1) { $copyErrors += $entry.path }
}
$summary=[ordered]@{at=[DateTimeOffset]::Now.ToString('o');condition=$inputs.condition;story=$inputs.story;baseline_commit=$inputs.baseline_commit;hashed_files=$results.Count;hash_mismatches=@($results | Where-Object { -not $_.match });standards_count=$standards.Count;submission_count=$submission.Count;baseline_code_count=@($results | Where-Object { $_.path -like 'baseline/code/*' }).Count;executable_count=$executable.Count;declaration_errors=$declarationErrors;executable_copy_errors=$copyErrors;other_condition_outputs_included_declaration=$inputs.other_condition_outputs_included}
$summary | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $root 'review-output\round-01\input-verification-final.json') -Encoding utf8
$summary | ConvertTo-Json -Depth 6
if (@($summary.hash_mismatches).Count -or $declarationErrors.Count -or $copyErrors.Count) { throw 'INPUT MISMATCH: STOP' }
