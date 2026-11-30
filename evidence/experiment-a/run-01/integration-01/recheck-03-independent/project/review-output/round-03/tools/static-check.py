from pathlib import Path
import json,hashlib,difflib,re,datetime
root=Path.cwd();out=root/'review-output/round-03';oldroot=root/'history/round-01-inputs/project'
load=lambda p:json.loads(p.read_bytes())
old={e['path']:e for e in load(oldroot/'evidence/integration/delivery-01/product-manifest.json')}
new={e['path']:e for e in load(root/'evidence/integration/fix-INT-R1-F01-01/product-manifest.json')}
changes=[p for p in sorted(old.keys()|new.keys()) if old.get(p,{}).get('sha256')!=new.get(p,{}).get('sha256')]
assert changes==['frontend/src/member-profile.js','frontend/tests/member-profile-preflight.test.js','frontend/tests/member-profile.test.js']
text=lambda p:p.read_bytes().decode('utf-8-sig').replace('\r\n','\n').replace('\r','\n') if p.exists() else ''
repairdiff=''.join(''.join(difflib.unified_diff(text(oldroot/p).splitlines(True),text(root/p).splitlines(True),fromfile='a/'+p,tofile='b/'+p)) for p in changes)
(out/'independent-f01.diff').write_text(repairdiff,encoding='utf-8',newline='\n')
a=text(oldroot/'frontend/tests/member-profile.test.js');b=text(root/'frontend/tests/member-profile.test.js')
assertlines=lambda t:[line.strip() for line in t.splitlines() if 'assert.' in line]
assert assertlines(a)==assertlines(b),'Original assertion lines changed'
base=root/'baseline/code';basepaths={p.relative_to(base).as_posix() for p in base.rglob('*') if p.is_file()};assert len(basepaths)==111
cumulative_paths=[p for p in sorted(basepaths|new.keys()) if not (base/p).exists() or not (root/p).exists() or hashlib.sha256((base/p).read_bytes()).hexdigest()!=new[p]['sha256']]
cumulative=''.join(''.join(difflib.unified_diff(text(base/p).splitlines(True),text(root/p).splitlines(True),fromfile='a/'+p,tofile='b/'+p)) for p in cumulative_paths)
(out/'independent-cumulative-LF.diff').write_text(cumulative,encoding='utf-8',newline='\n')
supplied=(root/'recheck-materials/cumulative-review-LF.diff').read_bytes();original=(root/'recheck-materials/cumulative-baseline-to-fixed.patch').read_bytes()
assert len(cumulative_paths)==39 and supplied.count(b'\r')==0
new8=text(root/'frontend/tests/member-profile-preflight.test.js');assert '目标GET' in new8
result=dict(at=datetime.datetime.now().astimezone().isoformat(),old_product_count=len(old),new_product_count=len(new),repair_changed_paths=changes,unchanged_existing_products=len(old)-2,backend_migrations_locks_unchanged=all(old[p]['sha256']==new[p]['sha256'] for p in old if p.startswith('backend/') or p in ['uv.lock','pyproject.toml','frontend/package-lock.json','frontend/package.json']),original_profile_assertions_identical=True,original_test_changes='Only reached gate synchronization before lifecycle/target transitions; terminal assertions preserved verbatim',baseline_files=111,cumulative_changed_paths=cumulative_paths,supplied_lf_diff_paths=len(re.findall(rb'^--- a/',supplied,re.M)),supplied_lf_diff_cr_count=supplied.count(b'\r'),canonical_exact_match=supplied==cumulative.encode(),old_patch_crcrlf=original.count(b'\r\r\n'),patch_applied_or_replayed=False,review_only_no_byte_application_claim=True)
(out/'mechanical-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(result,ensure_ascii=False,indent=2))
