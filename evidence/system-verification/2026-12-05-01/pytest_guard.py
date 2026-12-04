"""仅本轮外层执行护栏；不能作为提交测试隔离修复通过的替代。"""
import json
import os
from pathlib import Path
import sys

scratch = Path(sys.argv[1]).resolve()
operations = Path(sys.argv[2]).resolve()
arguments = sys.argv[3:]
root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / 'backend'))


def audit(event, args):
    if event in {'open', 'sqlite3.connect'} and isinstance(args[0], (str, bytes, os.PathLike)):
        name = os.fsdecode(args[0])
        if name.startswith('file:'):
            from urllib.parse import unquote, urlsplit
            name = unquote(urlsplit(name).path)
            if os.name=='nt' and len(name)>2 and name[0]=='/' and name[2]==':': name=name[1:]
        p = Path(name).resolve()
        if p.is_relative_to(root / 'instance') or p.is_relative_to(root / 'backend/instance') or (p.parent==root and p.name.startswith('.env') and p.name!='.env.example'):
            raise AssertionError('OUTER_GUARD_PRIVATE_MATERIAL_FORBIDDEN')
    if event in {'socket.connect', 'smtplib.connect'}:
        raise AssertionError('OUTER_GUARD_LIVE_NETWORK_FORBIDDEN')
    if event=='subprocess.Popen':
        executable, command, cwd, env = args
        if Path(str(executable)).stem.lower()=='git':
            if '-C' not in command:
                raise AssertionError('OUTER_GUARD_GIT_REQUIRES_EXPLICIT_PATH')
            repo = Path(command[command.index('-C')+1]).resolve()
            if not repo.is_relative_to(scratch) or repo.is_relative_to(root):
                raise AssertionError('OUTER_GUARD_GIT_OUTSIDE_AUTHORIZED_SCRATCH')
            with operations.open('a', encoding='utf-8') as output:
                output.write(json.dumps(dict(repository=str(repo), verified_before_spawn=True, command=command), ensure_ascii=True)+'\n')
        elif cwd and not Path(cwd).resolve().is_relative_to(scratch):
            raise AssertionError('OUTER_GUARD_CHILD_OUTSIDE_SCRATCH')


sys.addaudithook(audit)
import pytest
raise SystemExit(pytest.main(arguments))
