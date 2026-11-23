"""Capture the actual recheck baseline and verify the delivered fix inputs."""
from datetime import datetime, timezone, timedelta
import hashlib, json, os, subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
BASE='49c0d668d1ad6ad13bc99ae3f665d8616e708598'
def git(*args): return subprocess.check_output(['git','-c','core.quotepath=false',*args],cwd=ROOT,stderr=subprocess.PIPE).decode('utf-8')
def fp(rel):
    p=ROOT/rel; return {'path':rel,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def main():
    status=git('status','--porcelain=v1','--untracked-files=all')
    current=sorted(set(git('diff','--name-only',BASE).splitlines())|set(git('ls-files','--others','--exclude-standard').splitlines()))
    # Exclude this round directory from the review input set itself.
    current=[p for p in current if not p.startswith('evidence/reviews/1.3/round-02/')]
    fix_dir=ROOT/'evidence/reviews/1.3/fix-001'
    fix_manifest=json.loads((fix_dir/'delivery/manifest.json').read_text(encoding='utf-8'))
    fix_source={item['path']:item for item in fix_manifest.get('files',[])}
    relevant=['frontend/src/membership.js','frontend/tests/membership.test.js','scripts/verify_membership_feedback.py','scripts/verify_membership_feedback.mjs','scripts/verify_membership_edge.mjs']
    protected=['AGENTS.md','_bmad-output/project-context.md','frontend/src/views/MembershipView.vue','frontend/src/auth.js','frontend/src/api.js','backend/app/api/membership.py','backend/app/services/membership.py','backend/app/data/membership.py','backend/migrations/0003_membership.sql','uv.lock','frontend/package-lock.json','.gitattributes']
    data={'observed_at':datetime.now(timezone(timedelta(hours=8))).isoformat(),'cwd':str(ROOT),'head':git('rev-parse','HEAD').strip(),'branch':git('branch','--show-current').strip(),'thread_id':os.environ.get('CODEX_THREAD_ID'),'baseline_commit':BASE,'status_before':status,'current_changed_files':current,'recheck_scope':'S13-REVIEW-001修复后独立顺序复验；仅证据写入，不改产品/人工结论/索引','relevant_source_fingerprints':[fp(p) for p in relevant],'protected_source_fingerprints':[fp(p) for p in protected],'fix_only_sha256':hashlib.sha256((fix_dir/'fix-only.patch').read_bytes()).hexdigest(),'fix_delivery_manifest_sha256':hashlib.sha256((fix_dir/'delivery/manifest.json').read_bytes()).hexdigest(),'fix_report_sha256':hashlib.sha256((fix_dir/'report.md').read_bytes()).hexdigest(),'previous_round_preserved':True}
    (OUT/'git-status-before.txt').write_text(status,encoding='utf-8')
    (OUT/'baseline.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'head':data['head'],'branch':data['branch'],'changed_files':len(current),'relevant':data['relevant_source_fingerprints'],'protected':len(protected)},ensure_ascii=False))
if __name__=='__main__': main()
