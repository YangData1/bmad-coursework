# 新评审聊天入口：T-01完整差异

新聊天首先完整读取项目根`AGENTS.md`，并明确核对已完整读取`_bmad-output/project-context.md`，再依索引读epics原T-01和原架构契约。不要把普通Markdown视为自动加载。中文顺序工作，不启动并行子agent。

工作目录：`D:/UserData/Documents/ChatGPT/软件工程项目`。Git分支main。**比较基线完整SHA：`45a61b4e83479b87593f5ac55a09a184e71625b2`**。没有T-01提交；评审对象是该基线到交付工作区的全部差异，包含未跟踪新文件，不能只看git diff或把HEAD当作最新实现。

在项目根运行：

```powershell
uv run python scripts/capture_review.py
git diff --check
git status --short
```

脚本生成`.analysis/t01-review/complete.patch`和本目录`manifest.json`，不git add、不提交。patch包含全部T-01文本新增/修改，二进制截图列出路径，原文件与SHA-256在manifest中；manifest自身不自哈希。**无关未跟踪误生成日志排除并保持原样**。文件清单、锁和各证据指纹以manifest为准；评审前先读取现有交付manifest并比对当前文件，识别后续改动，保存比较结果后再重新生成差异（脚本会覆盖现有manifest）。

当前范围：后端工厂/分层/配置/JSON/CSRF/SQLite迁移和连接、前端Vue/Router/Vite/运行准备页、锁与示例、运行/Edge验证工具、README、T-01规格/跟踪/决定及真实证据。完整源码已在clean-final干净副本通过；所有此前失败与重测在acceptance/T-01中保留。请核对[交付报告](../../acceptance/T-01/report.md)、[开发自检](self-check.md)，它们是开发方陈述，不能代替独立阅读差异。

建议重点核对：不预建业务表/万能账号、无head正常模式拒绝、test强隔离、连接退出显式关闭、迁移原子性/已有脚本校验、未知API/静态错误不返回首页、所有修改请求CSRF、日志无秘密、README真实运行入口及锁可复现。主文刷新提案仅供审阅，尚未生效，不以提案降低规则。

新评审结果和问题须留真实证据；本轮开发自检不计首次独立评审。首轮若有需修复项，保留首次结果，后续复验不能改写为首次通过。A实际操作接受之前不标T-01已验收完成。不要自动进入1.1、T-02或其他故事，不实施/预生成1.7或2.1，不自动提交/推送。
