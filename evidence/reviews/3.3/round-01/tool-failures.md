# 评审工具过程记录

原开发failure-history.json及其全部514份证据保持；本文件只追加本轮工具诊断，不把它们计为产品失败。

1. 初次独立补丁重建时，source.patch匹配、documents.patch不匹配（初次文档补丁350行）。原因是本评审audit.py对Git旧文本只处理CRLF，未按交付工具把单独CR也正规化为LF；当前文本采用通用换行读取，导致两端处理不一致。核对交付脚本的text()后修正本评审工具，最终两份补丁逐字一致（文档226行）。初次完整补丁仍保留在系统临时文件`C:\Users\A\AppData\Local\Temp\independent-3-3-x6xuz5ry.patch`；initial-audit-diagnostic.json是依据初次工具输出追记的诊断摘要，不冒称初次JSON原件。没有修改交付原件或产品。
2. evidence_audit.py首次执行已写出developer-evidence-audit.json，但终端按Windows GBK输出构建日志中的✓时UnicodeEncodeError，退出1。改本评审脚本stdout为UTF-8并缩短摘要后退出0；这是输出编码问题，原产品/测试未执行失败，不改写原测试结论。
3. 一次只读查找误用了`password-regression-01/demo/edge-restart.log`，路径不存在，Get-Content退出1。读取真实目录和verify_password_reset_runtime.py后确认：该套件用restart.log进行服务重启并比较第三连接状态，不另有edge-restart浏览器轮。相关开发命令退出0、restart_persistent为真。报告按实际区分，不把缺文件当产品问题。

4. 首次独立后端运行器未设置子进程PYTHONIOENCODING，pytest把重定向原始日志写成Windows GBK。pytest实际1099通过/退出0，JUnit文件和命令元数据正常保存；运行器随后按UTF-8读取日志尾部时UnicodeDecodeError，因此外层包装器退出1。原始backend-full-independent.log保留，按GBK解码另存backend-full-independent.utf8.log，使用JUnit统计独立核对；不为输出编码错误重跑已经通过的14分钟套件，不把外层工具退出1隐瞒成退出0。后续运行器显式UTF-8/清环境/空npm配置。后端首轮元数据的源码摘要在结束时采集，执行前fingerprint-audit与结束时当前源码均匹配送审，不能把它标成执行前采集。

多份大文件合并输出曾触发工具截断；随后分文件/分段读取及结构化摘要核对。没有把截断内容视为已完整读取，根规则/正式3.3/技术契约及审查所用路径已分别核对。
