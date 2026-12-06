# PowerShell交付指南：当前文稿、实验结算和复现工具

只使用本目录[commit-paths.txt](commit-paths.txt)，替代旧429份候选清单。基线main / `5f9d499403d66078275ed6ca05dff640e671a13b`。助手只读核对，不执行以下Git写入。**分三批操作，不要整篇一次执行。**

内容和指纹见[manifest](git-delivery-manifest.json)及[audit](git-delivery-audit.json)。17份本地日志/缓存排除且原字节保持。manifest自身不循环包含摘要，摘要以本次助手最终回复为准。暂存/提交后的原始blob检查尚待实际执行，不能用本次工作区检查冒称已完成。

## 第一批：固定摘要、工作区核对、准确暂存

打开项目PowerShell，先运行：

```powershell
Set-Location -LiteralPath 'D:\UserData\Documents\ChatGPT\软件工程项目'
$ErrorActionPreference = 'Stop'
$deliveryRoot = 'evidence/delivery/course-final-text-2026-12-06'
$deliveryList = "$deliveryRoot/commit-paths.txt"
$deliveryVerifier = "$deliveryRoot/verify-git-delivery.py"
$deliveryPython = '.\.venv\Scripts\python.exe'
$deliveryManifestHash = (Get-FileHash -LiteralPath "$deliveryRoot/git-delivery-manifest.json" -Algorithm SHA256).Hash
Write-Host "请将此值与助手最终回复逐字核对：$deliveryManifestHash"
& $deliveryPython -X utf8 -B $deliveryVerifier worktree --manifest-sha256 $deliveryManifestHash
if ($LASTEXITCODE -ne 0) { throw '工作区核对失败；停止，不暂存' }
```

输出应有`passed: true`，且摘要与最终回复一致。确认后再执行：

```powershell
git --literal-pathspecs -c core.longpaths=true -c core.autocrlf=false -c core.safecrlf=true add --pathspec-from-file=$deliveryList
if ($LASTEXITCODE -ne 0) { throw '暂存失败；保留现场，不自动重试' }
```

仅此命令关闭换行转换，不改全局/仓库配置。不要改成`git add .`、`git add -A`或`git commit -a`。工作区原字节、README中文、CSV原BOM/行尾和历史补丁都按manifest保存。若出现意外路径、构建变化或非零退出，先停止并保留输出。

## 第二批：逐文件暂存blob核对、查看、提交并复核

沿用同一PowerShell会话；若重开窗口，重新设置上面的路径变量，摘要必须从助手最终回复核对，不能把变化后的新摘要当作原固定值。

```powershell
if ((Get-FileHash -LiteralPath "$deliveryRoot/git-delivery-manifest.json" -Algorithm SHA256).Hash -ne $deliveryManifestHash) { throw 'manifest变化；停止' }
& $deliveryPython -X utf8 -B $deliveryVerifier index --manifest-sha256 $deliveryManifestHash
if ($LASTEXITCODE -ne 0) { throw '暂存路径或原始blob不符；停止，不提交' }
git -c core.quotepath=false diff --cached --stat
if ($LASTEXITCODE -ne 0) { throw '差异统计失败' }
git -c core.quotepath=false diff --cached --name-status
if ($LASTEXITCODE -ne 0) { throw '路径查看失败' }
git -c core.whitespace=cr-at-eol diff --cached --check -- README.md decision-log.md evidence/metrics.csv frontend/package.json scripts/course_demo.py scripts/build_frontend.mjs backend/tests/test_course_demo.py docs/course-demo.md _bmad-output/implementation-artifacts/sprint-status.yaml
if ($LASTEXITCODE -ne 0) { throw '当前入口和源码空白检查失败；停止' }
git diff --cached -- README.md decision-log.md evidence/metrics.csv frontend/package.json scripts/course_demo.py scripts/build_frontend.mjs backend/tests/test_course_demo.py
if ($LASTEXITCODE -ne 0) { throw '差异查看失败' }
```

清单新增文件很多，重点确认没有instance、数据库、配置授权码、完整本机JSONL、dist、node_modules和缓存。历史证据/原聊天摘录/补丁的空白提示已按准确位置列入[诊断JSON](git-delivery-whitespace.json)，不要批量格式化消除。上面的当前入口检查允许CR行尾，没有关闭行尾空格检查；全交付历史诊断和当前入口检查是两个范围。

核对通过并查看后，再执行：

```powershell
& $deliveryPython -X utf8 -B $deliveryVerifier index --manifest-sha256 $deliveryManifestHash
if ($LASTEXITCODE -ne 0) { throw '提交前核对失败' }
git commit -m 'chore: deliver course demo tooling and final experiment evidence'
if ($LASTEXITCODE -ne 0) { throw '提交失败；保留现场，不自动补交或amend' }
& $deliveryPython -X utf8 -B $deliveryVerifier commit --ref HEAD --manifest-sha256 $deliveryManifestHash
if ($LASTEXITCODE -ne 0) { throw '提交blob核对失败；不要推送' }
git log -1 --oneline
git status -sb
```

应形成基线5f9d499的单父直接后继，增量恰等于本批清单；blob与工作区原字节一致，源码与已复验候选一致。本地仍有4个既有未跟踪入口（1份日志和3个缓存目录，展开共17文件）是预期保留，不要求用`git clean`删除，也不提交它们。新提交哈希以实际输出为准。

## 第三批：普通推送、远端核对

本轮只读查询的远端值见audit；推送前远端仍可能变化。只普通推送，不force，不reset/rebase/amend改写历史。

```powershell
& $deliveryPython -X utf8 -B $deliveryVerifier commit --ref HEAD --manifest-sha256 $deliveryManifestHash
if ($LASTEXITCODE -ne 0) { throw '推送前提交核对失败' }
git push origin main
if ($LASTEXITCODE -ne 0) { throw '推送失败；保留输出，不force或改写历史' }
$deliveryRemoteLine = git ls-remote --exit-code origin refs/heads/main
if ($LASTEXITCODE -ne 0) { throw '远端查询失败' }
$deliveryRemoteHead = ($deliveryRemoteLine -split '\s+')[0]
$deliveryLocalHead = git rev-parse HEAD
if ($LASTEXITCODE -ne 0 -or $deliveryRemoteHead -ne $deliveryLocalHead) { throw '远端main与本地HEAD不同；保留现场' }
Write-Output $deliveryRemoteLine
git status -sb
git log -1 --oneline
```

远端与本地实际哈希相等，才记录本批上传成功。若GitHub随后增加新提交，先反馈差异，不强制覆盖。

本批不含正式视频/音频，字幕文件仅文字定稿、时间仍待成片校准。实验A已在2026-12-06 17:05:02北京时间共同截止并带缺测结算，不等待12月7日，不宣称完成7天或返工为零；O26继续开放。上传成功也不等于教师评分通过或整个项目已完成。
