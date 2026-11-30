from pathlib import Path
import json,hashlib,datetime,stat,socket
root=Path.cwd().resolve();out=root/'review-output/round-03';expected='bb113c0c4b98a370eb477fc383fccf7a28885430aa0383eaac45155882543574'
def safe(rel,base=root):
 p=base/rel;assert p.resolve().is_relative_to(root),(rel,'outside')
 q=p
 while q!=root:
  assert not q.is_symlink() and not (q.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT),(rel,'reparse');q=q.parent
 return p
indexraw=safe('REVIEW-INPUTS.json').read_bytes();assert hashlib.sha256(indexraw).hexdigest()==expected
idx=json.loads(indexraw);actual=[]
for e in idx['files']:
 p=safe(e['path']);raw=p.read_bytes();row=dict(path=e['path'],bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest());assert row==e,(e['path'],'mismatch');actual.append(row)
assert len(actual)==2289 and len({r['path'].casefold() for r in actual})==2289
lookup={e['path']:e for e in actual}
def verify(entries,base=root):
 seen=set()
 for e in entries:
  p=safe(e['path'],base);k=str(p).casefold();assert k not in seen;seen.add(k);raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==e['sha256'];assert 'bytes' not in e or len(raw)==e['bytes']
 return len(seen)
standards=json.loads(safe('REVIEW-STANDARDS-MANIFEST.json').read_bytes());submission=json.loads(safe('SUBMISSION-MANIFEST.json').read_bytes());product=json.loads(safe('evidence/integration/fix-INT-R1-F01-01/product-manifest.json').read_bytes())
counts=dict(standards=verify(standards),submission=verify(submission),root_product=verify(product),fixed_snapshot=verify(product,safe('evidence/integration/fix-INT-R1-F01-01/product-snapshot')),runtime_product=verify(product,safe('runtime/round03/project')),clean_baseline=len([e for e in actual if e['path'].startswith('baseline/code/')]),repair_delivery=len([e for e in actual if e['path'].startswith('evidence/integration/fix-INT-R1-F01-01/')]))
assert counts==dict(standards=202,submission=383,root_product=134,fixed_snapshot=134,runtime_product=134,clean_baseline=111,repair_delivery=242)
ports={}
for port in (8041,5041,5141,9241):
 with socket.socket() as sock:sock.settimeout(.3);ports[str(port)]=sock.connect_ex(('127.0.0.1',port))!=0
assert all(ports.values())
result=dict(checked_at=datetime.datetime.now().astimezone().isoformat(),cwd=str(root),review_inputs_sha256=expected,review_inputs_bytes=len(indexraw),protected_files=2289,counts=counts,all_sha256_and_bytes_match=True,all_paths_unique_inside_project_no_reparse=True,all_protected_inputs_unchanged=True,runtime_product_unchanged=True,four_ports_available=ports,actual_files=actual)
(out/'input-end.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='actual_files'},ensure_ascii=False,indent=2))
