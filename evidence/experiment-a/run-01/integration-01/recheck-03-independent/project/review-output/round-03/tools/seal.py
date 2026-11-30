from pathlib import Path
import json,hashlib,datetime
root=Path.cwd();out=root/'review-output/round-03';exclude={'output-manifest.json','output-manifest.sha256','seal-check.json'}
end=json.loads((out/'input-end.json').read_bytes());assert end['all_protected_inputs_unchanged'] and end['runtime_product_unchanged'] and all(end['four_ports_available'].values())
files=[]
for p in sorted(out.rglob('*')):
 if not p.is_file() or p.name in exclude:continue
 assert p.resolve().is_relative_to(out.resolve()) and not p.is_symlink()
 raw=p.read_bytes();files.append(dict(path=p.relative_to(out).as_posix(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
manifest=dict(sealed_at=datetime.datetime.now().astimezone().isoformat(),stage='integration/round-03 uninvolved independent followup',file_count=len(files),excluded_self_reference=sorted(exclude),files=files)
mp=out/'output-manifest.json';mp.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8');digest=hashlib.sha256(mp.read_bytes()).hexdigest();(out/'output-manifest.sha256').write_text(digest+'  output-manifest.json\n',encoding='ascii')
# Re-read every public artifact and side digest independently after sealing.
seen=set()
for row in json.loads(mp.read_bytes())['files']:
 p=out/row['path'];key=str(p.resolve()).casefold();assert key not in seen and p.resolve().is_relative_to(out.resolve());seen.add(key)
 raw=p.read_bytes();assert len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256']
assert hashlib.sha256(mp.read_bytes()).hexdigest()==(out/'output-manifest.sha256').read_text().split()[0]
assert hashlib.sha256((root/'REVIEW-INPUTS.json').read_bytes()).hexdigest()==end['review_inputs_sha256']
receipt=dict(checked_at=datetime.datetime.now().astimezone().isoformat(),public_files=len(files),all_output_bytes_sha256_match=True,side_digest_matches=True,output_paths_unique_inside_round03=True,manifest_sha256=digest,protected_input_files_unchanged=2289,review_inputs_sha256=end['review_inputs_sha256'],runtime_product_files_unchanged=134,four_ports_available=end['four_ports_available'],process_audit='process-end.json',input_end_audit='input-end.json',result='passed')
(out/'seal-check.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(receipt,ensure_ascii=False,indent=2))
