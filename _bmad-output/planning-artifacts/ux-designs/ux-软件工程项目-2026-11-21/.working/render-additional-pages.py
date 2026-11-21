"""Two requested offline UI references, using approved UX and DESIGN tokens."""
from pathlib import Path
import json
import yaml
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parent.parent
meta=yaml.safe_load((ROOT/'DESIGN.md').read_text(encoding='utf-8').split('---',2)[1])
variables=';'.join(f'--{k}:{v}' for k,v in meta['colors'].items())
CSS='''
*{box-sizing:border-box}body{margin:0;background:#0B0F18;color:var(--text);font:15px/1.7 "Microsoft YaHei UI","Microsoft YaHei",sans-serif}
.sample{padding:18px 26px;display:flex;justify-content:space-between;gap:20px;align-items:center}.sample b{font-size:18px}.sample span{font-size:12px;color:var(--muted)}
.frame{margin:0 20px 20px;border:1px solid var(--border);border-radius:12px;overflow:hidden;background:var(--background)}
.topbar{height:76px;padding:0 26px;display:flex;align-items:center;justify-content:space-between;background:var(--navigation);border-bottom:1px solid var(--border)}
.brand{display:flex;align-items:center;gap:12px}.mark{display:grid;place-items:center;border:1px solid var(--primary);border-radius:10px;width:38px;height:38px;color:var(--primary);font-size:19px;font-weight:600}
.brand b{font-size:18px;font-weight:600}.brand small{display:block;color:var(--muted);font-size:12px}.identity{display:flex;align-items:center;gap:12px;font-size:13px}.role{padding:4px 10px;border:1px solid var(--input-border);border-radius:6px;background:var(--raised)}
.layout{display:grid;grid-template-columns:202px minmax(0,1fr);min-height:790px}.side{padding:25px 15px;background:var(--navigation);border-right:1px solid var(--border)}
.group{font-size:12px;color:var(--muted);margin:0 13px 10px}.group.gap{margin-top:28px}.nav{display:flex;gap:10px;align-items:center;margin:4px 0;padding:12px 13px;border-radius:8px;color:var(--muted);text-decoration:none}.nav.selected{background:var(--selected);color:var(--text);box-shadow:inset 3px 0 var(--primary);font-weight:600}.icon{border:1px solid currentColor;border-radius:3px;width:16px;height:16px;flex:none}
main{padding:30px;min-width:0}h1{font-size:27px;line-height:1.4;margin:0;font-weight:600}h2{font-size:18px;line-height:1.5;margin:0;font-weight:600}.lead{color:var(--muted);margin:7px 0 22px;font-size:14px}
.notice{padding:13px 16px;border-radius:8px;border:1px solid var(--border);background:var(--notice);color:var(--notice-text);font-size:13px}.notice.warning{background:var(--warning-surface);color:var(--warning);border-color:var(--warning)}
.cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px;margin-top:26px}.card{padding:23px;border:1px solid var(--border);border-radius:10px;background:var(--surface);display:flex;flex-direction:column;min-height:360px}
.number{width:42px;height:42px;background:var(--selected);color:var(--primary);display:grid;place-items:center;border-radius:9px;font-size:17px;font-weight:600;margin-bottom:22px}.card h2{font-size:21px}.card p{color:var(--muted);font-size:14px;margin:12px 0}.card ul{color:var(--muted);font-size:14px;padding-left:20px;margin:0 0 25px}.card li{padding:3px 0}
.primary{background:var(--primary);color:var(--primary-text);border:1px solid var(--primary);border-radius:8px;min-height:44px;padding:10px 17px;font:600 14px/1.5 "Microsoft YaHei UI","Microsoft YaHei",sans-serif;text-align:center;text-decoration:none}.card .primary{margin-top:auto}.quiet{color:var(--muted);font-size:13px}.foot{padding:0 26px 18px;color:var(--muted);font-size:12px}.small-note{margin-top:24px;color:var(--muted);font-size:13px}
.form-grid{display:grid;grid-template-columns:minmax(0,1fr) 274px;gap:22px;margin-top:23px}.panel{background:var(--surface);border:1px solid var(--border);border-radius:10px;overflow:hidden}.panel-head{padding:17px 21px;border-bottom:1px solid var(--border);display:flex;justify-content:space-between;align-items:center;gap:12px}.form-body{padding:22px}.field{margin-bottom:20px}label{display:block;font-size:14px;margin-bottom:7px}.required{font-size:12px;color:var(--muted);margin-left:7px}input{width:100%;height:44px;border:1px solid var(--input-border);background:var(--background);color:var(--text);font:15px "Microsoft YaHei UI","Microsoft YaHei",sans-serif;border-radius:8px;padding:10px 12px}input[readonly]{color:var(--muted)}.hint{font-size:12px;color:var(--muted);margin-top:7px}.verified{color:var(--success);font-size:12px}.form-end{display:flex;justify-content:flex-end;padding-top:5px}.step{padding:18px 20px;border-bottom:1px solid var(--border)}.step:last-child{border-bottom:0}.step b{font-weight:600;font-size:14px}.step p{margin:6px 0 0;color:var(--muted);font-size:13px}.state{color:var(--warning);font-size:13px}.link{color:var(--primary);text-decoration:underline;text-underline-offset:3px}a:focus-visible,button:focus-visible,input:focus-visible{outline:2px solid var(--primary);outline-offset:3px}
'''

def nav(qualified,selected):
    groups=[]
    if qualified: groups.append(('使用与联系',[('服务器列表','server-list'),('账号查找','account-search')]))
    groups.append(('本人事务',[('我的账号','my-account'),('成员资格','membership')]))
    if qualified: groups.append(('管理工作',[('管理','management')]))
    parts=[]
    for index,(title,links) in enumerate(groups):
        parts.append(f'<div class="group {"gap" if index else ""}">{title}</div>')
        for label,key in links:
            active=' selected' if key==selected else ''
            parts.append(f'<a class="nav{active}" href="#{key}"><span class="icon"></span>{label}</a>')
    return '<aside class="side" aria-label="功能导航">'+''.join(parts)+'</aside>'

cards=[
 ('01','成员管理','审核申请，维护普通成员资格。',['核对平台账号与课题组','反馈审核结果与未通过原因','办理关联修正或撤销资格'],'进入成员管理'),
 ('02','服务器管理','维护服务器清单及登记边界。',['新增、修正名称和识别说明','停用并管理关闭未结束登记','核实后重新启用原清单项'],'进入服务器管理'),
 ('03','角色与交接','分配管理职责，保持唯一主管理员。',['任命有效成员为管理员','将其他管理员降为普通成员','向现有有效管理员移交职责'],'进入角色与交接'),
]
def card_markup(items):
    return ''.join('<section class="card"><div class="number">'+num+'</div><h2>'+title+'</h2><p>'+description+'</p><ul>'+''.join('<li>'+line+'</li>' for line in lines)+'</ul><a class="primary" href="#'+num+'">'+action+'</a></section>' for num,title,description,lines,action in items)

management='''<h1>管理</h1><p class="lead">选择要处理的事项，进入对应的独立管理页面。</p>
<div class="notice">当前身份：主管理员。你也可以从左侧进入服务器列表，按普通成员规则维护本人的使用登记。</div>
<div class="cards">'''+card_markup(cards)+'''</div><p class="small-note">清单停用和重新启用只处理本系统的清单与人工登记；实际服务器启停仍在 AutoDL 办理。</p>'''

membership='''<h1>成员资格</h1><p class="lead">在这里提交本人申请、查看结果，并按原因补正后重新提交。</p>
<div class="notice warning"><b>本次申请未通过，可以补正后重提</b><br>未通过原因：课题组信息与管理员已有记录不一致，请核对后修改。（示例原因）</div>
<div class="form-grid"><section class="panel"><div class="panel-head"><h2>补正成员申请</h2><span class="quiet">仅本人及审核管理员可见</span></div>
<div class="form-body">
<div class="field"><label for="platform">AutoDL 平台账号<span class="required">必填</span></label><input id="platform" value="sample_user" aria-describedby="platform-hint"><div class="hint" id="platform-hint">填写你在私有云使用的个人账号；它不是本系统登录名。</div></div>
<div class="field"><label for="group">所属课题组<span class="required">必填</span></label><input id="group" value="示例课题组甲" aria-describedby="group-hint"><div class="hint" id="group-hint">请核对所属课题组，管理员会依据实际加入关系确认。</div></div>
<div class="field"><label for="email">本人邮箱 <span class="verified">已验证</span></label><input id="email" value="applicant@example.com" readonly aria-describedby="email-hint"><div class="hint" id="email-hint">使用本账号当前已验证邮箱；更换请前往<span class="link">我的账号</span>。</div></div>
<div class="form-end"><button type="button" class="primary">修改并重新提交</button></div>
</div></section>
<aside class="panel" aria-label="申请状态说明"><div class="panel-head"><h2>下一步怎么做</h2></div>
<div class="step"><b>1. 核对并修改资料</b><p>按上方原因补正平台账号或课题组信息。</p></div>
<div class="step"><b>2. 重新提交，等待审核</b><p>本页面显示待审核状态，重提不会自动获批。</p></div>
<div class="step"><b>3. 查看审核结果</b><p>通过后才能查看共享计划与联系信息；未通过可继续按原因补正。</p></div>
<div class="step"><span class="state">当前尚无有效成员资格</span><p>现阶段仅可办理本人账号和申请事务。</p></div></aside></div>'''

def document(title,identity,role,qualified,selected,content,meta_note):
    header=f'<div class="sample"><b>{title} · 静态参考</b><span>虚构数据 · {meta_note} · 按钮无业务功能</span></div>'
    top='<header class="topbar"><div class="brand"><span class="mark">登</span><div><b>跨课题组服务器登记</b><small>人工计划与联系信息</small></div></div><div class="identity">'+identity+'<span class="role">'+role+'</span></div></header>'
    body=header+'<div class="frame">'+top+'<div class="layout">'+nav(qualified,selected)+'<main>'+content+'</main></div></div><div class="foot">离线 HTML/CSS 视觉排版，经浏览器渲染为图片；尚未实现登录、审核、保存或路由，也未连接真实数据及 AutoDL。</div>'
    return f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>{title}静态参考</title><style>:root{{{variables}}}{CSS}</style><body>{body}</body></html>'

documents={
 'management-home':document('管理主页面','principal_demo','主管理员',True,'management',management,'主管理员视角；普通管理员仅显示前两个入口'),
 'membership':document('成员资格页','applicant_demo','申请人',False,'membership',membership,'未通过后补正示例；不是实际审核结果'),
}
reports={}
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',headless=True)
    page=browser.new_page(viewport={'width':1440,'height':1040},device_scale_factor=1)
    for key,html in documents.items():
        path=ROOT/'mockups'/f'{key}.html';path.write_text(html,encoding='utf-8')
        page.goto(path.as_uri(),wait_until='load');page.evaluate('document.fonts.ready')
        report=page.evaluate('''() => ({overflow:document.documentElement.scrollWidth>innerWidth,
          clipped:[...document.querySelectorAll('main,.card,h1,h2,button,input,.notice')].filter(e=>e.scrollWidth>e.clientWidth+2).map(e=>e.textContent.trim()),
          navigation:[...document.querySelectorAll('.nav')].map(e=>e.textContent.trim()),
          entryActions:[...document.querySelectorAll('.card .primary')].map(e=>e.textContent.trim()),
          labels:[...document.querySelectorAll('input')].map(e=>({id:e.id,label:!!document.querySelector('label[for="'+e.id+'"]')}))})''')
        assert not report['overflow'] and not report['clipped'],report
        assert all(x['label'] for x in report['labels']),report
        if key=='membership':
            assert report['navigation']==['我的账号','成员资格'],report
        if key=='management-home':
            assert len(report['entryActions'])==3,report
        page.screenshot(path=str(ROOT/'mockups'/f'{key}.png'),full_page=True)
        reports[key]=report
    # Read-only rendering of the two-entry ordinary-admin state, not a live permission test.
    assert len(cards[:2])==2 and '角色与交接' not in card_markup(cards[:2])
    browser.close()
(ROOT/'.working/additional-pages-checks.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'rendered':list(documents),'clipping':False,'membershipSharedLinks':0,'kind':'static DOM and rendering only'},ensure_ascii=True))
