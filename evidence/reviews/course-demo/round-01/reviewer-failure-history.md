# 本评审工具失败与修正

- 初次读取根规则时，命令尾误带不存在的 `C:/Users/A/.codex/skills/.system/../missing`，Get-Content 返回1；前两份规则完整输出。随后按真实技能路径读取成功，没有据缺失路径推断规则。
- 首次独立HTTP探针：四账号登录/共享与head专属读取完成后，`verify_review.py` 第218行 `assert code == 400` 失败。原命令为 `.\.venv\Scripts\python.exe -B evidence/reviews/course-demo/round-01/verify_review.py http independent-http-first 18465`。首次外层PowerShell命令继续执行boundaries，最终0仅属于末项，不当作HTTP探针通过。
- 回查 `backend/app/responses.py`：CSRFError稳定返回422/CSRF_INVALID。这是评审脚本预期写错，不是产品失效。修前完整脚本保存在 `verify_review-before-csrf-correction.py`；只把独立探针中的400更正为422后重跑，产品未改。
- 首次错误断言的工具输出栈为 `verify_review.py -> http_checks -> assert code == 400 -> AssertionError`；未保存任何口令、Cookie或CSRF明文。
- Git只读diff有LF/CRLF提示，未执行格式化或改写文件。初版证据核对无指纹漂移。
- 首次head保护探针已经正确收到409，却误用产品准备工具仅提取成功`data`的Session helper读取拒绝JSON，触发KeyError(data)。原失败及准确内联代码保存在 `probe-head-protections.log` 和对应 `-command.json`。改用原Flask客户端取CSRF并核对HTTP状态与无data字段，另存 `probe-head-protections-corrected.*`；CLI重复引导拒绝、head降级409、head撤销403及数据库字节保持均通过。未修改产品helper，因为其现有准备调用只需成功响应。
- 首轮新源码提取遗漏指南要求的单次 `core.autocrlf=false`；当前Git字节转换把前端源码变为CRLF，构建Vue scopeId随源码哈希变化，`fresh-source-check.json`如实为false。`build-mismatch-inspection.json`记录全部前端源码差异仅为换行；插件既有实现按normalizedPath+source生成scopeId。不是业务代码/锁改变，也不把不同构建冒充同版。
- 后续仅在本评审新目录重新以 `git -c core.autocrlf=false archive HEAD ...`提取同一基线，叠加相同候选四文件，保留原构建于本机first-build-preserved。重新构建/专项/新目录prepare分别另存canonical记录；`canonical-source-check.json`证明前后端源码/迁移和三份构建均与主项目精确一致。原失败、第一版运行目录和日志未删除/覆盖。
- 一次用于比较压缩bundle的difflib长比较未在短时间内完成，取消该评审自有工具会话90947，退出1。改为只读源码字节/换行和首次差异定位；未把取消当作产品失败或测试结果。
- 首次canonical HTTP探针前面的四账号/权限/页面检查完成后，评审脚本的credentials命令仍硬写首轮`../演示 data`，因首轮目录构建与新源码不符被产品正确拒绝，断言失败。修前脚本另存 `verify_review-before-runtime-path-correction.py`；改为从本次runtime计算相对路径后，以新标签`canonical-http-corrected`重跑。秘密输出没有保存，未改产品。该组合只读命令末项Get-Content为0不冒充探针成功。
