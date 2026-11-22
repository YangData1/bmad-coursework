# 第二次运行验证失败

命令：`uv run python scripts/verify_runtime.py --edge --output evidence/acceptance/T-01/runtime-retest`

真实退出码1。开发代理和CSRF取得成功，但未知`POST /api/not-delivered`预期先验证CSRF，实际405，断言失败。`flask-dev.log`保留真实HTTP结果。

原因：当时仅有GET的SPA兜底，未知POST没有Flask端点，Flask-WTF不会对无端点请求运行CSRF校验。修复为明确的API错误兜底端点，使修改类请求进入CSRFProtect，有效CSRF后返回JSON404；新增请求回归测试。重测另存`runtime-retest-2`，本记录不覆盖。
