# 本次准备记录

本轮只记录D-222真实B决定、披露O26限制并准备Git交付；不改产品或已评审D22测试字节，不重跑无关套件，不修改批准规则，不操作数据库/凭据、真实邮件或AutoDL，不执行暂存/提交/推送。

历史材料整体保留。原机器/本人/独立清单不重生成；本次新增封存清单描述当前交付字节，不能把旧risk_acceptance=null回填为当时已接受。risk-decision-01/before保存本次改动前7份当前文档；独立报告的待决结论仍是原时点。

准备时曾只读查询不存在的 evidence/acceptance/3.3/prepare_git_delivery.py，以及误以通用名manifest.json查询D22独立清单，后者实际为review-manifest.json。均为文件定位工具失误，读取退出失败后改用真实文件；未运行产品或写历史证据，不能计作产品失败或新增问题。PowerShell管道默认输出编码造成控制台中文替换显示时，原文件使用UTF-8读取及二进制摘要，未将显示替换回写原件。

交付verifier的worktree模式在封存后实际执行；index/commit模式供A以后执行，不伪造当前已暂存或已有新提交。prepare-delivery.py为单次准备工具，manifest存在即拒绝覆盖；不将其当应用运行入口。全部hash-object均未带-w，不创建Git对象。

准备工具首轮在actual-source.patch的只读no-index空白诊断返回3时停止：工具错误地仅接受0/1/2，未考虑“有差异1＋空白诊断2”的组合值3。该轮未生成manifest或修改Git；补充接受组合返回码后重新运行。保留[首轮工具失败](preparation-failure-01.json)，不修改补丁中的原始单空格上下文，不计产品故障。
