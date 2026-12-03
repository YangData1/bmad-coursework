# 本轮评审工具观测与纠正

仅记录评审工具自身，不计作产品缺陷，也不覆盖开发失败历史。

- 首次stdin指纹核对末尾读取临时UTF-8 patch时漏写encoding，在Windows GBK默认编码下发生UnicodeDecodeError（退出1）；未生成核对JSON。随后将可复验入口保存在本目录check.py，明确UTF-8后完成核对。
- 原preflight.json的documents重建比较为false：比较端read_text自动转换了补丁中来自旧历史行的CRLF，而重建端保留原字符。逐行差异为空，直接UTF-8原字节解码比较为true（两端均73844字符、385个CR）。已修正本目录check.py为read_bytes().decode('utf-8')；原preflight.json保留，最终另存final-fingerprints.json，不将工具差异当成交付漂移。
- 尝试读取evidence/acceptance/2.5/manual-acceptance.md得到文件不存在；实际交付为待执行manual-check-guide.md，manifest/指南均未宣称已生成人工结果。本轮没有创建或代填该文件。
- 第一次独立并发日志汇总断言所有trace只有两个连接而失败（退出1）。原测试在竞争完成后另做共享只读请求，该连接的COMMIT也进入trace；这是正确读取，不能称为第三个竞争写者。汇总改按BEGIN IMMEDIATE识别两写者，再核对其线程和提交前重叠，结果见concurrency-audit.json。产品和原测试未改。
- pending-model/pending-edge退出0表示成功复现缺陷，绝不计作产品通过。原72/115后端、423前端和正常运行入口退出0与缺陷结论分别记录。
- 最终评审清单首次生成对相对路径调用relative_to绝对根而ValueError（退出1，未生成清单）；将评审根先resolve后另跑，未改任何产品/原证据。JSON解析、报告链接及指纹前置断言此前均已完成。

开发F25-01、T25-01—04及原始失败/修复/重测继续保存在evidence/acceptance/2.5，本轮前后按305份原证据摘要核对，不覆盖或回写原报告。
