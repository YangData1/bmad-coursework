"""本人显式打开真实验证专用Edge配置，不加载日常浏览器配置或执行发码。"""

import argparse
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[4]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', choices=['member', 'head'], default='member')
    args = parser.parse_args()
    location = json.loads((ROOT / '.analysis/email-change-real-mail-location.json').read_text(encoding='utf-8'))
    workspace = Path(location['workspace']).resolve()
    assert workspace.is_relative_to(ROOT / '.analysis') and workspace.name.startswith('review-isolated-email-change-real-')
    edge = next((p for p in [Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'), Path('C:/Program Files/Microsoft/Edge/Application/msedge.exe')] if p.is_file()), None)
    if edge is None:
        raise SystemExit('未找到稳定Edge。')
    subprocess.Popen([str(edge), '--no-first-run', '--no-default-browser-check',
                      f'--user-data-dir={workspace / ("edge-real-" + args.profile)}',
                      'http://127.0.0.1:8019/login'], cwd=ROOT)
