"""Export selected visible project messages; never modify session originals."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent / 'conversation-evidence'
SOURCES = [
    ('prd', r'C:\Users\A\.codex\sessions\2026\11\20\rollout-2026-11-20T23-50-38-01a1f9a7-10a6-7ee3-b5b6-26cf78c4de7f.jsonl',
     {500:'AI原提案', 507:'A实质修改D-027及D-029；同一消息的两个不同需求', 514:'AI确认收到修改', 550:'AI记录后的可见回复'}),
    ('ux', r'C:\Users\A\.codex\sessions\2026\11\21\rollout-2026-11-21T12-21-25-01a1fc56-6fe4-7a90-8fa0-db28bbcc8f20.jsonl',
     {614:'AI原提案', 622:'A实质修改D-056', 644:'A澄清保留会话，不另计修改', 658:'AI记录后的可见回复', 944:'D-066补充案例AI原建议', 946:'D-066补充案例A回复，不用于主五项计数'}),
    ('architecture', r'C:\Users\A\.codex\sessions\2026\11\21\rollout-2026-11-21T15-15-04-01a1fcf5-6b29-7640-a330-bc072dd61fca.jsonl',
     {741:'AI原提案', 748:'A实质修改D-082', 765:'A大小写含义澄清，不另计修改', 772:'AI澄清后的可见回复'}),
    ('stories', r'C:\Users\A\.codex\sessions\2026\11\21\rollout-2026-11-21T22-44-00-01a1fe90-6d9c-7310-ad9f-4038fdc9e5f5.jsonl',
     {1459:'AI原2.4提案', 1466:'A实质修改D-103', 1521:'AI记录修改并追问对象', 1528:'A对象澄清D-104，不另计修改', 1531:'AI确认收到对象澄清'}),
]

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def norm(s):
    return str(s).replace('\\','/').rstrip('/').casefold()

OUT.mkdir(exist_ok=True)
index = {'scope':'只包含获授权项目的选定用户可见消息摘录，不是完整会话导出；不含analysis、工具响应、系统提示或数据库。',
         'source_logs_modified':False, 'timestamp_semantics':'原JSONL记录时间；UTC，不等于点击精确时间或投入工时。', 'sources':[]}
for label, name, selected in SOURCES:
    p = Path(name)
    raw = p.read_bytes()
    lines = raw.splitlines(keepends=True)
    meta = json.loads(lines[0])['payload']
    assert norm(meta['cwd']) == norm(ROOT), (meta['cwd'], str(ROOT))
    models = set()
    messages = []
    for n, line in enumerate(lines, 1):
        obj = json.loads(line)
        pay = obj.get('payload', {})
        if obj.get('type') == 'turn_context' and pay.get('model'):
            models.add(pay['model'])
        if n not in selected:
            continue
        assert obj['type'] == 'response_item' and pay['type'] == 'message'
        assert pay['role'] in ('user','assistant') and pay.get('channel') in (None,'final','commentary')
        content = pay['content']
        assert all(c['type'] in ('input_text','output_text') for c in content)
        messages.append({'line':n, 'purpose':selected[n], 'recorded_at_utc':obj['timestamp'],
                         'role':pay['role'], 'channel':pay.get('channel'),
                         'raw_line_sha256_including_newline':sha(line),
                         'text':'\n'.join(c['text'] for c in content)})
    assert len(messages) == len(selected)
    result = {'source_path_local_only':str(p), 'source_sha256_at_extraction':sha(raw),
              'thread_id':meta['id'], 'project_cwd':meta['cwd'],
              'originator':meta.get('originator'), 'cli_version':meta.get('cli_version'),
              'version_caveat':'cli_version是本机会话运行时字段，不是桌面UI版本。',
              'recorded_turn_context_models':sorted(models), 'messages':messages}
    (OUT/f'{label}.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    md = [f'# {label}：本机关键会话摘录', '', index['scope'], '',
          f"线程ID：`{meta['id']}`；本机来源：`{p}`。", '',
          f"源文件SHA256：`{sha(raw)}`。运行时记录：{meta.get('originator')} / CLI {meta.get('cli_version')}；turn_context模型：{', '.join(sorted(models))}。", '',
          '原文包括当时的问题、选项及歧义，均按原样保留。异步回复的XML/JSON包装是本机原记录的一部分。时间是日志记录时间，不能换算工时。', '']
    for msg in messages:
        md += [f"## 原行{msg['line']} · {msg['role']} · {msg['purpose']}", '',
               f"UTC：`{msg['recorded_at_utc']}`；原行SHA256（含行末）：`{msg['raw_line_sha256_including_newline']}`。", '',
               '```text', msg['text'], '```', '']
    (OUT/f'{label}.md').write_text('\n'.join(md),encoding='utf-8')
    index['sources'].append({k:v for k,v in result.items() if k!='messages'} | {'export':f'{label}.json','selected_lines':list(selected)})
(OUT/'index.json').write_text(json.dumps(index,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'sources':len(SOURCES),'messages':sum(len(s[2]) for s in SOURCES),'output':str(OUT)},ensure_ascii=True))
