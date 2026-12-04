# 接受收口工具失败与修正

2026-12-04，北京时间。A明确接受后，closeout.py已保存六份文档修前副本并同步六份文档、写入接受决定和收口、生成文档增量。随后最终保护集断言退出1：

`AssertionError: ['README.md', '_bmad-output/implementation-artifacts/epic-3-context.md', '_bmad-output/implementation-artifacts/sprint-status.yaml', 'decision-log.md', 'evidence/sprints/sprint-2/progress.md']`

预期六份，实际比较列表仅五份：保护集来自git ls-files和已有3.2证据，漏列当时未跟踪的规格文件。该规格的修改前副本已经在任何文档写入之前保存，未丢失字节。产品、人工结果和接受决定无异常。

保留原脚本、原before-audit.json和全部修改前副本，不重新执行收口、不重复追加决定。finalize.py从原副本补该一项摘要，补充说明见before-audit-supplement.json；重新核对六份精确增量、冻结意图、302源码/3构建/607评审、所有旧3.2证据和排除项、状态/停服/数据库/Git索引。复核结果见final-audit.json。此次仅收口工具修正，不计为产品测试失败/修复或新增评审问题。

finalize.py首次执行另在状态解析断言退出1（原输出见finalize-first-failure.log）：逐行正则未处理Windows CRLF，读出的状态集合为空。只将状态比较前的CRLF正规化为LF，不修改状态文件或业务。再次执行重新核对通过；前次失败不删除。
