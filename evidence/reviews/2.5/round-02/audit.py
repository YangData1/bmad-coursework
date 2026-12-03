from pathlib import Path
import difflib, hashlib, json, re, subprocess, sys
ROOT=Path(__file__).resolve().parents[4];OUT=Path(__file__).resolve().parent
sys.stdout.reconfigure(encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*a):return subprocess.check_output(['git','-c','core.quotepath=false',*a],cwd=ROOT,stderr=subprocess.PIPE).decode('utf-8').strip()
def read(n):return json.loads((ROOT/n).read_text(encoding='utf-8'))
def main():
 m=read('evidence/acceptance/2.5/repair-01/delivery/manifest.json')
 pre=read('evidence/acceptance/2.5/repair-01/preflight.json')
 result={'head':git('rev-parse','HEAD'),'branch':git('branch','--show-current')}
 index=Path(git('rev-parse','--git-path','index'));index=index if index.is_absolute() else ROOT/index
 result.update(index_sha256=sha(index),index_unchanged=sha(index)==m['git_index_sha256'],cached_diff=git('diff','--cached','--name-only'))
 result['checks']={k:{'count':len(m[k]),'mismatches':[i['path'] for i in m[k] if not (ROOT/i['path']).is_file() or sha(ROOT/i['path'])!=i['sha256']]} for k in ['source_files','build_files','protected','source_changes','repair_increment','document_changes']}
 result['repair_protected_evidence']={'count':len(pre['protected_evidence']),'mismatches':[p for p,h in pre['protected_evidence'].items() if sha(ROOT/p)!=h]}
 result['patch_hashes']={n:sha(ROOT/'evidence/acceptance/2.5/repair-01/delivery'/n)==h for n,h in m['patches'].items()}
 orig=read('evidence/acceptance/2.5/delivery/manifest.json');orig_source={x['path']:x['sha256'] for x in orig['source_files']}
 result['source_changed_since_first_delivery']=[i['path'] for i in m['source_files'] if orig_source.get(i['path'])!=i['sha256']]
 old_evidence=read('evidence/acceptance/2.5/delivery/evidence-manifest.json')
 result['original_delivery_evidence']={'count':len(old_evidence),'mismatches':[i['path'] for i in old_evidence if sha(ROOT/i['path'])!=i['sha256']]}
 round1_manifest=read('evidence/reviews/2.5/round-01/review-manifest.json')
 round1_entries=round1_manifest if isinstance(round1_manifest,list) else round1_manifest['files']
 result['on_disk_round1_manifest']={'count':len(round1_entries),'mismatches':[i['path'] for i in round1_entries if sha(ROOT/i['path'])!=i['sha256']]}
 rebuilt=[]
 tracked=set(git('diff','--name-only',m['baseline']).splitlines())
 for i in m['source_changes']:
  n=i['path'];old='' if i['new'] else subprocess.check_output(['git','show',m['baseline']+':'+n],cwd=ROOT).decode('utf-8').replace('\r\n','\n')
  rebuilt.append('diff --git a/'+n+' b/'+n+'\n');rebuilt.extend(difflib.unified_diff(old.splitlines(True),(ROOT/n).read_text(encoding='utf-8').splitlines(True),fromfile='/dev/null' if i['new'] else 'a/'+n,tofile='b/'+n,n=3))
 result['full_source_rebuilt_equal']=''.join(rebuilt)==(ROOT/'evidence/acceptance/2.5/repair-01/delivery/source.patch').read_bytes().decode('utf-8')
 before_root=ROOT/'evidence/acceptance/2.5/repair-01/before'
 def patch_from_before(names):
  parts=[]
  for n in names:
   old=(before_root/n).read_bytes().decode('utf-8').replace('\r\n','\n') if (before_root/n).exists() else ''
   new=(ROOT/n).read_bytes().decode('utf-8').replace('\r\n','\n')
   parts.append('diff --git a/'+n+' b/'+n+'\n');parts.extend(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/'+n if old else '/dev/null',tofile='b/'+n,n=3))
  return ''.join(parts)
 result['increment_rebuilt_equal']=patch_from_before([i['path'] for i in m['repair_increment']])==(ROOT/'evidence/acceptance/2.5/repair-01/delivery/source-increment.patch').read_bytes().decode('utf-8')
 result['documents_increment_rebuilt_equal']=patch_from_before([i['path'] for i in m['document_changes'] if (before_root/i['path']).exists()])==(ROOT/'evidence/acceptance/2.5/repair-01/delivery/documents-increment.patch').read_bytes().decode('utf-8')
 initial_sources={i['path']:i['sha256'] for i in pre['initial_source_files']}
 result['repair_before_source_matches_initial']=all(sha(before_root/i['path'])==initial_sources[i['path']] for i in m['repair_increment'] if not i['new_in_repair'])
 docs=[]
 for i in m['document_changes']:
  n=i['path'];old=subprocess.check_output(['git','show',m['baseline']+':'+n],cwd=ROOT).decode('utf-8').replace('\r\n','\n') if n in tracked else ''
  new=(ROOT/n).read_bytes().decode('utf-8').replace('\r\n','\n')
  docs.append('diff --git a/'+n+' b/'+n+'\n');docs.extend(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/'+n if old else '/dev/null',tofile='b/'+n,n=3))
 result['documents_full_rebuilt_equal']=''.join(docs)==(ROOT/'evidence/acceptance/2.5/repair-01/delivery/documents.patch').read_bytes().decode('utf-8')
 repair_evidence=read('evidence/acceptance/2.5/repair-01/delivery/evidence-manifest.json')
 result['repair_evidence']={'count':len(repair_evidence),'mismatches':[i['path'] for i in repair_evidence if sha(ROOT/i['path'])!=i['sha256']]}
 approval=read('evidence/acceptance/2.5/spec-approval.json');spec=(ROOT/approval['spec']).read_text(encoding='utf-8')
 result['frozen_block_equal']=hashlib.sha256(re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>',spec).group().encode()).hexdigest()==approval['frozen_block_sha256']
 expected={i['path'] for i in m['source_changes']+m['document_changes']}
 paths=tracked|set(git('ls-files','--others','--exclude-standard').splitlines())
 result['unexpected_paths']=[p for p in sorted(paths) if p not in expected and not p.startswith(('evidence/acceptance/2.5/','evidence/reviews/2.5/','evidence/reviews/2.4/round-01/empty-npm-config/cache/'))]
 result['review_round1_current_hashes']={p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'evidence/reviews/2.5/round-01').rglob('*') if p.is_file()}
 name='preflight.json' if not (OUT/'preflight.json').exists() else 'final-audit.json'
 if name=='final-audit.json':
  prior=json.loads((OUT/'preflight.json').read_text(encoding='utf-8'))
  result['round1_unchanged_during_recheck']=result['review_round1_current_hashes']==prior['review_round1_current_hashes']
 (OUT/name).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps({k:v for k,v in result.items() if k!='review_round1_current_hashes'},ensure_ascii=False,indent=2))
 assert all(not v['mismatches'] for v in result['checks'].values())
 assert not result['repair_protected_evidence']['mismatches'] and not result['original_delivery_evidence']['mismatches']
 assert result['full_source_rebuilt_equal'] and result['increment_rebuilt_equal'] and result['documents_increment_rebuilt_equal']
 assert result['repair_before_source_matches_initial'] and result['documents_full_rebuilt_equal']
 assert result['index_unchanged'] and not result['cached_diff'] and not result['unexpected_paths'] and not result['repair_evidence']['mismatches']
if __name__=='__main__':main()
