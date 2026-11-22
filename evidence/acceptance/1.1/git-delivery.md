# 故事1.1准确Git交付说明

A已明确接受，见[接受决定](acceptance-decision.json)和[最终收口](closeout.md)。真实基线/当前HEAD为`8c3177de7754025502783871d8eae2a6eae4944c`，全部1.1仍未暂存/提交/推送。此文件仅提供操作说明，不代表已执行Git写操作。

## 清单与完整差异

[commit-paths.txt](commit-paths.txt)逐行列出实际要提交的相对路径，包括代码、依赖锁、0002、两轮评审/修复/失败重测、旧封存文件、真实邮件脱敏、人工及接受、决定/过程和本轮派生文件。[accepted-delivery-manifest.json](accepted-delivery-manifest.json)提供文件指纹，[accepted-delivery-checks.json](accepted-delivery-checks.json)提供状态/历史/排除及差异验证。

[完整Git差异](../../reviews/1.1/accepted-delivery/git-full.patch)包含相对真实基线的已跟踪修改、未跟踪文件和旧派生封存，以及本轮源码快照；为了不自包含，排除这份git-full.patch本身和最终manifest/checks元数据。这三项仍在commit-paths中，指纹边界由最终清单和核对文件说明。

另有[源码/原始证据差异](../../reviews/1.1/accepted-delivery/complete.patch)、[源封存manifest](../../reviews/1.1/accepted-delivery/manifest.json)及[ZIP](../../reviews/1.1/accepted-delivery/review-input.zip)，由原capture_registration_review.py生成并沿用不递归嵌入旧派生封存的规则。其中files.txt是该输入快照的范围，**不能作为最终暂存清单**；最终清单包含被源封存排除但仍须保留的历史派生文件。

不纳入instance秘密/数据库/备份/日志、.env、本机BMAD配置、.analysis、.venv/node_modules/dist、缓存、浏览器临时配置和无关误生成根日志。0001、.gitattributes及规则文件已在T-01基线中且本故事未改，不重复暂存未变文件；必须在基线仓库中保留。

## 如A以后决定亲自提交

从项目根操作，先核对清单及Git状态。助手本轮不执行以下暂存/提交/推送命令。

```powershell
Set-Location 'D:\UserData\Documents\ChatGPT\软件工程项目'
git status --short
git diff --check

# 只逐文件暂存本轮已核对清单，不使用 git add .
$story11Paths = Get-Content -LiteralPath 'evidence/acceptance/1.1/commit-paths.txt' -Encoding utf8
foreach ($story11Path in $story11Paths) {
    if (-not (Test-Path -LiteralPath $story11Path -PathType Leaf)) { throw "清单文件缺失：$story11Path" }
    git add -- $story11Path
    if ($LASTEXITCODE -ne 0) { throw "暂存未完成：$story11Path" }
}
git diff --cached --check
git diff --cached --stat
git diff --cached --name-only
```

确认暂存名单与commit-paths逐项相同且排除项未混入，再由A自行决定提交。例如提交说明可用“feat: 完成故事1.1邮箱验证注册及验收证据”；是否以及何时推送由A决定。若清单生成后又修改文件，应先更新交付核对，不能继续把旧指纹或旧差异当作最新。

首轮需修改/两轮评审/人工接受必须一起保留；不因Git提交改写首轮结论或删除失败日志，不从本清单执行数据库删除、迁移改摘要、全局Git设置或下一故事操作。
