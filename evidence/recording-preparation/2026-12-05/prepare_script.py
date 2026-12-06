"""生成录屏文稿与字幕草稿；不录制、不合成语音、不结算实验。"""
from pathlib import Path
import html
import json
import re

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[2]
SCENES=[
dict(id='S01',start=0,end=35,title='问题与范围',
 source='_bmad-output/planning-artifacts/briefs/brief-软件工程项目-2026-11-20/brief.md',
 action='打开产品简报的问题/用户/范围段；再显示本稿的第1幕文字页。不要滚到无关历史。',
 subtitles=['跨课题组服务器资源使用登记与协调系统','记录使用计划与联系方式，帮助成员协调','人工登记不代表实时占用；不自动控制资源'],
 voice='这个课程项目是跨课题组服务器资源使用登记与协调系统。它针对多人共享服务器时，使用计划和联系信息分散、难以协调的问题。成员可以登记自己的使用计划，查看同一服务器上其他成员的未结束计划；管理员维护成员资格和服务器清单。这里首先说明范围：系统显示的是人工登记，不是实时资源监控，也不会自动控制实验平台或保证服务器空闲。后面的操作全部使用明确标注的虚构演示数据。'),
dict(id='S02',start=35,end=85,title='BMAD产物与架构取舍',
 source='README.md',
 action='显示README当前入口，依次切到PRD的FR/NFR、架构AD-6、project-context的PC编号区；每页停留约10秒。',
 subtitles=['BMAD：简报 → PRD → 架构 → 故事 → 实现与验证','7条ADR、16条实现规则；源文档与实际证据分别保留','架构既记录采用方案，也记录未采用方案及理由'],
 voice='项目使用BMAD组织需求、设计、实现和验证证据。交付材料从产品简报、PRD，接续到架构、用户故事、项目实现规则和冲刺状态。PRD中有编号功能需求和两项可测非功能需求。架构保留七条决策，实现规则有十六条。这里以唯一主管理员为例：采用单一归属记录，而不是给多个账号分别维护最高角色标记，并记录备选及未采用理由。架构阶段写的待验证是历史计划，实际是否落实，必须继续查后续测试和接受记录。'),
dict(id='S03',start=85,end=145,title='人工实质修改与真实理由',
 source='evidence/course-delivery-audit/2026-12-05/human-change-navigation.md',
 action='先展示五项导航，再打开conversation-evidence/prd.md的原行500/507消息；最后定位FR-14、AD-6及3.1/3.2接受入口。',
 subtitles=['人工修改：D-027、D-029、D-056、D-082、D-103','D-029：从管理员能力讨论，补充主管理员任免机制','修改事实已补证；未述理由仍未述，不夸大评分达标'],
 voice='人工参与不能只用普通同意来证明。当前核实的五项实质修改，分别是密码不能与当前相同、主管理员任免、身份变化统一提醒、禁止纯数字密码，以及使用者释放资源的收尾责任。重点看第二十九号决定：原建议只在讨论管理员是否具有普通成员能力，我主动补充了主管理员和任免机制，实际理由是管理员可能无法及时响应，也可能离开实验室。原聊天、修改后的需求、架构、故事和验证都有入口。但五项修改事实有证，不等于五条评分要素全部满足。两项当时没有另述理由，一项只说这样子更好；这些缺口如实保留，没有补写历史。'),
dict(id='S04',start=145,end=195,title='两轮敏捷与个人回顾',
 source='retrospective.md',
 action='显示根回顾“两轮结果”表、sprint-status的done状态，再看R1—R3原话；避免将旧段落的待确认读成现状。',
 subtitles=['两轮分别接受10条68点、10条94点','合计3史诗、20故事、162点；故事与冲刺关闭分开决定','R1更清晰；R2/R3负担减少，没有虚构节省工时'],
 voice='敏捷执行分为两轮。第一轮接受十条故事、六十八点；第二轮接受十条、九十四点，共二十条、一百六十二点，覆盖三个史诗。每条故事经历实现、自检、独立评审、必要修复和本人操作接受，不是一次性把状态改成完成。第一轮回顾指出人工检查和目录切换的负担，形成三条改进。第二轮的真实反馈是指引更清楚，准备和交接负担减少。这些是主观评价，没有倒推出节省的分钟数。故事接受、史诗回顾、冲刺结束和课程交付分别判断，未验证边界继续保留。'),
dict(id='S05',start=195,end=235,title='虚构环境与共享计划',
 source='docs/course-demo.md',
 action='先显示虚构账号/数据说明，再切Member窗口 http://127.0.0.1:18701/servers；进入“虚构演示服务器甲”，滚到共享表。录制前登录，不录口令终端。',
 subtitles=['录屏专用新目录：4个虚构账号、2台虚构服务器','准备时MockSMTP模拟验证；正常运行邮件未配置','甲上已有两条共享计划，身份与归属由服务端核验'],
 voice='现在进入实际系统。演示目录是独立新建的，账号、邮箱、课题组和服务器都明确虚构。账号准备通过原注册、申请、主管理员引导和审核流程，验证码只在准备进程中模拟，不发送真实邮件；正常运行仍提示邮件未配置。当前使用普通成员窗口。打开服务器甲，可以查看本人登记，以及同台其他成员的未结束计划和已核对联系信息。这些内容用于协调，不表示资源实际占用情况。'),
dict(id='S06',start=235,end=305,title='成员创建、更新与结束',
 source='frontend/src/views/ServerDetailView.vue',
 action='Member窗口回服务器列表→乙：选“无法预计”→保存本人使用登记；在“本次计划说明”填写“虚构课程演示记录”→保存本人计划更新；点结束→停留阅读收尾提示→先取消一次→再次确认结束。只操作录屏副本，甲的两条计划保留。',
 subtitles=['乙：创建本人登记 → 更新计划说明 → 核对保存结果','结束前展示真实释放责任提示；本次无真实资源操作','确认与取消分开；结束原记录后可按条件新建'],
 voice='接下来在服务器乙展示成员核心闭环。这里选择无法预计，保存一条本人登记。保存后页面显示原登记编号和版本。再更新本人计划说明，核对已保存结果。结束时先打开确认窗口，可以看到正常收尾责任：实际使用者应先关闭本人相关实例或容器、释放占用，再结束人工登记。本次对象全部虚构，不执行任何真实平台操作。先取消，登记应继续保留；再次打开并确认后，原登记终结，不再出现在未结束计划中。这个按钮只改登记，不能自动停止任务、检测释放成功，或证明整台服务器空闲。'),
dict(id='S07',start=305,end=355,title='管理与角色边界',
 source='docs/course-demo.md',
 action='切Head专用窗口（预先登录）→管理→成员管理，选待审Demo_Pending，仅展开查看不批准；再打开角色与交接，展示当前唯一主管理员/有效对象，不执行任免或交接；切回Member窗口展示无管理入口。',
 subtitles=['管理员维护资格与清单，主管理员负责任免和交接','待审账号不等于有效成员；普通成员没有管理入口','演示仅查看边界；并发与旧权限测试引用已有证据'],
 voice='管理功能采用当前资格和角色授权。这个窗口是虚构主管理员，可以查看待审成员申请和角色管理。待审账号虽然已注册，仍没有共享内容的资格。主管理员负责管理员任免和职责交接，普通管理员与普通成员的权限分别受限制。这里展示页面和边界，不为了录屏重复任免或交接。返回普通成员窗口，可以看到它没有管理入口。技术上，服务端会逐次核验当前身份和目标快照；精确的竞争、旧权限和回滚结果引用既有测试，而不是用几次页面点击代替证明。'),
dict(id='S08',start=355,end=400,title='NFR与追溯验证',
 source='evidence/system-verification/2026-12-05-02/system-verification-matrix.md',
 action='打开系统矩阵NFR-1/2、nfr-evidence.json的证据来源，以及五项导航中D-027的测试链接。只展示关键行，不打开配置、数据库或口令文件。',
 subtitles=['NFR-1：未授权共享内容为零，保留正向对照','NFR-2：同人同台未结束唯一、不同成员可共享','真实并发三类各10轮；日志为已有执行，不冒称现场新测'],
 voice='两项非功能需求都关联实际证据。第一项要求未授权请求不能读取共享内容，并有合法请求作为正向对照。第二项要求同一成员在同台服务器上只有一条未结束登记，同时允许不同成员共享。并发验证使用独立连接和同步机制，三类场景各十轮，并核对最终数据，不用顺序请求冒充并发。这里展示的是已有独立执行记录，没有在录屏中重新跑全系统。还可以从功能需求追到架构、故事和具体测试，例如找回密码不能等于当前密码的拒绝断言。'),
dict(id='S09',start=400,end=450,title='评审修复与可复现交付',
 source='evidence/reviews/course-demo/round-02/report.md',
 action='并排或顺序显示round-01结论两项P2、round-02各自closed/verified；切docs/course-demo.md的安装/build/prepare/serve/停止段。不得打开credentials输出。',
 subtitles=['复现首轮需修改；RCD-01/RCD-02第二轮独立关闭','修复：源码与构建关联；故障提示保留数据','新目录按锁安装与运行；当前工具复验通过，不等于教师验收'],
 voice='课程复现也经过独立评审。首轮发现两项问题：前端源码变化可能仍使用旧构建，以及预期启动故障直接显示堆栈。修复后，构建输入和产物建立关联，旧构建会被拒绝并提示重新构建；无效配置、损坏库和错误元数据给出可理解的提示，保留旧数据，要求另建目录。第二轮由原评审独立复验，两项均已关闭验证，新增待修问题为零。首轮需修改与所有失败仍保留。运行指南说明了从新目录按锁安装、准备虚构数据、启动、网址、停止和端口冲突处理；工具复验通过不等于教师机器已验收。'),
dict(id='S10',start=450,end=495,title='AI使用及证据诚实性',
 source='README.md',
 action='打开README单人职责/AI使用声明，切五项导航中“摘录不是完整导出”与“当时理由不足”；不打开本机完整JSONL链接。',
 subtitles=['单人负责需求、取舍、人工操作和交付责任','AI协助文稿、实现、测试与证据整理；接受分别记录','关键消息摘录可抽查；不公开完整聊天或秘密'],
 voice='这是单人课程项目。需求提供、范围取舍、本人操作和最终交付责任由我承担；AI协助规划文稿、代码、测试和证据整理。独立技术评审是未参与实现或修复的聊天完成，不冒充另一名真人。工具和模型版本按实际记录声明，不猜测未核实的版本。本次演示的配音将使用语音合成，字幕和画面用于说明项目证据，不作为真人现场操作或额外人工否决的证明。可抽查的关键聊天保留原消息和指纹，但不公开完整本机日志、无关对话、配置秘密和数据库。'),
dict(id='S11',start=495,end=560,title='实验A（确认截止后必须定稿）',
 source='evidence/experiment-a/run-01/experiment-status-after-acceptance.md',
 action='草稿阶段显示“观察继续、实际截止待确认”。准备就绪后先取得A确认、真实结算，再改此幕与SRT/配音文案；最终展示结算记录及局限，不读占位数字。',
 subtitles=['草稿：实验A继续观察，实际共同截止尚未确认','X完整规划、Y口述：原首评及原修复历史保持','正式成片前：确认截止 → 真实结算 → 更新本幕'],
 voice='这一幕目前仍是准备稿，不能直接用于正式成片。实验A比较完整规划材料条件和口述需求条件。现有阶段记录中，X原首评通过，Y原首评需要修改，后续修复和整合分别留证。但是两组任务不同、非随机，还存在顺序、学习和复用程度等混杂，不能把差异全部归因于规划。有效工时、会话等有缺测，不能补零，也不能计算规划净收益。按照最新安排，先完成交付和录屏准备，再由我明确确认两组共同的实际观察截止。确认后才据真实记录结算返工。如果早于原七天方案，就披露提前截断可能遗漏晚发返工，不声称完成七天观察。'),
dict(id='S12',start=560,end=600,title='剩余风险与交付边界',
 source='KNOWN-LIMITATIONS.md',
 action='显示O26限制/恢复段、课程要求清单尚待完成项；以项目当前成果和边界结束，不出现“全部验收/全部评分达标”。',
 subtitles=['O26：open / root-cause-unknown，课程剩余风险已接受','身份核实失败可能中断操作并清理未保存草稿','保留风险、缺测与未验证边界；不宣称生产适用'],
 voice='最后披露仍然存在的边界。O二六仍为开放、根因未知，可能出现身份核实失败、操作中断和未保存草稿被清理。已有恢复办法是先核对当前身份和原对象已保存结果，再手动重新填写，不自动重放提交。第二百二十二号决定只接受当前版本用于课程交付的剩余风险，不等于修复、生产适用或全系统无保留通过。二十条故事和两轮过程已有接受记录，但现实外部价值、缺测和材料边界继续如实保留。最终交付以实际文档、独立证据、本人确认及成片为准。')
]

SUPPORT={
 'S02':['_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/prd.md',
        '_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/ARCHITECTURE-SPINE.md','_bmad-output/project-context.md'],
 'S03':['evidence/course-delivery-audit/2026-12-05/conversation-evidence/prd.md',
        '_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/prd.md',
        '_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/ARCHITECTURE-SPINE.md',
        'evidence/acceptance/3.1/closeout.md','evidence/acceptance/3.2/closeout.md'],
 'S04':['_bmad-output/implementation-artifacts/sprint-status.yaml','evidence/sprints/sprint-1/review.md','evidence/sprints/sprint-2/review.md'],
 'S08':['evidence/system-verification/2026-12-05-02/nfr-evidence.json','evidence/course-delivery-audit/2026-12-05/human-change-navigation.md'],
 'S09':['evidence/reviews/course-demo/round-01/report.md','docs/course-demo.md'],
 'S10':['evidence/course-delivery-audit/2026-12-05/human-change-navigation.md'],
 'S11':['evidence/experiment-a/run-01/first-round-observations.md','evidence/experiment-a/run-01/observation-cutoff-clarification-2026-12-05.md'],
 'S12':['evidence/course-delivery-audit/2026-12-05/requirements-checklist.md']}


def stamp(seconds):
    ms=round(seconds*1000)
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'


def main():
    assert len(SCENES)==12 and SCENES[-1]['end']==600
    voice=OUT/'voice-text';voice.mkdir(exist_ok=True)
    body=['# 约10分钟录屏：逐幕画面、字幕与AI配音稿（草稿）','',
        '2026-12-05。A选择Windows截图工具录屏、后期字幕及AI配音，不现场麦克风讲解。时间为计划槽位，尚非实测音频或成片时长。实验A的S11待共同实际截止获A确认并真实结算后重写；当前不允许把本稿直接作为最终成片。', '',
        '使用方法：每幕打开列出的文档/页面，按动作录屏；字幕是简短屏显，配音是完整解释，不必逐字相同。操作段留停顿，不为赶时长跳过真实结果。配音建议普通话、自然中速、语气平实；先试听短样再调速。当前本机edge-tts启动被应用控制策略阻止，尚无生成音频。', '',
        '声音与身份：应在成片说明“画面为虚构环境演示，解说为AI合成配音”。计划槽位不能代替同步剪辑；最终SRT须按实际画面和音轨校准。', '']
    cues=[];num=1;spoken=[];spoken_number=1
    cards=[]
    for scene in SCENES:
        source=ROOT/scene['source'];assert source.exists(),source
        time=f"{scene['start']//60:02}:{scene['start']%60:02}—{scene['end']//60:02}:{scene['end']%60:02}"
        body += [f"## {scene['id']} · {time} · {scene['title']}",'',f"打开：[{source.name}](../../../{scene['source']})",'',f"操作：{scene['action']}",'','字幕：','']
        body += [f'- {line}' for line in scene['subtitles']]
        body += ['','AI配音文案：','',scene['voice'],'']
        if SUPPORT.get(scene['id']):
            body+=['逐段对应的原件入口：','']
            for ref in SUPPORT[scene['id']]:
                assert (ROOT/ref).exists(),ref
                body.append(f'- [{ref}](../../../{ref})')
            body.append('')
        (voice/f"{scene['id']}-{'DRAFT-NOT-FINAL' if scene['id']=='S11' else 'draft'}.txt").write_text(scene['voice']+'\n',encoding='utf-8')
        for i,line in enumerate(scene['subtitles']):
            a=scene['start']+(scene['end']-scene['start'])*i/3
            b=scene['start']+(scene['end']-scene['start'])*(i+1)/3
            cues += [str(num),f'{stamp(a)} --> {stamp(b)}',line,''];num+=1
        pieces=[]
        for sentence in re.findall(r'[^。！？]+[。！？]?',scene['voice']):
            while len(sentence)>48:
                split=max(sentence.rfind(mark,16,48) for mark in '，；：')
                split=split+1 if split>=16 else 48
                pieces.append(sentence[:split]);sentence=sentence[split:]
            if sentence:pieces.append(sentence)
        total=sum(map(len,pieces));used=0
        for piece in pieces:
            a=scene['start']+(scene['end']-scene['start'])*used/total;used+=len(piece)
            b=scene['start']+(scene['end']-scene['start'])*used/total
            lines='\n'.join(piece[i:i+24] for i in range(0,len(piece),24))
            spoken += [str(spoken_number),f'{stamp(a)} --> {stamp(b)}',lines,''];spoken_number+=1
        cards.append(f'<section id="{scene["id"]}"><p class="k">{scene["id"]} · {time} · 录屏准备稿</p><h1>{html.escape(scene["title"])}</h1>'+''.join(f'<p>{html.escape(line)}</p>' for line in scene['subtitles'])+'<small>来源：'+html.escape(scene['source'])+'</small></section>')
    body+=['## 后期文件与定稿门禁','',
        '- `subtitles-DRAFT.srt`：与配音文案同词的计划字幕（每行最多24字、最多两行），尚未按真实成片/音频校时。',
        '- `captions-summary-DRAFT.srt`：36条摘要字幕，适合文字说明页；不冒充完整解说的逐字字幕。',
        '- `voice-text/`：12幕可直接导入语音工具的纯文本；S11明确标非最终，不批量误合成。',
        '- `scene-cards.html`：可用Edge打开的文字说明页，不是产品功能，也不是新增证据。',
        '- 配音音频当前未生成；请先完成短试录，再确认可用的语音合成及后期工具。正式稿需要截止确认与真实结算。',
        '- 不把未述理由补成当时理由；不夸大实验因果、净收益或五项评分要素达标。','']
    (OUT/'storyboard.md').write_text('\n'.join(body),encoding='utf-8')
    (OUT/'captions-summary-DRAFT.srt').write_text('\n'.join(cues),encoding='utf-8')
    (OUT/'subtitles-DRAFT.srt').write_text('\n'.join(spoken),encoding='utf-8')
    (OUT/'scenes-DRAFT.json').write_text(json.dumps({'status':'draft','planned_seconds':600,'audio_generated':False,'actual_cutoff':None,'experiment_settled':False,'scenes':SCENES},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    nav=''.join(f'<a href="#{s["id"]}">{s["id"]}</a>' for s in SCENES)
    doc='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>课程演示文字页 · 准备稿</title><style>body{margin:0;background:#0f172a;color:#eef2ff;font:26px/1.65 "Microsoft YaHei",sans-serif}nav{position:fixed;top:0;background:#17233d;width:100%;padding:8px;font-size:18px}nav a{color:#c7d2fe;margin:8px}section{box-sizing:border-box;min-height:100vh;padding:110px 8vw 60px}h1{font-size:44px;margin:15px 0 30px}.k,small{color:#a7b4d0;font-size:18px}small{display:block;margin-top:45px;overflow-wrap:anywhere}</style><nav>'+nav+'</nav>'+''.join(cards)+'</html>'
    (OUT/'scene-cards.html').write_text(doc,encoding='utf-8')
    print(f'12 scenes, {spoken_number-1} spoken captions + 36 summaries, 600 planned seconds; no audio/recording/settlement.')


if __name__=='__main__':main()
