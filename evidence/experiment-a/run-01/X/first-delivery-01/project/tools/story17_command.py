"""记录X内自检命令的原始输出和执行元数据；不调用Git或安装依赖。"""
from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/implementation/1.7/development-01/commands'


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    label, *command = sys.argv[1:]
    if not command or not label.replace('-', '').replace('_', '').isalnum():
        raise SystemExit('须提供简单标签及命令参数。')
    if Path.cwd().resolve() != ROOT or any(Path(arg).name.lower() in {'git', 'git.exe'} for arg in command):
        raise SystemExit('仅从X根执行，不允许Git。')
    OUT.mkdir(parents=True, exist_ok=True)
    temporary = ROOT / 'runtime/story17-temp'
    temporary.mkdir(exist_ok=True)
    env = os.environ.copy()
    overrides = {'TEMP': str(temporary), 'TMP': str(temporary), 'PYTHONDONTWRITEBYTECODE': '1',
                 'PYTHONUTF8': '1', 'PYTHONIOENCODING': 'utf-8',
                 'UV_CACHE_DIR': str(ROOT / 'runtime/uv-cache'), 'UV_NO_PROGRESS': '1', 'UV_NO_CONFIG': '1',
                 'NPM_CONFIG_USERCONFIG': str(temporary / 'empty-user.npmrc'),
                 'NPM_CONFIG_GLOBALCONFIG': str(temporary / 'empty-global.npmrc'),
                 'NPM_CONFIG_CACHE': str(ROOT / 'runtime/npm-cache'), 'NPM_CONFIG_UPDATE_NOTIFIER': 'false'}
    for name in ['empty-user.npmrc','empty-global.npmrc']:
        (temporary / name).touch(exist_ok=True)
    env.update(overrides)
    started = datetime.now().astimezone()
    stem = started.strftime('%Y%m%dT%H%M%S%f') + '-' + label
    logfile = OUT / (stem + '.log')
    with logfile.open('wb') as stream:
        result = subprocess.run(command, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT)
    record = {'label': label, 'command': command, 'cwd': str(ROOT), 'started': started.isoformat(),
              'finished': datetime.now().astimezone().isoformat(), 'exit_code': result.returncode,
              'environment_overrides': overrides, 'stdout_stderr': str(logfile.relative_to(ROOT))}
    (OUT / (stem + '.json')).write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    print(logfile.read_text(encoding='utf-8', errors='replace'))
    print(json.dumps(record, ensure_ascii=False))
    raise SystemExit(result.returncode)


if __name__ == '__main__':
    main()
