"""Render two static overlay references using the chosen DESIGN.md tokens."""
from pathlib import Path
import json
import yaml
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
design = (ROOT / "DESIGN.md").read_text(encoding="utf-8")
meta = yaml.safe_load(design.split("---", 2)[1])
colors = meta["colors"]
css_vars = ";".join(f"--{k}:{v}" for k, v in colors.items())

css = """
* {box-sizing:border-box}
body {margin:0;background:#0B0F18;color:var(--text);font:15px/1.7 "Microsoft YaHei UI","Microsoft YaHei",sans-serif}
.intro {padding:22px 28px 18px;display:flex;align-items:center;justify-content:space-between;gap:20px}
.intro b{font-size:19px}.intro span{font-size:12px;color:var(--muted)}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:22px;padding:0 24px 24px}
.example{min-width:0}.caption{padding:0 4px 12px;font-size:16px;font-weight:600}
.frame{position:relative;height:660px;overflow:hidden;border:1px solid var(--border);border-radius:12px;background:var(--background)}
.ghost{padding:35px 27px;color:var(--muted)}.ghost h2{font-size:24px;margin:8px 0 30px}
.ghostbox{border:1px solid var(--border);background:var(--surface);border-radius:10px;padding:22px;margin-bottom:18px}
.fakeinput{margin:12px 0;height:44px;border:1px solid var(--input-border);border-radius:8px;padding:7px 12px;font-size:13px}
.mask{position:absolute;inset:0;background:#060A128C;display:flex;align-items:center;justify-content:center;padding:27px}
.dialog{position:relative;width:520px;max-width:100%;background:var(--surface);border:1px solid var(--input-border);border-radius:12px;box-shadow:0 22px 60px #0007;padding:26px}
.dialog h1{font-size:22px;line-height:1.5;margin:0 0 16px;font-weight:600}
.dialog p{margin:10px 0;color:var(--muted)}.target{border:1px solid var(--border);border-radius:8px;padding:13px 15px;margin:16px 0;background:var(--background);overflow-wrap:anywhere}
.target b{font-weight:600}.target small{display:block;margin-top:5px;color:var(--muted)}
ul{padding-left:20px;margin:15px 0;color:var(--muted)}li{padding:4px 0}
.actions{display:flex;justify-content:flex-end;gap:12px;margin-top:24px;flex-wrap:wrap}
button{min-height:44px;padding:9px 17px;font:inherit;font-size:14px;border-radius:8px;border:1px solid var(--input-border);color:var(--text);background:var(--raised)}
.danger{background:transparent;color:var(--danger);border-color:var(--danger)}
.primary{background:var(--primary);color:var(--primary-text);border-color:var(--primary);font-weight:600}
.status{color:var(--primary);font-size:13px;display:inline-block;padding:4px 10px;border-radius:6px;background:var(--selected)}
.note{font-size:12px;color:var(--muted);padding:12px 4px 0;line-height:1.8}
"""

body = """
<div class="intro"><b>统一小窗口 · 两种关键状态</b><span>选定A配色 · 虚构账号与服务器 · 静态参考，无业务功能</span></div>
<div class="grid">
 <section class="example"><div class="caption">① 操作前确认：结束本人登记</div>
  <div class="frame"><div class="ghost"><h2>服务器使用计划</h2><div class="ghostbox">我的登记<br>预计 11 月 21 日 23:30 结束</div><div class="ghostbox">各成员未结束的登记</div></div>
   <div class="mask"><div class="dialog" role="dialog" aria-labelledby="end-title" aria-modal="true">
    <h1 id="end-title">结束本人的登记？</h1>
    <p>请核对当前服务器和本人登记。</p>
    <div class="target"><b>示例私有云服务器 A</b><small>本人平台账号：user_demo<br>预计结束：11 月 21 日 23:30</small></div>
    <ul><li>结束后，这条登记不再列为未结束计划。</li><li>不会关机，也不会停止 AutoDL 任务。</li><li>原登记不能恢复；误结束后仍在使用，可按规则重新登记。</li></ul>
    <div class="actions"><button>取消</button><button class="danger">确认结束本人登记</button></div>
   </div></div>
  </div><div class="note">确认前不改变登记；取消不提交。其他需要确认的操作复用同一结构，替换目标及影响说明。</div>
 </section>
 <section class="example"><div class="caption">② 登录页提醒：管理员已降级</div>
  <div class="frame"><div class="ghost"><h2>登录</h2><div class="ghostbox">邮箱或系统登录名<div class="fakeinput">请输入邮箱或系统登录名</div>密码<div class="fakeinput">请输入密码</div></div></div>
   <div class="mask"><div class="dialog" role="dialog" aria-labelledby="role-title" aria-modal="true">
    <h1 id="role-title">管理权限已变更</h1><span class="status">当前角色：普通成员</span>
    <p>你的管理权限已收回，普通成员资格和本人的登记保留。</p>
    <div class="target"><b>可以继续使用普通成员功能</b><small>查看服务器计划、查找联系信息，以及维护本人登记。</small></div>
    <p>当前普通成员登录状态仍有效，无需重新输入密码。</p>
    <div class="actions"><button class="primary">以普通成员身份继续</button></div>
   </div></div>
  </div><div class="note">从旧管理页返回登录页后提醒，继续进入服务器列表。密码重置分支仍需重新登录；资格撤销分支不恢复共享访问。</div>
 </section>
</div>
"""
html = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>小窗口静态参考</title><style>:root{{{css_vars}}}{css}</style><body>{body}</body></html>'
path = ROOT / "mockups/dialog-states.html"
path.write_text(html, encoding="utf-8")
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 850}, device_scale_factor=1)
    page.goto(path.as_uri(), wait_until="load")
    page.evaluate("document.fonts.ready")
    data = page.evaluate("""() => ({width:innerWidth, height:document.documentElement.scrollHeight,
      overflow:document.documentElement.scrollWidth>innerWidth,
      clipped:[...document.querySelectorAll('.dialog,h1,button,.target')].filter(e=>e.scrollWidth>e.clientWidth+2).map(e=>e.textContent.trim()),
      buttons:[...document.querySelectorAll('button')].map(e=>e.textContent.trim())})""")
    assert not data["overflow"] and not data["clipped"], data
    page.screenshot(path=str(ROOT / "mockups/dialog-states.png"), full_page=True)
    browser.close()
(ROOT / ".working/dialog-static-checks.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"rendered": True, "overflow": data["overflow"], "buttonCount": len(data["buttons"])}, ensure_ascii=True))
