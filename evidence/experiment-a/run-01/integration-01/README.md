# 外部整合阶段交付与新独立评审准备

2026-11-30，A按D-184授权的外部整合及开发自检已完成；主项目产品未应用，两故事仍review/未人工接受/58点，7天观察未开始。这里仅公开证据归档，无数据库/登录配置/收件箱/依赖环境。

- [交付报告](delivery/report.md)、[完整差异](delivery/complete-diff.patch)、[133项最终产品指纹](delivery/product-manifest.json)、[实际验证](delivery/verification-summary.json)、[失败和修正](delivery/failure-history.json)。
- [封存与评审准备记录](integration-delivery-and-review-ready-20261130.json)。唯一最终冻结件是外部`coordinator/frozen/integration/delivery-01-final`的877项；`delivery-01`是打包失败未封存副本，不可用。新评审目录880保护输入，202原标准、111净基线。
- [新评审只读预检提示](prompts/10-integration-review-preflight.txt)；[正式首评提示](prompts/11-integration-review-start.txt)待预检及操作者界面核实后发送，当前尚未开评。
- [本人检查草案](delivery/manual-check-guide.md)，只在新的独立评审通过后启动，不用自检代替人工接受。

新的空白评审聊天命名建议“实验A-整合独立评审”，打开`D:\CourseLabs\ExperimentA\run-01\integration-review\project`，不分叉/附带旧开发聊天；核对6.1sol/High/Full access，先只发送10预检提示，把完整回复和界面核对带回协调聊天。不要直接发送11开评指令或开始本人检查。

材料偏差如实保留：过宽复制误带1940项非清单依赖/旧虚构运行产物；打包断言在送审前拦截，清理删除被自动审批以blocked by policy拒绝，未执行。错误副本仍在原整合project/baseline/code，本轮测试未使用、未解析展示私有内容，不进入最终冻结/评审/主项目归档。改从净白名单111项显式映射，详见[偏差及残余](delivery/material-copy-correction.json)。Full access不提供强隔离，不能声称错误副本已清理。

没有Git暂存提交推送、个人库/凭据访问、真实SMTP或AutoDL操作；原X/Y实验结论及冻结件保持。本阶段实际11月30日，不回写11月29日原实验，也不推算个人工时/收益。


## 整合首评结果接续

2026-11-30独立首评已封存，结论**需修改，1项P2 INT-R1-F01仍open**。见[原独立报告及封存](first-review-01/README.md)、[修复范围](first-review-01/REPAIR-SCOPE.md)和[下一阶段准确修复提示](prompts/12-integration-fix-F01.txt)。本轮材料核对完成，不代表已修复或接受；当前58点、主产品未应用。不要再次发送11首评提示或重开首评，后续修后回原评审聊天round-02复验。


## F01开发修复接续

修复自检已交付并封存，独立仍open；见[修后交付与原评审round02准备](repair-01/README.md)。新复验副本2147保护输入，不覆盖原首评。请沿原整合评审聊天使用[round02准确提示](prompts/13-integration-recheck-round02-start.txt)，不是重新发送11首评。当前未接受/58点/主线未应用。


## round-02有保留接续

round02技术通过，但其报告生成聊天自述参与修复，不能独立关闭F01；原结论/发现不改。此前“沿原聊天round02即可独立关闭”的准备安排需要纠正：先核实参与关系，改由未参与修复的新空白聊天复核。不要再用13提示作为独立关闭流程；历史提示原文件保留。见[封存及新材料](recheck-02/README.md)，下一步只使用[14只读预检提示](prompts/14-uninvolved-review-preflight.txt)，15正式提示等资格/界面核实后发送。新目录不带旧私有runtime，但Full access仍非强隔离；58点/未接受/主线未应用。
