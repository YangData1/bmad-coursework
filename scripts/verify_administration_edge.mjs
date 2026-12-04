// 3.1实际稳定Edge、独立会话、真实任命；异常只拦传输，不写角色fixture。
import { readFile, writeFile } from 'node:fs/promises'
import { spawnSync } from 'node:child_process'
import path from 'node:path'
import { open, until, expect, pause } from './usage_registration_edge_helpers.mjs'
const [base, output, workspace, python, restart] = process.argv.slice(2)
if (!path.resolve(workspace).startsWith(path.resolve('.analysis/review-isolated-'))) throw new Error('只允许虚构副本')
const privateLogin = JSON.parse(await readFile(path.join(workspace, 'private-login.json'), 'utf8'))
const targets = JSON.parse(await readFile(path.join(workspace, 'administration-targets.json'), 'utf8'))
const [H, M, N, L, U] = targets.accounts, sid = targets.servers[0].id, browsers = [], checks = []
const rolePath = '/api/management/administrators'
const save = (name, value) => writeFile(path.join(output, name + '.json'), JSON.stringify(value, null, 2) + '\n')
async function browser(label) { const b = await open(base, path.join(output, label)); browsers.push(b); return b }
function worker(args) {
  const r = spawnSync(python, ['scripts/verify_administration_runtime.py', '--workspace', workspace, ...args], { cwd: process.cwd(), encoding: 'utf8', windowsHide: true })
  expect(r.status === 0, '隔离worker失败：' + r.stdout + r.stderr)
}
async function snapshot(name) { worker(['--snapshot-output', path.join(output, name + '.json')]); return JSON.parse(await readFile(path.join(output, name + '.json'), 'utf8')) }
async function management(b) {
  await b.navigate('/management'); await until(() => b.evaluate("!!document.querySelector('a[href=\"/management/administrators\"]')"))
  await b.evaluate("document.querySelector('a[href=\"/management/administrators\"]').click()")
  await ready(b)
}
async function ready(b) { await until(() => b.evaluate("!!document.getElementById('refresh-administration') && document.getElementById('administration-feedback')?.innerText.includes('已核对')")) }
async function select(b, account, appointable = true) {
  await until(() => b.evaluate(`!!document.querySelector('button[aria-label="选择角色目标：${account.login_name}"]')`))
  await b.evaluate(`document.querySelector('button[aria-label="选择角色目标：${account.login_name}"]').focus()`); await b.key('Enter','Enter',13)
  await until(() => b.evaluate(`document.querySelector('[data-administration=target]')?.innerText.includes('ID ${account.account_id}') ${appointable ? "&& !!document.getElementById('ask-appointment')" : ''}`))
}
async function ask(b) { await b.clickText('任命为普通管理员'); await until(() => b.evaluate("!!document.querySelector('dialog[open]')")) }
async function confirm(b) { await b.clickText('确认任命') }
async function saved(b) { await until(() => b.evaluate("document.getElementById('administration-feedback')?.innerText.includes('已任命为普通管理员')")) }
async function refresh(b) { await b.clickText('核对当前成员和原账号状态'); await ready(b) }
async function inject(b, code) { await b.evaluate(`window.raw31 ||= window.fetch; ${code}`) }
async function restore(b) { await b.evaluate('window.fetch=window.raw31') }
try {
  const head = await browser('head'), version = await head.call('Browser.getVersion')
  await head.login(H.login_name, privateLogin.head_password || privateLogin.password)
  if (restart === '--preflight') {
    await management(head)
    const member = await browser('member-preflight');await member.login(M.login_name,privateLogin.password)
    expect((await member.api('/api/auth/context')).body.data.account.role==='member','人工副本尚未任命')
    expect((await member.api(rolePath)).status===403,'人工初始member无角色管理')
    expect((await head.api('/api/management/members/applications')).body.data.applications.some(a=>a.account_id===N.account_id),'乙仍待审核')
    expect((await member.api(`/api/servers/${sid}`)).body.data.registration.id===targets.current.id,'人工原登记已准备')
    await save('preflight',{passed:true,version,unappointed:true,human_checks:[],human_acceptance:null})
  } else if (restart) {
    const original = JSON.parse(await readFile(path.join(output, 'final-state.json'), 'utf8'))
    expect(JSON.stringify(await snapshot('restart-state')) === JSON.stringify(original), '同库重启状态完整保持')
    const member = await browser('member-restart'); await member.login(M.login_name, privateLogin.password)
    expect((await member.api('/api/auth/context')).body.data.account.role === 'admin', '重启仍admin')
    expect((await member.api('/api/management/servers')).status === 200, '重启管理能力')
    for (const [item, kind] of [[targets.old,'self'],[targets.closed,'server_disabled']]) expect((await member.api(`/api/registrations/${item.id}`)).body.data.registration.end_kind === kind, '重启三类旧终态保持')
    await save('restart', { passed: true, version, persistent: true })
  } else {
    const member = await browser('member-original'), second = await browser('head-second')
    await member.login(M.login_name, privateLogin.password); await second.login(H.login_name, privateLogin.password)
    expect((await member.api(rolePath)).status === 403, '任命前member不能读角色管理')
    const before = await snapshot('before-appointment'), oldMember = (await head.api(`${rolePath}/${M.account_id}`)).body.data
    await management(head); await select(head, L)
    await inject(head, "window.writes31=0;window.fetch=(...a)=>{if(String(a[0]).endsWith('/appoint')&&a[1]?.method==='POST')window.writes31++;return window.raw31(...a)}")
    await ask(head); expect(await head.evaluate("document.activeElement.id==='cancel-appointment'"), '焦点进取消')
    await head.key('Tab','Tab',9); expect(await head.evaluate("document.activeElement.id==='confirm-appointment'"), 'Tab到确认')
    await head.key('Tab','Tab',9); expect(await head.evaluate("document.activeElement.id==='cancel-appointment'"), 'Tab留窗口')
    await head.key('Escape','Escape',27); await until(() => head.evaluate("!document.querySelector('dialog[open]') && document.activeElement.id==='ask-appointment'"))
    await ask(head); await head.clickText('取消'); expect(await head.evaluate('window.writes31===0'), '取消/Escape无写')
    for (const width of [1280,1440,900,640]) {
      await head.call('Emulation.setDeviceMetricsOverride',{width,height:720,deviceScaleFactor:1,mobile:false});await ask(head)
      expect(await head.evaluate("document.documentElement.scrollWidth<=innerWidth && devicePixelRatio===1 && document.querySelector('dialog[open]').innerText.includes('LongPlatform_') && document.querySelector('dialog[open]').innerText.includes('普通成员 → 普通管理员') && !document.querySelector('dialog[open] input')"), '长目标/布局/影响/无额外输入')
      await head.screenshot('confirmation-'+width);await head.key('Escape','Escape',27)
    }
    await head.call('Emulation.setDeviceMetricsOverride',{width:1280,height:720,deviceScaleFactor:1,mobile:false})
    await select(head,M);await ask(head);await confirm(head);await saved(head)
    expect(await head.evaluate("document.activeElement.id==='administration-feedback'"),'成功反馈焦点')
    const after = await snapshot('after-appointment')
    expect(JSON.stringify(after.registrations)===JSON.stringify(before.registrations) && JSON.stringify(after.profiles)===JSON.stringify(before.profiles) && JSON.stringify(after.head)===JSON.stringify(before.head),'任命不改登记/profile/head')
    expect(after.accounts.find(a=>a.id===M.account_id).management_role==='admin','原ID角色admin')
    // 沿任命前原Cookie，在原页面切回核实，免重输密码取得管理能力。
    await member.evaluate("window.dispatchEvent(new Event('focus'))")
    await until(() => member.evaluate("!!document.querySelector('a.navigation[href=\"/management\"]')"))
    await member.navigate('/management');await until(() => member.evaluate("!!document.querySelector('a[href=\"/management/members\"]')"))
    expect(!await member.evaluate("!!document.querySelector('a[href=\"/management/administrators\"]')"),'新admin无P12入口')
    await member.navigate('/management/members');await until(()=>member.evaluate(`!!document.querySelector('button[aria-label="核对申请：${N.login_name}"]')`))
    await member.evaluate(`document.querySelector('button[aria-label="核对申请：${N.login_name}"]').click()`)
    await until(()=>member.evaluate("!!document.getElementById('decision') && !document.querySelector('fieldset').disabled"))
    await member.evaluate("const decision=document.getElementById('decision');decision.value='approved';decision.dispatchEvent(new Event('change',{bubbles:true}))")
    await member.clickText('保存审核结果');await until(()=>member.evaluate("document.getElementById('review-feedback')?.innerText.includes('审核已保存：通过')"))
    expect((await member.api(`/api/management/members/${N.account_id}`)).body.data.membership_status==='active','原会话实际审核')
    expect((await member.api('/api/management/servers',{name:'虚构新任admin真实清单',description:'不连接AutoDL'})).status===201,'原会话真实新增')
    expect((await member.api(rolePath)).status===403 && (await member.api(`/api/management/members/${H.account_id}/revoke`,{})).status===403,'新admin角色/资格边界')
    await member.navigate(`/servers/${sid}`);await until(()=>member.evaluate("!!document.getElementById('save-update')"))
    expect((await member.api(`/api/servers/${sid}`)).body.data.registration.account_id===M.account_id,'admin保留本人登记')
    checks.push('真实P09/P12任命及原Cookie核实、实际审核/新增、本人登记和权限边界')
    // 旧页重复提交409；不当成撤销本人资格。
    await management(second);await select(second,U);await ask(second)
    const original=(await head.api(`${rolePath}/${U.account_id}`)).body.data
    const body={expected_head_version:original.head.version,expected_revocation_seq:original.target.revocation_seq,expected_demotion_seq:original.target.demotion_seq,expected_membership_status:'active',expected_management_role:'member'}
    expect((await head.api(`${rolePath}/${U.account_id}/appoint`,body)).status===200,'另会话真实任命')
    await confirm(second);await until(()=>second.evaluate("document.getElementById('administration-feedback')?.innerText.includes('目标资格、角色或状态快照已变化')"))
    expect((await second.api('/api/auth/context')).body.data.account.role==='head','普通冲突不误报失权')
    await refresh(second)
    // 响应丢失，真实POST已提交；GET只表达当前事实，不能编造本次请求经过。
    await refresh(head);await select(head,N);await ask(head)
    await inject(head,"window.fetch=async(...a)=>{if(String(a[0]).endsWith('/appoint')&&a[1]?.method==='POST'){await window.raw31(...a);throw new TypeError('fictional response lost')}return window.raw31(...a)}")
    await confirm(head);await until(()=>head.evaluate("document.getElementById('administration-feedback')?.innerText.includes('暂未确认任命结果')"))
    await restore(head);await refresh(head)
    expect(await head.evaluate("document.getElementById('administration-feedback').innerText.includes('不能据此确定') && !document.getElementById('ask-appointment')"),'未知先GET核对，不伪报经过')
    checks.push('旧页重复409/响应丢失后原ID核对，不自动重放')
    // 真正悬挂写响应，继续核对GET，旧响应晚到不能回填。
    await refresh(head);await select(head,L);await ask(head)
    await inject(head,"window.fetch=async(...a)=>{if(String(a[0]).endsWith('/appoint')&&a[1]?.method==='POST'){const r=await window.raw31(...a);window.held31=()=>window.release31(r);return new Promise(resolve=>window.release31=resolve)}return window.raw31(...a)}")
    await confirm(head);await until(()=>head.evaluate('!!window.held31'))
    await refresh(head);expect(await head.evaluate("!document.getElementById('ask-appointment') && document.getElementById('administration-feedback').innerText.includes('当前保存事实')"),'悬挂可核对恢复')
    await head.evaluate('window.held31()');await restore(head);await pause(120)
    expect(!await head.evaluate("!!document.getElementById('ask-appointment')"),'晚写响应不倒退已核实admin')
    checks.push('悬挂写响应恢复与晚响应隔离')
    // 读取错误及身份核实失败不得当成空表或撤销；恢复后原ID继续核对。
    await inject(head,"window.fetch=(...a)=>String(a[0])==='/api/management/administrators'?Promise.reject(new TypeError('fictional read failed')):window.raw31(...a)")
    await head.clickText('核对当前成员和原账号状态');await until(()=>head.evaluate("document.getElementById('administration-feedback')?.innerText.includes('未能读取并核对')"))
    expect(!await head.evaluate("document.querySelector('main').innerText.includes('暂无可查看')"),'失败不伪空')
    await restore(head);await refresh(head)
    await inject(head,"window.fetch=(...a)=>String(a[0])==='/api/auth/context'?Promise.reject(new TypeError('fictional context failed')):window.raw31(...a)")
    await head.evaluate("window.dispatchEvent(new Event('focus'))");await until(()=>head.evaluate("document.querySelector('main').innerText.includes('未能核实当前身份')"))
    expect(!await head.evaluate("!!document.querySelector('[data-administration=target]') || !!document.querySelector('table')"),'身份核实失败先清敏感内容')
    await restore(head);await head.clickText('核对当前身份和原账号状态');await ready(head)
    checks.push('读取/context失败明确反馈、清敏感内容、恢复原ID核对')
    // 旧member快照不得倒退已核实admin；不能给旧请求套新序号。
    await inject(head,`window.fetch=(...a)=>String(a[0])==='${rolePath}/${M.account_id}'?Promise.resolve(new Response(JSON.stringify({ok:true,data:${JSON.stringify(oldMember)}}),{headers:{'Content-Type':'application/json'}})):window.raw31(...a)`)
    await selectClick(head,M)
    await until(()=>head.evaluate("document.getElementById('administration-feedback')?.innerText.includes('未能读取并核对')"))
    expect(!await head.evaluate("!!document.getElementById('ask-appointment')"),'旧member读取不能恢复任命按钮')
    await restore(head);await refresh(head)
    // 读取悬挂后显式重读，再选择其他人；旧响应不能覆盖或抢焦点。
    await inject(head,`window.fetch=async(...a)=>{const r=await window.raw31(...a);if(String(a[0])==='${rolePath}/${M.account_id}'&&!window.readHeld31){window.readHeld31=()=>window.releaseRead31(r);return new Promise(resolve=>window.releaseRead31=resolve)}return r}`)
    await selectClick(head,M);await until(()=>head.evaluate('!!window.readHeld31'))
    await refresh(head);await select(head,L,false)
    await head.evaluate("document.getElementById('refresh-administration').focus();window.readHeld31()")
    await pause(160)
    expect(await head.evaluate(`document.querySelector('[data-administration=target]').innerText.includes('ID ${L.account_id}') && document.activeElement.id==='refresh-administration'`),'旧读取不覆盖其他目标/抢焦点')
    await restore(head)
    checks.push('旧member快照防倒退、悬挂GET恢复、切目标晚响应与焦点保护')
    await head.screenshot('final-role-state')
    // 真正找回重置head，使旧P12在切回/后退/直请求时清除内容，非撤销/降级提醒。
    await inject(head,`window.fetch=async(...a)=>{const r=await window.raw31(...a);if(String(a[0])==='${rolePath}/${U.account_id}'){window.identityHeld31=()=>window.releaseIdentity31(r);return new Promise(resolve=>window.releaseIdentity31=resolve)}return r}`)
    await selectClick(head,U);await until(()=>head.evaluate('!!window.identityHeld31'))
    worker(['--reset-head']);await head.evaluate("window.dispatchEvent(new Event('focus'))")
    await until(()=>head.evaluate("location.pathname==='/login' && document.querySelector('dialog[open]')?.innerText.includes('新密码')"))
    expect((await head.api(rolePath)).status===401,'真实改密旧会话401')
    await head.evaluate('window.identityHeld31()');await pause(120)
    expect(!await head.evaluate("!!document.querySelector('[data-administration=target]') || !!document.querySelector('table')"),'改密清无权内容')
    checks.push('真实Mock找回后旧P12清除、SESSION_RESET准确提醒')
    await save('final-state',await snapshot('final-third-connection'))
    await save('results',{passed:true,version,viewport:'1280x720 CSS/100%;1440/900/640',checks,real_appointment:true,original_cookie:true,real_mail_attempts:0,human_acceptance:null})
  }
} catch(error) {
  for(let i=0;i<browsers.length;i++){try{await browsers[i].screenshot('failure');await save('failure-page-'+i,await browsers[i].evaluate("({url:location.pathname,text:document.body.innerText})"))}catch{}}
  throw error
} finally {for(const b of browsers.reverse())await b.close()}

async function selectClick(b, account) {
  await until(()=>b.evaluate(`!!document.querySelector('button[aria-label="选择角色目标：${account.login_name}"]')`))
  await b.evaluate(`document.querySelector('button[aria-label="选择角色目标：${account.login_name}"]').click()`)
}
