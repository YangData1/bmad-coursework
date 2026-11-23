"""校验或还原故事1.2大文件证据；默认只读校验，不覆盖已有原件。"""

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import tempfile

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT/'evidence/acceptance/1.2/large-artifacts.json'


def safe_path(root, relative):
    if Path(relative).is_absolute():
        raise ValueError('索引路径必须相对交付根目录。')
    result = (root/relative).resolve()
    if not result.is_relative_to(root.resolve()):
        raise ValueError('索引路径不能越出交付目录。')
    return result


def digest(path):
    result = hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(1024*1024), b''):
            result.update(block)
    return result.hexdigest()


def verify_or_restore(output_root=None):
    index = json.loads(INDEX.read_text(encoding='utf-8'))
    checks = []
    for item in index['artifacts']:
        original = safe_path(output_root or ROOT, item['original_path'])
        temporary = None
        target = None
        try:
            if output_root is not None and not original.exists():
                original.parent.mkdir(parents=True, exist_ok=True)
                temporary = tempfile.NamedTemporaryFile(dir=original.parent, prefix='.evidence-restore-', delete=False)
                target = Path(temporary.name)
            total, complete = 0, hashlib.sha256()
            for chunk in item['chunks']:
                path = safe_path(ROOT, chunk['path'])
                if digest(path) != chunk['sha256']:
                    raise ValueError('分片摘要不符：'+chunk['path'])
                size, part = 0, hashlib.sha256()
                with gzip.open(path, 'rb') as source:
                    for block in iter(lambda: source.read(1024*1024), b''):
                        size += len(block)
                        part.update(block)
                        complete.update(block)
                        if temporary is not None:
                            temporary.write(block)
                if size != chunk['raw_size'] or part.hexdigest() != chunk['raw_sha256']:
                    raise ValueError('分片解压内容不符：'+chunk['path'])
                total += size
            if total != item['original_size'] or complete.hexdigest() != item['original_sha256']:
                raise ValueError('还原整体摘要不符：'+item['original_path'])
            if temporary is not None:
                temporary.close()
                # 已存在原件只校验；不允许覆盖调用期间新出现的文件。
                with original.open('xb') as restored, target.open('rb') as source:
                    for block in iter(lambda: source.read(1024*1024), b''):
                        restored.write(block)
            if original.exists() and (original.stat().st_size != total or digest(original) != complete.hexdigest()):
                raise ValueError('已有原件摘要不符，未覆盖：'+item['original_path'])
            checks.append(dict(path=item['original_path'], size=total, sha256=complete.hexdigest(),
                               chunks_verified=len(item['chunks']), original_present=original.exists()))
        finally:
            if temporary is not None:
                temporary.close()
            if target is not None:
                # 只清理本次创建的单一临时文件，路径已限定在原件父目录。
                target.unlink(missing_ok=True)
    return checks


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--restore', action='store_true', help='还原缺少的原件；不覆盖已有文件')
    parser.add_argument('--output-root', type=Path, help='另一个还原目标根，仅与--restore一起用')
    args = parser.parse_args()
    if args.output_root and not args.restore:
        parser.error('--output-root必须与--restore一起使用')
    destination = (args.output_root or ROOT).resolve() if args.restore else None
    print(json.dumps(dict(mode='还原/校验' if args.restore else '只读校验',
                         artifacts=verify_or_restore(destination)), ensure_ascii=False, indent=2))
