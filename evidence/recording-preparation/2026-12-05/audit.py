"""录屏准备文档与原复验版本核对，不录制/合成/结算。"""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import urllib.request

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
before=json.loads((OUT/'version-preflight.json').read_text(encoding='utf-8'))
changes=[p for p,h in before['protected'].items() if sha(ROOT/p)!=h]
assert not changes,changes
index=Path(subprocess.check_output(['git','rev-parse','--git-path','index'],cwd=ROOT).decode().strip())
index=index if index.is_absolute() else ROOT/index
assert sha(index)==before['index_sha256']
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()==before['head']
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT).strip()
review=json.loads((ROOT/'evidence/reviews/course-demo/round-02/reviewed-delivery-manifest.json').read_text(encoding='utf-8'))
allowed={'README.md','docs/course-demo.md','_bmad-output/implementation-artifacts/spec-portable-course-demo.md',
         'evidence/course-delivery-audit/2026-12-05/requirements-checklist.md'}
doc_changes=[f['path'] for f in review['files'] if sha(ROOT/f['path'])!=f['sha256']]
assert set(doc_changes)==allowed,doc_changes
assert all(sha(ROOT/p)==h for p,h in review['build_inputs'].items())
assert all(sha(ROOT/p)==h for p,h in review['build_files'].items())
findings=json.loads((ROOT/'evidence/reviews/course-demo/round-02/findings.json').read_text(encoding='utf-8'))
assert all(i['current_status']=='closed/verified' for i in findings['issues'])
assert findings['new_required_fixes']==[]
scenes=json.loads((OUT/'scenes-DRAFT.json').read_text(encoding='utf-8'))
assert scenes['planned_seconds']==600 and scenes['actual_cutoff'] is None and not scenes['experiment_settled']
srt=(OUT/'subtitles-DRAFT.srt').read_text(encoding='utf-8')
captions=srt.strip().split('\n\n')
assert len(captions)==88
for caption in captions:
    lines=caption.splitlines()
    assert 1<=len(lines[2:])<=2 and all(len(l)<=24 for l in lines[2:])
plain=''.join(''.join(c.splitlines()[2:]) for c in captions)
assert plain==''.join(s['voice'] for s in scenes['scenes'])
broken=[]
docs=[ROOT/'README.md',ROOT/'docs/course-demo.md',ROOT/'_bmad-output/implementation-artifacts/spec-portable-course-demo.md',
      ROOT/'evidence/course-delivery-audit/2026-12-05/recording-guide.md',
      ROOT/'evidence/course-delivery-audit/2026-12-05/requirements-checklist.md']+list(OUT.glob('*.md'))
for p in docs:
    text=re.sub(r'^```[^\n]*\n.*?^```\s*$','',p.read_text(encoding='utf-8-sig'),flags=re.M|re.S)
    for link in re.findall(r'\]\(([^)]+)\)',text):
        value=link.split('#',1)[0].strip('<>')
        if value and '://' not in link and not(p.parent/value).exists():broken.append({'path':p.relative_to(ROOT).as_posix(),'link':link})
assert not broken,broken
with urllib.request.urlopen('http://127.0.0.1:18701/api/system/status',timeout=3) as r:assert r.status==200
check=subprocess.run(['git','diff','--check'],cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
assert check.returncode==0,check.stdout+check.stderr
result=dict(passed=True,scope='版本/当前文档/字幕草稿核对；非短试录或正式成片验收',
    protected_files_checked=len(before['protected']),protected_changes=changes,original_reviews_and_failures_unchanged=True,
    current_source_and_build_match_recheck=True,reviewed_document_changes_only=doc_changes,build_inputs_matched=44,build_outputs_matched=4,
    issues={'RCD-01':'closed/verified','RCD-02':'closed/verified'},new_required_fixes=0,index_unchanged=True,
    source_code_modified=False,product_tests_rerun=False,recording_environment_ready_for_user_test=True,
    user_login_verified=None,short_test_recorded=None,real_mail_attempts=0,audio_generated=False,
    TTS_failure='edge-tts.exe启动被Windows应用控制策略阻止；未绕过、未通过其他入口执行该被阻止程序。',
    captions=88,summary_captions=36,planned_seconds=600,actual_audio_or_video_duration=None,broken_links=broken,
    final_ready=False,formal_recording=False,experiment_actual_cutoff=None,experiment_settled=False,
    status='等待本人短试录与AI配音/后期工具确认',stage_commit_push=False,
    generated_files={p.relative_to(ROOT).as_posix():sha(p) for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and 'before' not in p.parts and p.name!='audit.json'})
(OUT/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='generated_files'},ensure_ascii=True))


if __name__=='__main__':pass
