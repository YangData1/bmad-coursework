# 实验A结算与文稿内容定稿入口

- [最终实验报告](report.md)：实际共同截止、五指标、返工核对、上下文解释、×12投入问题及局限。
- [真实决定D-224](decision.json)：本次决定后首次工具观测北京时间2026-12-06 17:05:02；原方案保留，提前截断而非完成7天。
- [结构化最终结果](results.json)：返工、会话、投入缺测为null；不把空登记补0。
- [返工证据审计](rework-evidence-audit.json)及[接受后核心差异](core-post-acceptance.patch)：区分done前修复、后续故事扩展和可确认的原缺陷返工。
- [逐幕内容定稿](../../../recording-preparation/2026-12-06-content-final/storyboard-content-final.md)：仅文字；视频/音频未生成，字幕时间尚待实际媒体校准。
- [本次最终核对](verification.json)、[文件指纹](manifest.json)及[文档修改前原件](before/)；旧实验/接受/修复及旧候选清单保持。

本次依A授权完成观察结算，不需要短试录或配音准备作为前置，也不等待12月7日。结算是如实记录完整值与缺测，并非把缺测变成零或宣称所有课程评分项满足。

此前[429份候选快照](../../../delivery/course-closeout-2026-12-06/README.md)已因本次授权的文档/度量更新成为历史快照，原指纹不覆盖。**不要直接用旧清单及旧指纹暂存上传本次变更**；后续Git交付应重新形成包含本次结果的准确路径和blob校验指南。当前未暂存、提交或推送。

核对命令（仅文件/来源检查，不重跑产品测试或启动服务）：

```powershell
.\.venv\Scripts\python.exe -X utf8 -B evidence\experiment-a\run-01\settlement-2026-12-06\verify-settlement.py
```

原419/429等文件数量是各自批次范围，不与测试数相加；视频完成后另收录实际文件、时长、指纹或链接和回看结果。O26仍open/root-cause-unknown，D22独立closed/verified保持；20故事162点保持，不宣称整个课程项目已交付。
