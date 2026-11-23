# 故事1.2准确Git提交说明

A已明确接受故事1.2，原生done计5点；当前HEAD/真实基线仍为`ff10927b0a1a5063864b91fe88a4106eacad82e3`，没有本次提交。本文只提供后续由A自行决定使用的命令，助手没有运行暂存/提交/推送。

## 清单与范围

从项目根使用[commit-paths.txt](commit-paths.txt)，逐行均为真实存在的项目相对路径。清单同时取自`git diff --name-only HEAD`与`git ls-files --others --exclude-standard`，因此不漏未跟踪新代码/测试/证据。只纳入本故事相关产品、测试、工具、当前文档/过程记录与全部相关原始历史，另外纳入本次.gitignore及大文件还原分片。

0001/0002、.gitattributes、规则、锁及原1.1证据没有变更，不重复列入。个人instance配置/库/备份、.venv/node_modules/dist、浏览器临时目录、缓存、.analysis及唯一无关根日志不入Git。无关根日志原字节保留，仅从清单排除；没有删除它。

GitHub单文件上限是100MiB。当前原派生complete.patch为202,088,703字节、review-input.zip为318,246,639字节，两者不能直接上传普通Git。原文件不删不改，精确路径由.gitignore排除；对应32MiB原始块的独立gzip分片及[索引](large-artifacts.json)纳入提交，整体/分片摘要均校验，恢复为原始文件后与旧评审manifest一致。不是删掉历史证据，也不需要Git LFS或改变应用依赖。

克隆后如果需要查看原大文件，运行：

```powershell
uv run --frozen python scripts/restore_evidence_artifacts.py --restore
```

已有原件时只核对，不覆盖。只读验证使用同一命令去掉`--restore`。本轮已从分片实际还原到另一个.analysis路径，两份原字节摘要相同；见large-artifacts-verify.log及large-artifacts-restore.log。正常启动应用不需要这些派生封存原件。

## 由A手动执行的后续Git步骤

先查看[最终指纹](accepted-delivery-manifest.json)、[校验结果](accepted-delivery-checks.json)和清单，确认当前工作区没有之后新增的无关变更。从项目根可按清单精确暂存：

```powershell
git --literal-pathspecs add --pathspec-from-file=evidence/acceptance/1.2/commit-paths.txt
git diff --cached --name-only
git diff --cached --stat
git diff --cached --check
```

应只出现清单中的路径；原两个大文件本身不会被加入，只有分片/索引；不使用`git add .`误收无关根日志。若内容或清单已改变，先核对再提交。确认后，提交信息可用：

```powershell
git commit -m "feat: complete and accept story 1.2 login and logout"
```

以上命令均**未自动执行**，也没有自动push。完成提交后再由A决定上传，不能把本说明当成已上传结果。

## 指纹和自包含边界

最终manifest逐文件保存实际字节SHA-256及大小。manifest自身和accepted-delivery-checks.json不循环自哈希；清单仍包含二者。最终checks核对manifest摘要、所有其他内容与Git集合、旧历史/规则/锁、两项关闭、正式状态和真实接受，并记录未执行/不适用及无Git写入边界。不再把所有旧ZIP递归嵌入另一个巨型ZIP；旧轮原件/分片已完整交付。
