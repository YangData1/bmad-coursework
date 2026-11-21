"""Create two offline static UX references, not product implementation."""
from pathlib import Path
import json

from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parent / "dark-options"
OUT.mkdir(exist_ok=True)
BROWSER = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

THEMES = {
    "a": {
        "title": "A · 深蓝背景 / 蓝紫主操作",
        "background": "#101624", "sidebar": "#151D2E", "surface": "#192338",
        "raised": "#202D45", "border": "#354560", "text": "#F1F5FC",
        "muted": "#B5C1D7", "accent": "#B4B9FF", "accent-ink": "#171B42",
        "active": "#2B355C", "notice": "#1E3046", "notice-ink": "#BBDDF6",
        "warning": "#FFD28A", "warning-bg": "#493A28",
        "danger": "#FFB4BD", "danger-border": "#9B6576", "success": "#A2DEC8",
    },
    "b": {
        "title": "B · 深灰背景 / 青绿主操作",
        "background": "#141A1B", "sidebar": "#1A2324", "surface": "#202C2D",
        "raised": "#29393B", "border": "#485C5F", "text": "#F0F6F4",
        "muted": "#B6C7C5", "accent": "#91DEC8", "accent-ink": "#102C24",
        "active": "#294A43", "notice": "#233D3A", "notice-ink": "#BEDED5",
        "warning": "#FFD28A", "warning-bg": "#493A28",
        "danger": "#FFB4BD", "danger-border": "#9B6576", "success": "#A2DEC8",
    },
}

CSS = """
* { box-sizing:border-box; }
body { margin:0; font-family:"Microsoft YaHei UI","Microsoft YaHei",sans-serif;
  color:var(--text); background:#090D14; font-size:15px; line-height:1.6; }
.sample { padding:17px 27px 15px; display:flex; justify-content:space-between;
  align-items:center; color:#D2D9E6; gap:20px; }
.sample strong { font-size:18px; font-weight:600; color:#F3F5FA; }
.sample span { font-size:12px; }
.frame { margin:0 20px 20px; border:1px solid var(--border); border-radius:14px;
  overflow:hidden; background:var(--background); }
.topbar { height:76px; padding:0 26px; display:flex; align-items:center;
  justify-content:space-between; border-bottom:1px solid var(--border); background:var(--sidebar); }
.brand { display:flex; align-items:center; gap:12px; }
.mark { width:38px; height:38px; border:1px solid var(--accent); color:var(--accent);
  display:grid; place-items:center; border-radius:10px; font-size:19px; font-weight:600; }
.brand-name { font-size:18px; font-weight:600; letter-spacing:.02em; }
.brand-sub { color:var(--muted); font-size:12px; margin-top:1px; }
.identity { display:flex; align-items:center; gap:13px; font-size:13px; }
.role { background:var(--raised); border:1px solid var(--border); border-radius:6px;
  padding:4px 10px; color:var(--text); }
.content { display:grid; grid-template-columns:202px minmax(0,1fr); min-height:810px; }
aside { background:var(--sidebar); border-right:1px solid var(--border); padding:25px 15px; }
.nav-group { font-size:12px; color:var(--muted); margin:0 13px 10px; }
.nav-group + .nav-item { margin-top:0; }
.nav-item { display:flex; gap:11px; align-items:center; padding:12px 13px;
  margin:4px 0; border-radius:7px; color:var(--muted); text-decoration:none; }
.nav-item.selected { background:var(--active); color:var(--text);
  box-shadow:inset 3px 0 var(--accent); font-weight:600; }
.nav-square { width:16px; height:16px; border:1.5px solid currentColor;
  border-radius:3px; opacity:.85; flex:none; }
.nav-gap { margin-top:28px; }
.nav-hint { margin:28px 13px 0; font-size:12px; color:var(--muted); line-height:1.9; }
main { padding:26px 29px 28px; min-width:0; }
.back { color:var(--muted); text-decoration:none; font-size:13px; }
.heading-row { display:flex; align-items:center; justify-content:space-between; gap:20px; margin:8px 0 15px; }
h1 { font-size:27px; line-height:1.4; margin:0; font-weight:600; letter-spacing:.01em; }
.server-name { color:var(--muted); margin-top:6px; font-size:13px; overflow-wrap:anywhere; }
.list-status { flex:none; border:1px solid var(--border); color:var(--muted);
  padding:5px 10px; border-radius:6px; font-size:12px; }
.notice { display:flex; align-items:flex-start; gap:10px; padding:12px 16px;
  border:1px solid var(--border); border-radius:8px; background:var(--notice);
  color:var(--notice-ink); font-size:13px; }
.notice-i { border:1px solid currentColor; width:18px; height:18px; line-height:17px;
  text-align:center; border-radius:50%; font-size:12px; margin-top:2px; flex:none; }
.panel { border:1px solid var(--border); border-radius:10px; background:var(--surface);
  margin-top:22px; overflow:hidden; }
.panel-top { padding:17px 20px; display:flex; justify-content:space-between;
  align-items:center; border-bottom:1px solid var(--border); gap:14px; }
h2 { font-size:18px; line-height:1.5; margin:0; font-weight:600; }
.panel-meta { color:var(--muted); font-size:12px; }
.my-body { padding:20px; display:flex; align-items:center; justify-content:space-between; gap:22px; }
.my-time-label { color:var(--muted); font-size:13px; }
.my-time { font-size:25px; font-weight:600; margin:3px 0 4px; line-height:1.5; }
.my-note { color:var(--muted); font-size:12px; }
.actions { display:flex; flex-wrap:wrap; gap:10px; justify-content:flex-end; }
button { font:inherit; font-size:14px; min-height:43px; border-radius:7px;
  padding:9px 17px; border:1px solid transparent; background:var(--raised);
  color:var(--text); cursor:default; }
.primary { background:var(--accent); color:var(--accent-ink); font-weight:600; }
.danger { background:transparent; border-color:var(--danger-border); color:var(--danger); }
.table-wrap { overflow-x:auto; }
table { border-collapse:collapse; width:100%; text-align:left; table-layout:fixed; font-size:13px; }
th { color:var(--muted); font-weight:400; background:var(--raised); font-size:12px;
  padding:12px 12px; border-bottom:1px solid var(--border); }
td { padding:18px 12px; vertical-align:top; border-bottom:1px solid var(--border); overflow-wrap:anywhere; }
th:first-child, td:first-child { padding-left:20px; }
tr:last-child td { border-bottom:0; }
.account { font-weight:600; }
.secondary { font-size:12px; color:var(--muted); margin-top:5px; }
.me { display:inline-block; margin-top:5px; font-size:11px; padding:0 7px;
  background:var(--active); color:var(--text); border-radius:4px; }
.tag { padding:4px 7px; display:inline-block; border-radius:5px; font-size:11px;
  line-height:1.6; background:var(--raised); color:var(--muted); }
.tag.warning { color:var(--warning); background:var(--warning-bg); }
.contact { color:var(--accent); text-decoration:underline; text-underline-offset:3px; }
.table-foot { padding:12px 20px; font-size:12px; color:var(--muted);
  border-top:1px solid var(--border); background:var(--surface); }
.hint { font-size:12px; color:var(--muted); padding:0 1px; margin-top:16px; }
.bottom { padding:0 26px 18px; font-size:12px; color:#AAB6C8; }
a:focus-visible,button:focus-visible { outline:2px solid var(--accent); outline-offset:3px; }
"""

BODY = """
<header class="topbar">
  <div class="brand"><span class="mark">登</span><div>
    <div class="brand-name">跨课题组服务器登记</div>
    <div class="brand-sub">人工计划与联系信息</div></div></div>
  <div class="identity"><span>user_demo</span><span class="role">管理员</span></div>
</header>
<div class="content">
  <aside aria-label="功能导航">
    <div class="nav-group">使用与联系</div>
    <a class="nav-item selected" href="#server-list"><span class="nav-square"></span>服务器列表</a>
    <a class="nav-item" href="#account-search"><span class="nav-square"></span>账号查找</a>
    <div class="nav-group nav-gap">本人事务</div>
    <a class="nav-item" href="#my-account"><span class="nav-square"></span>我的账号</a>
    <a class="nav-item" href="#membership"><span class="nav-square"></span>成员资格</a>
    <div class="nav-group nav-gap">管理工作</div>
    <a class="nav-item" href="#management-home"><span class="nav-square"></span>管理</a>
    <div class="nav-hint">管理入口内选择<br>成员管理或服务器管理</div>
  </aside>
  <main>
    <a class="back" href="#server-list">← 返回服务器列表</a>
    <div class="heading-row">
      <div><h1>服务器使用计划</h1>
        <div class="server-name">服务器完整名称：示例私有云服务器 A</div></div>
      <span class="list-status">清单状态：启用</span>
    </div>
    <div class="notice"><span class="notice-i">i</span><div>
      以下为成员人工填写的计划，不代表实时占用或资源可用保证。是否可以使用，请回 AutoDL 核实。
    </div></div>

    <section class="panel" aria-label="我的登记">
      <div class="panel-top"><h2>我的登记</h2><span class="panel-meta">当前服务器 · 1 条未结束登记</span></div>
      <div class="my-body">
        <div><div class="my-time-label">本人预计结束时间</div>
          <div class="my-time">11 月 21 日 23:30</div>
          <div class="my-note">最后更新：11-21 20:35 · 查看不会改变更新时间</div></div>
        <div class="actions"><button class="primary">更新计划</button><button class="danger">结束本人登记</button></div>
      </div>
    </section>

    <section class="panel" aria-label="各成员未结束的登记">
      <div class="panel-top"><h2>各成员未结束的登记</h2><span class="panel-meta">3 条人工计划 · 允许多人同台登记</span></div>
      <div class="table-wrap"><table>
        <colgroup><col style="width:15%"><col style="width:11%"><col style="width:16%">
          <col style="width:22%"><col style="width:13%"><col style="width:23%"></colgroup>
        <thead><tr><th>平台账号</th><th>课题组</th><th>预计结束</th><th>状态 / 说明</th><th>最后更新</th><th>联系邮箱</th></tr></thead>
        <tbody>
          <tr><td><div class="account">user_demo</div><span class="me">我</span></td>
            <td>示例课题组甲</td><td>11-21 23:30</td>
            <td><span class="tag">本人填写的预计</span><div class="secondary">不保证届时资源可用</div></td>
            <td>11-21 20:35</td><td><span class="contact">demo@example.com</span></td></tr>
          <tr><td><div class="account">sample_lin</div></td><td>示例课题组乙</td><td>11-21 20:00</td>
            <td><span class="tag warning">已过预计时间</span><div class="secondary">待本人更新，登记未自动结束</div></td>
            <td>11-21 19:05</td><td><span class="contact">lin@example.com</span></td></tr>
          <tr><td><div class="account">sample_chen</div></td><td>示例课题组丙</td><td>无法预计</td>
            <td><span class="tag">无法预计</span><div class="secondary">新实验，暂无法估计</div></td>
            <td>11-21 20:20</td><td><span class="contact">chen@example.com</span></td></tr>
        </tbody>
      </table></div>
      <div class="table-foot">需要协调时，请通过邮箱自行联系；结束本人的登记不会停止 AutoDL 任务，也不表示服务器空闲。</div>
    </section>
    <div class="hint">开机后请及时填写本人登记；计划变化时更新，使用收尾后结束本人登记。</div>
  </main>
</div>
"""


def relative_luminance(color):
    values = [int(color[i:i+2], 16) / 255 for i in (1, 3, 5)]
    linear = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in values]
    return sum(v * w for v, w in zip(linear, (.2126, .7152, .0722)))


def contrast(a, b):
    high, low = sorted([relative_luminance(a), relative_luminance(b)], reverse=True)
    return round((high + .05) / (low + .05), 2)


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=str(BROWSER), headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 1040}, device_scale_factor=1)
    report = {}
    for name, theme in THEMES.items():
        variables = ";".join(f"--{k}:{v}" for k, v in theme.items() if k != "title")
        html = (
            '<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{theme["title"]} · 静态候选</title>'
            f'<style>/* Candidate only. D-063; EXPERIENCE IA/State/Component rules. */\n'
            f':root{{{variables}}}\n{CSS}</style>'
            f'<body><div class="sample"><strong>{theme["title"]}</strong>'
            '<span>虚构数据 · 示例时刻 2026-11-21 21:00 · 两份示意使用相同布局</span></div>'
            f'<div class="frame">{BODY}</div>'
            '<div class="bottom">静态视觉参考，仅用于比较配色和入口清晰度。布局与视觉值尚待确认；按钮没有业务功能，未连接 AutoDL。</div>'
            '</body></html>'
        )
        path = OUT / f"dark-{name}.html"
        path.write_text(html, encoding="utf-8")
        page.goto(path.as_uri(), wait_until="load")
        page.evaluate("document.fonts.ready")
        page.screenshot(path=str(OUT / f"dark-{name}.png"), full_page=True)
        measurements = page.evaluate("""() => ({
          width: innerWidth, height: document.documentElement.scrollHeight,
          horizontalOverflow: document.documentElement.scrollWidth > innerWidth,
          textOverflow: [...document.querySelectorAll('h1,h2,.server-name,td,th,.panel-top,.my-time')]
            .filter(e => e.scrollWidth > e.clientWidth + 2).map(e => e.textContent.trim()),
          visibleNav: [...document.querySelectorAll('.nav-item')].map(e => e.textContent.trim()),
          mainActions: [...document.querySelectorAll('.actions button')].map(e => e.textContent.trim())
        })""")
        pairs = {
            "body": (theme["text"], theme["background"]),
            "secondary": (theme["muted"], theme["surface"]),
            "primary-button": (theme["accent-ink"], theme["accent"]),
            "contact-link": (theme["accent"], theme["surface"]),
            "warning-text": (theme["warning"], theme["warning-bg"]),
            "notice-text": (theme["notice-ink"], theme["notice"]),
        }
        ratios = {key: contrast(*values) for key, values in pairs.items()}
        assert min(ratios.values()) >= 4.5, ratios
        assert not measurements["horizontalOverflow"], measurements
        assert not measurements["textOverflow"], measurements
        report[name] = {"candidate": theme["title"], "colors": theme,
                        "contrastRatios": ratios, "render": measurements}
    browser.close()

(OUT / "static-checks.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"output": str(OUT), "checks": report}, ensure_ascii=False))
