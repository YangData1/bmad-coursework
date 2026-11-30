# 本轮文档Git交付

工作目录：`D:\UserData\Documents\ChatGPT\软件工程项目`。基线HEAD：`c455536f72ce1e6cb14743f8222cb48a042aef7a`。

本轮包含首轮评审、个人回顾、正式收尾/原生快照、真实决定、当前计划/准备接续、三个已批准open行动、D-197确认的第二轮计划v1.1及史诗1条件核对。原v1批准基线及原提案保留原字节。本清单为上述材料完成后的最终文档交付，2.2未开工。

## 文件与核对

- `commit-paths.txt`：本轮实际修改和新增文件的完整逐行UTF-8清单，包含已确认并保存的第二轮计划。
- `manifest.json`：除本manifest及checks自身以外，所有清单文件的原字节大小/SHA-256；两元数据文件也列入提交清单，自哈希排除避免递归。
- `checks.json`：只读机械核对结果及明确限制。不是产品测试、本人操作或老师验收。

个人数据库/配置/凭据、缓存、依赖、构建物、旧实验完整包均不在本轮清单。不复制历史证据正文，不为本次文档重新运行产品套件或Git暂存测试。

## A自行执行时

第二轮计划已确认，使用本次最终清单。以下仅供A自行执行；助手没有执行暂存、提交或推送。

```powershell
Set-Location -LiteralPath 'D:\UserData\Documents\ChatGPT\软件工程项目'
git rev-parse HEAD
git status --short
git -c core.whitespace=cr-at-eol diff --check
Get-Content -LiteralPath 'evidence/sprints/sprint-1/git-delivery/commit-paths.txt' -Encoding utf8
```

确认HEAD/清单及实际文件仍符合预期后，仅按清单暂存：

```powershell
git --literal-pathspecs add --pathspec-from-file=evidence/sprints/sprint-1/git-delivery/commit-paths.txt
git diff --cached --name-only
git -c core.whitespace=cr-at-eol diff --cached --check
git diff --cached --stat
```

核对暂存路径恰好为清单、内容没有秘密或无关变更后，由A自行决定提交/上传；本文件不执行或推定成功。不使用`git add .`或`git add -A`扩大范围。检查命令的`-c core.whitespace=cr-at-eol`只在该次调用认可仓库现有CRLF行尾，不写Git配置，不忽略普通多余空白。若又修改材料或HEAD已变化，先刷新清单/指纹，不沿用过时校验。

首轮正式结束与史诗关闭分别记录；当前史诗字段保持。实验A仍观察至12月7日19:56:03北京时间、不提前结算，不因上传文档启动2.2。
