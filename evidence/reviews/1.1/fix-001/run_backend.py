"""本次修复开发自检入口；沿用首轮SMTP构造阻断方法，临时文件库fixture提供数据。"""
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import smtplib
import sys

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / 'backend'))
blocked_calls = []


def forbidden_smtp(*_args, **_kwargs):
    blocked_calls.append('blocked')
    raise AssertionError('本轮禁止真实SMTP连接')


smtplib.SMTP = forbidden_smtp
smtplib.SMTP_SSL = forbidden_smtp
started = datetime.now(timezone(timedelta(hours=8))).isoformat()
with (HERE / 'backend.log').open('x', encoding='utf-8') as stream:
    with redirect_stdout(stream), redirect_stderr(stream):
        status = pytest.main(['-v', '-s', '-p', 'no:cacheprovider', 'backend/tests'])
result = {
    'started_at': started,
    'finished_at': datetime.now(timezone(timedelta(hours=8))).isoformat(),
    'pytest_exit_code': int(status),
    'unexpected_real_smtp_attempts': len(blocked_calls),
    'scope': '现有完整后端测试；测试地址均虚构；禁止真实SMTP构造；不读取真实业务库',
}
(HERE / 'backend-result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(result, ensure_ascii=False))
raise SystemExit(status or bool(blocked_calls))
