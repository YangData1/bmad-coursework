# 故事1.3准确Git交付说明

本轮只准备输入；没有暂存、提交或推送。HEAD仍为 `49c0d668d1ad6ad13bc99ae3f665d8616e708598`，main。A已接受1.3、故事done，不代表代码已经上传。

使用[commit-paths.txt](commit-paths.txt)作为完整准确路径清单，含未跟踪新SQL/后端/前端/测试/工具和开发、评审、失败、修复、复验、本人操作/接受及收口。它与当前`git diff --name-only HEAD`和`git ls-files --others --exclude-standard`的并集一致，并包含派生输出。目录折叠显示的`git status --short`不能替代逐文件核对。

复核入口：

1. [accepted-delivery-manifest.json](accepted-delivery-manifest.json)给每个当前输入原字节大小/SHA-256和来源分类；[accepted-delivery-checks.json](accepted-delivery-checks.json)给最终校验、真实源版本/计分/接受、大小及补丁重放结果。若此后文件变化，应另做新轮次核对，不沿用旧指纹冒充当前状态。
2. [source.patch](../../reviews/1.3/accepted-delivery/source.patch)是完整故事源码差异，包含未跟踪新代码；[documents.patch](../../reviews/1.3/accepted-delivery/documents.patch)是当期说明/状态/决策差异；[evidence-index.md](../../reviews/1.3/accepted-delivery/evidence-index.md)单列证据路径、大小和指纹，不嵌入历史报告、ZIP或完整补丁正文。没有新ZIP/源码快照/分片。
3. 最终manifest自哈希边界明确：不散列其自身及最终checks；checks绑定manifest的SHA-256并独立验证其余条目，自身不自哈希。commit-paths包含这两个输出，不能因自哈希边界漏提交。所有旧轮次原报告/指纹/反例/失败/重测均保持，旧派生清单有各自时点，不是最新暂存依据。

待A另行执行或明确委托Git操作时，可在项目根按清单暂存（以下本轮未执行）：

```powershell
git add --pathspec-from-file=evidence/acceptance/1.3/commit-paths.txt
git diff --cached --stat
git diff --cached --check
```

再核对暂存内容与清单完全一致，个人配置/数据库/临时口令/缓存无混入，才由A决定提交和推送。本说明不自动授权助手执行这些命令。

排除个人instance配置/数据库/备份、.analysis临时库/随机口令/派生helper/浏览器配置、.venv/node_modules/dist、缓存。既有无关根日志已由A自行删除，本故事未读取其正文或纳入交付。历史归档不删除、不迁移、不改Git历史。

复现最终捕获工具位于[delivery-tools/finalize_delivery.py](delivery-tools/finalize_delivery.py)。它拒绝覆盖现有最终输出；每一轮必须使用新目录/新文件名，不把失败重测覆盖成首轮通过。
