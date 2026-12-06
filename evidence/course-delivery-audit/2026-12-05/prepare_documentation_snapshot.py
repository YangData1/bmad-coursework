"""Record documentation-only scope before adding current course entry points."""
from pathlib import Path
import hashlib
import json
import subprocess

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
target=OUT/'documentation-before.json'
if target.exists():
    raise RuntimeError('Snapshot exists; do not overwrite history')
previous=json.loads((ROOT/'evidence/sprints/sprint-2/closeout-execution/protection-before.json').read_text(encoding='utf-8'))
protected={p:sha(ROOT/p) for p in previous['protected'] if p!='README.md'}
current_docs=['README.md','decision-log.md','_bmad-output/implementation-artifacts/sprint-status.yaml',
              '_bmad-output/implementation-artifacts/sprint-plan.md','evidence/metrics.csv',
              'evidence/sprints/sprint-2/progress.md']
current_docs += [f'_bmad-output/implementation-artifacts/epic-{i}-context.md' for i in [1,2,3]]
current_docs += [f'_bmad-output/implementation-artifacts/epic-{i}-retro-2026-12-05.md' for i in [1,2,3]]
(OUT/'before').mkdir(exist_ok=True)
(OUT/'before/README.md').write_bytes((ROOT/'README.md').read_bytes())
index=Path(subprocess.check_output(['git','rev-parse','--git-path','index'],cwd=ROOT).decode().strip())
index=index if index.is_absolute() else ROOT/index
result={'scope':'课程证据补核；README仅增加当前入口/分工/AI声明，旧正文原字节保留；新增根retrospective与录屏提纲；不改产品、规则、接受/状态、实验结算或Git索引。',
        'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip(),
        'branch':subprocess.check_output(['git','branch','--show-current'],cwd=ROOT).decode().strip(),
        'index_sha256':sha(index),'protected':protected,
        'existing_docs_sha256':{p:sha(ROOT/p) for p in current_docs},
        'root_retrospective_existed':(ROOT/'retrospective.md').exists(),
        'previous_closeout_audit':'evidence/sprints/sprint-2/closeout-execution/final-audit.json',
        'previous_audit_scope_note':'该旧审计在收口当时通过；本次获授权文档整理将改变README，不能再次把旧保护集整体无变化的断言套用本次。'}
target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Documentation snapshot saved; protected files:',len(protected))
