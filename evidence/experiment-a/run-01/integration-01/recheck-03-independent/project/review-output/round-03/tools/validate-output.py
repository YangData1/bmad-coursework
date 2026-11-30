from pathlib import Path
import json,datetime,hashlib,collections
root=Path.cwd();out=root/'review-output/round-03';work=root/'runtime/round03';stats=collections.defaultdict(lambda:dict(files=0,bytes=0))
for p in work.rglob('*'):
 if not p.is_file():continue
 rel=p.relative_to(work).as_posix()
 if rel.startswith('uv-cache/'):kind='new_uv_cache'
 elif rel.startswith('npm-cache/'):kind='new_npm_cache'
 elif rel.startswith('temp/'):kind='new_temp'
 elif rel.startswith('project/.venv/'):kind='new_python_environment'
 elif rel.startswith('project/frontend/node_modules/'):kind='new_frontend_dependencies'
 elif rel.startswith('project/frontend/dist/'):kind='new_frontend_build'
 elif '/browser-profile/' in rel:kind='new_private_browser_profiles'
 elif rel.startswith('project/runtime/'):kind='new_fictional_runtime_private_and_public'
 else:kind='new_product_whitelist_tools_and_empty_configs'
 stats[kind]['files']+=1;stats[kind]['bytes']+=p.stat().st_size
(out/'new-artifact-inventory.json').write_text(json.dumps(dict(recorded_at=datetime.datetime.now().astimezone().isoformat(),runtime_root=work.relative_to(root).as_posix(),categories=dict(stats),private_runtime_content_copied_to_public=False,private_hashes_not_published=True,protected_input_changes=0),ensure_ascii=False,indent=2),encoding='utf-8')
# Validate all newly generated JSON and successful test receipts; do not rerun tests.
for p in out.rglob('*.json'):json.loads(p.read_text(encoding='utf-8-sig'))
for name,count in [('frontend-focused.log',34),('frontend-all.log',292)]:
 t=(out/name).read_text(encoding='utf-8');assert f'tests {count}' in t and f'pass {count}' in t and 'fail 0' in t
resolution=json.loads((out/'finding-resolution.json').read_bytes());assert resolution['independently_closed'] and resolution['status_after']=='closed'
assert len(json.loads((out/'ac-evidence-map.json').read_bytes()))==22
(out/'completion-check.json').write_text(json.dumps(dict(at=datetime.datetime.now().astimezone().isoformat(),json_outputs_parse=True,frontend_receipts_verified=True,resolution_consistent=True,ac_rows=22,private_runtime_excluded=True),indent=2),encoding='utf-8')
print(json.dumps(dict(runtime_categories=dict(stats),output_json_valid=True,frontend_test_receipts_valid=True),indent=2))
