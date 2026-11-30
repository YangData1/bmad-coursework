param([Parameter(Mandatory=$true)][string]$RelativePath, [int]$From = 1, [int]$Count = 0)
$ErrorActionPreference = 'Stop'
$root = 'D:\CourseLabs\ExperimentA\run-01\review-X\project'
$target = [IO.Path]::GetFullPath([IO.Path]::Combine($root,$RelativePath))
if (-not $target.StartsWith($root + '\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Outside project' }
$cursor = $root
foreach ($part in $target.Substring($root.Length+1).Split('\')) {
  $cursor = Join-Path $cursor $part
  $item = Get-Item -LiteralPath $cursor -Force
  if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Reparse point denied: $cursor" }
}
$lines = [IO.File]::ReadAllLines($target,[Text.Encoding]::UTF8)
$last = if ($Count -gt 0) { [Math]::Min($lines.Length,$From+$Count-1) } else { $lines.Length }
$entry = [ordered]@{at=[DateTimeOffset]::Now.ToString('o');tool='exec_command / read-local.ps1';operation='read';path=$RelativePath;from=$From;through=$last;total_lines=$lines.Length;sha256=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()}
[IO.File]::AppendAllText((Join-Path $root 'review-output\round-01\read-write-log.jsonl'),($entry | ConvertTo-Json -Compress)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
"FILE $RelativePath LINES $From..$last / $($lines.Length)"
for ($i=$From-1; $i -lt $last; $i++) { '{0}: {1}' -f ($i+1),$lines[$i] }
