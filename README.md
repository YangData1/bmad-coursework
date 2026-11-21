# BMAD 课程作业

本仓库用于 BMAD 课程作业。题目为“跨课题组服务器资源使用登记与协调系统”。产品简报与PRD均已由本人批准；技术架构与实现留待后续阶段。

## 当前进度

- Git、Node.js、npm、Python 和 uv 已验证可用。
- BMad Core 和 BMad Method 均已安装，版本固定为 **6.12.1**。
- 已集成 Codex，安装了 29 个技能。
- BMAD 的聊天语言和文档语言均为中文。
- 本地 Git 仓库已初始化，主分支为 `main`。
- 当前采用逐步确认的操作方式，不启动并行子 agent。
- 产品简报已于 2026-11-20 由本人最终确认，状态为 `approved`。
- PRD已于2026-11-21由本人最终批准，状态为 `final`；收口规则已纳入，已顺序核对输入及检查文稿，没有独立或并行评审。
- 已辨认三个业务方向、十二类候选完整目标，正式史诗和故事尚未拆分，课程数量未记为最终达标；他人使用价值、管理员参与及持续更新意愿仍未验证。

环境检查记录见 [evidence/environment.txt](evidence/environment.txt)。PRD中的验证条件是计划，不是通过结果；尚未确定最终架构、实现业务代码或开展软件测试、业务验收。历史环境记录与当前会话PATH可能不同，本轮通过已有Python运行BMAD脚本。

## PRD与过程材料

| 材料 | 路径 |
| --- | --- |
| 已批准的PRD | [prd.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/prd.md) |
| 选项影响、证据及十二目标承载分析 | [addendum.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/addendum.md) |
| 逐轮过程记录 | [.memlog.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/.memlog.md) |
| 记忆审计及四份输入核对入口 | [memlog-audit.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/memlog-audit.md) |
| 七维质量检查 | [review-rubric.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/review-rubric.md) |
| 顺序结构与文字检查 | [editorial-review.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/editorial-review.md) |

## 产品简报与过程材料

| 材料 | 路径 |
| --- | --- |
| 已确认产品简报 | [brief.md](_bmad-output/planning-artifacts/briefs/brief-软件工程项目-2026-11-20/brief.md) |
| 事实细节、范围比较与课程评估 | [addendum.md](_bmad-output/planning-artifacts/briefs/brief-软件工程项目-2026-11-20/addendum.md) |
| 逐轮事实、假设与决定 | [.memlog.md](_bmad-output/planning-artifacts/briefs/brief-软件工程项目-2026-11-20/.memlog.md) |
| 人工判断与关键取舍 | [decision-log.md](decision-log.md) |
| 顺序文档检查与记录审计 | [editorial-review.md](_bmad-output/planning-artifacts/briefs/brief-软件工程项目-2026-11-20/editorial-review.md) |

## 目录说明

| 路径 | 用途 |
| --- | --- |
| `_bmad/` | BMAD 安装文件、配置、脚本和工作流目录 |
| `.agents/skills/` | Codex 使用的 BMAD 技能入口 |
| `_bmad-output/` | 产品简报及后续 BMAD 产物的输出目录 |
| `evidence/` | 实际环境检查和后续验证证据 |
| `BMAD作业_单人逐步操作手册.md` | 本地提供的课程操作指南，不代表其中的任务已完成 |

## 复现 BMAD 开发环境

1. 准备 Git、Node.js（包含 npm/npx）、Python 和 uv，已验证版本见环境记录。
2. 在项目根目录运行指定版本的安装命令：

   ```powershell
   npx.cmd bmad-method@6.12.1 install
   ```

3. 核对安装目录；选择官方 BMad Method 模块和 Codex 集成。聊天与文档语言选中文，不安装额外社区模块和旧版兼容技能。
4. 安装完成后，让 Codex 读取 `.agents/skills/bmad-help/SKILL.md`，核对安装记录和实际工作流入口。

`_bmad/config.user.toml` 和 `_bmad/custom/config.user.toml` 属于本机个人配置，已被 Git 忽略。重建环境时应重新填写称呼和语言等个人选项。

教师讲义 `BMAD讲义+作业.pptx` 和临时分析目录 `.analysis/` 仅保留在本机。项目范围确定并完成实现后，再补充应用启动、测试和验收方法。
