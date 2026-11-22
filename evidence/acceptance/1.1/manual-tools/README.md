# 故事1.1人工验收工具

此目录只装配验收专用进程，不加入正式产品。原Vue注册页面及原后端服务未变。所有数据必须虚构，test强制新临时库/MockSMTP，禁止构造真实SMTP；不会读取instance/config.toml或真实库。实际环境记录见[manual-environment-01](../manual-environment-01.json)，人工结果另按A回复追加，工具自检不代表人工通过。

从项目根运行（每次使用新的.analysis状态目录）：

```powershell
uv run --frozen python evidence/acceptance/1.1/manual-tools/server.py --port 8001 --state-dir .analysis/s11-manual-20261123T0109
```

本次已由助手启动，通常不需再执行。打开`http://127.0.0.1:8001/__manual`，点击按钮打开原注册页面；尺寸来自实际innerWidth/innerHeight，用户仍须Ctrl+0确认100%缩放及亲自操作。禁止用目标尺寸或工具自检替代实际测量/反馈。若服务退出，原test数据库/流程不能恢复；重新启动是全新临时环境，需要明确记录重办原因。

2026-11-23校准修正：本次未重启的8001进程仍有旧HTML，为保留其流程，当前请在原工具标签页导航到`http://127.0.0.1:8001/assets/__s11_manual_panel_v2.html`。此为新版源文件原样复制到忽略的dist目录，经原静态资源入口提供；运行副本不提交。新启动进程则/__manual加载新版源文件。实际1282×720失败、修正和验证边界见[报告](../manual-tools-viewport-fix-01/report.md)，A精确复测尚未通过。

工具的邮件收件箱只含虚构测试验证码，第一封包含前导零。邮件结果、时钟推进和最终响应模拟按当轮人工指引操作。正式600秒/60秒/五错规则不变；时钟推进不代表真实等候。空502模拟不可解析响应，不声称实际网络断线。helper状态在.analysis中被Git忽略，不提交数据库或配置。

工具自检命令（输出目录必须不存在）：

```powershell
uv run --frozen python evidence/acceptance/1.1/manual-tools/smoke_check.py evidence/acceptance/1.1/manual-tools-check-03
```

实际首轮[check-01](../manual-tools-check-01/result.json)失败来自自检误用默认CSRF状态400；项目使用422/CSRF_INVALID。只修正自检断言后[check-02](../manual-tools-check-02/result.json)通过，包含隔离/真实SMTP阻断、面板JavaScript、原Vue可用、前导零模拟注册、时钟推进、明确失败/未知、响应无法解析后手动核对、未配置拒绝。没有改产品代码或既有测试，没有再次发送真实邮件，没有代填A结果。未测人工投入/等待时间留空。
