"""1.4修复交付：修复前后差异及从真实HEAD起的完整源码差异，均含新增文件。"""
import argparse
import difflib
import json
from pathlib import Path
import re

import capture_review_delivery as capture

ROOT=capture.ROOT


def fix_only(output, fix_root):
    if output.exists():raise RuntimeError('修复差异已存在，换新轮输出。')
    pre=json.loads((fix_root/'preflight.json').read_text(encoding='utf-8'))
    before=Path(pre['source_snapshot']).resolve()
    if not before.is_relative_to(ROOT/'.analysis'):raise RuntimeError('修复前快照路径不符。')
    paths=set(pre['source_paths'])
    paths.update(p.decode() for p in (capture.git('diff','--name-only','-z',pre['head'])+capture.git('ls-files','--others','--exclude-standard','-z')).split(b'\0') if p and p.decode().startswith(('backend/','frontend/','scripts/')))
    paths.update(p.relative_to(ROOT).as_posix() for p in fix_root.rglob('*') if p.is_file() and p.suffix in {'.py','.mjs','.js'})
    output.parent.mkdir(parents=True,exist_ok=True)
    parts=[]
    for p in sorted(paths):
        original=(before/p).read_text(encoding='utf-8').splitlines(keepends=True) if (before/p).exists() else []
        current=(ROOT/p).read_text(encoding='utf-8').splitlines(keepends=True)
        if original==current:continue
        parts.append('diff --git a/'+p+' b/'+p+'\n'+('new file mode 100644\n' if not (before/p).exists() else '')+
            ''.join(difflib.unified_diff(original,current,fromfile='a/'+p if (before/p).exists() else '/dev/null',tofile='b/'+p)))
    output.write_bytes(''.join(parts).encode('utf-8'))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fix-only');parser.add_argument('--output')
    parser.add_argument('--fix-root',default='evidence/reviews/1.4/fix-001')
    args=parser.parse_args()
    if bool(args.fix_only)==bool(args.output):parser.error('选择--fix-only新补丁或--output新完整交付目录')
    fix_root=Path(args.fix_root).resolve()
    if fix_root.parent!=ROOT/'evidence/reviews/1.4' or not re.fullmatch(r'fix-\d{3}',fix_root.name):
        raise RuntimeError('修复根须为本故事独立fix-NNN目录。')
    destination=Path(args.fix_only or args.output).resolve()
    if not destination.is_relative_to(fix_root):raise RuntimeError('仅写指定本轮修复目录。')
    if args.fix_only:fix_only(destination,fix_root)
    else:
        original=capture.category
        # 本轮独立评审/修复中的可执行探针也属于最新完整源差异，原始日志/图片只列指纹。
        capture.category=lambda path:'source' if path.startswith('evidence/') and Path(path).suffix in {'.py','.mjs','.js'} else original(path)
        capture.capture(destination)
