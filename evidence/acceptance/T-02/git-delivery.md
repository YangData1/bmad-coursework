# T-02准确Git交付指导

本轮助手只生成交付材料，**没有暂存、提交或推送**。当前main、完整基线/HEAD为`c448a20bbc70f538f0e40d687d1456eaa6aa5fde`。A明确接受T-02并批准完整规则，原业务累计仍23点；不开始1.4。

## 最终入口与范围

- [commit-paths.txt](commit-paths.txt)为当前准确逐文件清单（UTF-8、一行一个仓库相对路径）。包含已跟踪修改及未跟踪新增，且包含本次生成文件本身。
- [accepted-delivery/files.txt](../../reviews/T-02/accepted-delivery/files.txt)与提交清单逐字相同；[manifest.json](../../reviews/T-02/accepted-delivery/manifest.json)给出真实基线、当前输入和派生原字节大小/摘要、已评审源码保持及自哈希边界。
- source.patch含全部产品/测试/脚本与evidence内可执行人工辅助器/独立评审探针；documents.patch含当前正文/规则/规格；process.patch只含本次CSV过程变化。报告、截图和已有派生文件只按路径/指纹纳入，不将整个evidence或旧补丁/ZIP正文递归嵌入。
- 根AGENTS、原0001—0003 SQL/摘要/LF保护、依赖锁、原生sprint-status、已有故事metrics/问题及旧证据保持。规则主文是本轮获批修改，审批前原文/批准候选/原话都纳入。
- 排除个人instance配置/库/备份、.analysis副本/随机密码/浏览器配置、.venv、node_modules、dist、缓存和秘密。没有新ZIP/完整源码快照/分片；不删除历史文件或改Git历史。

## 以后由A自行决定执行Git操作

下列命令仅供A在准备提交时使用，本轮助手不会执行。先在项目根核对实际清单；文件有新改动时应刷新清单及指纹，不用旧清单直接全目录暂存。

```powershell
Set-Location 'D:\UserData\Documents\ChatGPT\软件工程项目'
git status --short
git diff --check
$t02Paths = Get-Content -LiteralPath 'evidence/acceptance/T-02/commit-paths.txt' -Encoding utf8
$t02Paths.Count
```

确认范围与manifest一致后，A可按清单逐项暂存。使用`--`和独立路径，不用`git add .`；不把变量内容拼成shell代码：

```powershell
foreach ($t02Path in $t02Paths) {
    git add -- $t02Path
    if ($LASTEXITCODE -ne 0) { throw "暂存失败：$t02Path" }
}
git diff --cached --check
git diff --cached --stat
git diff --cached --name-only
```

查看暂存内容确实只有清单中的T-02交付文件，再自行决定提交：

```powershell
git commit -m "feat: complete and accept T-02 initial head bootstrap"
git rev-parse HEAD
git status --short --branch
```

推送仍是单独由A决定的动作；本轮不执行。上述只是操作说明，不构成已提交/已上传证据。新提交产生后应以真实完整提交号接续，不把旧HEAD冒称新交付已提交。

## 校验边界

最终manifest不散列自身；其余输入及其他派生文件各有原字节摘要。验证日志/清单是在本次捕获中生成，捕获器拒绝覆盖已有输出，重跑使用新目录。补丁在系统临时目录从基线重放；Git子命令的LF设置只作用该命令，不修改主项目配置、索引或SQL。非SQL文本的CRLF/LF差异另报告，全部原文件指纹仍按原始字节，不改证据掩盖差异。
