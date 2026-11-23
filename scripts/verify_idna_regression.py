"""复用已提交IDNA探针，在新证据目录执行开发回归，不覆盖历史评审。"""

import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    destination=Path(parser.parse_args().output).resolve()
    if not destination.is_relative_to(ROOT) or destination.exists(): raise RuntimeError('指定项目内新目录，保留历史。')
    source=ROOT/'evidence/reviews/1.1/round-02/run_idna.py'
    original=source.read_text(encoding='utf-8')
    old="out = HERE / 'idna'"
    if original.count(old)!=1: raise RuntimeError('历史探针结构变化，先核对。')
    adapted=original.replace(old,'out = Path('+repr(str(destination))+')')
    exec(compile(adapted,str(source),'exec'),{'__file__':str(source),'__name__':'__main__'})
    (destination/'provenance.json').write_text(json.dumps(dict(source=str(source.relative_to(ROOT)).replace('\\','/'),
        source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),adaptation='仅改输出目录',
        independent_review=False,human_acceptance=None),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
