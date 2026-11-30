"""只读核对本次精确提交清单；--staged另核对已暂存路径及原始blob字节。不暂存/提交/推送。"""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys

sys.dont_write_bytecode=True
HANDOFF=Path(__file__).resolve().parent
ROOT=Path(__file__).resolve().parents[4]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--staged',action='store_true')
args=parser.parse_args()

def git(*argv,blob=False):
    result=subprocess.run(['git','-c','core.autocrlf=false',*argv],cwd=ROOT,capture_output=True,check=True)
    return result.stdout if blob else result.stdout.decode('utf-8').strip()
def names(data):return {x for x in data.decode('utf-8').split('\0') if x}
def sha(data):return hashlib.sha256(data).hexdigest()

try:
    assert git('rev-parse','HEAD')=='7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5','HEAD已变化；不要使用过期提交清单'
    assert git('branch','--show-current')=='main','当前分支已变化'
    manifest_path=HANDOFF/'commit-files.json'
    raw=manifest_path.read_bytes()
    assert (HANDOFF/'commit-files.sha256').read_text(encoding='ascii').split()[0]==sha(raw),'清单自身摘要不符'
    manifest=json.loads(raw)
    ordered=(HANDOFF/'commit-files.txt').read_text(encoding='utf-8').splitlines()
    expected=set(ordered)
    assert len(expected)==len(ordered)==manifest['file_count'],'路径数量/唯一性不符'
    assert {x['path'] for x in manifest['files']}==expected-set(manifest['self_reference_exclusions']),'清单覆盖不完整'
    for item in manifest['files']:
        path=(ROOT/item['path']).resolve()
        assert path.is_relative_to(ROOT) and path.is_file(),'路径缺失/越界：'+item['path']
        data=path.read_bytes()
        assert len(data)==item['bytes'] and sha(data)==item['sha256'],'字节已变化：'+item['path']
    current=names(git('diff','HEAD','--name-only','--no-renames','-z',blob=True))|names(git('ls-files','--others','--exclude-standard','-z',blob=True))
    assert current==expected,'工作区文件集合变化；缺少='+str(sorted(expected-current)[:8])+'；新增='+str(sorted(current-expected)[:8])
    staged=names(git('diff','--cached','--name-only','--no-renames','-z',blob=True))
    if args.staged:
        assert staged==expected,'暂存路径不等于本次精确清单'
        # 一次批量读取公开暂存blob，确认Git没有换行转换证据；不输出内容。
        batch=subprocess.run(['git','cat-file','--batch'],cwd=ROOT,
            input=''.join(':'+n+'\n' for n in ordered).encode('utf-8'),capture_output=True,check=True).stdout
        offset=0
        for name in ordered:
            end=batch.index(b'\n',offset);header=batch[offset:end].split()
            assert len(header)==3 and header[1]==b'blob','暂存对象无效：'+name
            size=int(header[2]);start=end+1;data=batch[start:start+size];offset=start+size+1
            assert sha(data)==sha((ROOT/name).read_bytes()),'Git暂存发生字节转换：'+name
        assert offset==len(batch)
    else:
        assert not staged,'索引已有暂存；先核实，不覆盖用户暂存内容'
    print(json.dumps({'result':'PASS','file_count':len(expected),'bytes':manifest['total_bytes'],
        'staged_check':args.staged,'staged_raw_bytes_verified':args.staged,
        'git_stage_commit_push_executed':False,'personal_database_or_credentials_read':False},ensure_ascii=False,indent=2))
except (AssertionError,subprocess.CalledProcessError,ValueError,OSError) as error:
    print('STOP: '+str(error),file=sys.stderr)
    sys.exit(1)
