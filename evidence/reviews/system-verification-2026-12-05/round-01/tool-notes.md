# 本复核工具记录

一次临时只读汇总命令按列表遍历 O26 的 trace.json，实际顶层是含 note/events 的对象，因此以 AttributeError 退出 1。此前只输出了 demo 部分，没有产生或写入验证结论。后续 supplement.py 显式读取 events 数组，重新解析既有两模式原件并保存 supplement-results.json；没有重跑浏览器或改动历史证据。

初次通过 PowerShell 管道输出中文时，Python 使用宿主默认编码，终端回显出现替代字符；后续脚本显式 stdout UTF-8。原输入文件均按 UTF-8 读取，未改原文件编码。

supplement-results.json 为本复核工具首轮输出：把 3.3 的 NFR-2 摘要与完整逐轮对象直接比较，得到 false；又按字符串 fake 查找合成 request_id，未匹配实际 fictional-o26-*。这是本工具对已存在格式的读取错误。查明摘要字段后，按原始 responses.status/connection 等生成同形投影，并以 injected 字段识别合成响应，结果另存 supplement-results-02.json，原首轮输出保留。最终报告使用第二轮解析；没有因此重跑应用验证。

lineage-audit.json 初次汇总点数优先使用 accepted_points；2.3—2.6 中该字段是累计点数，不能逐故事相加。改为优先 story_points 后，lineage-audit-02.json 得到20条162点。原首轮525的工具误汇总保留，但不作为项目点数或问题发现；原材料未写525。本次不改任何项目度量。
