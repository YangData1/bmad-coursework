"""Review-only pytest wrapper; no product changes or personal configuration reads.

Each test gets an empty config root. An audit hook denies any open beneath the
real project's instance directory, and live SMTP constructors are disabled.
Mail unit tests may still replace those constructors with their own fakes.
"""

from datetime import datetime, timezone, timedelta
import json
import os
from pathlib import Path
import smtplib
import sys

ROOT = Path(__file__).resolve().parents[4]
OUTPUT = Path(__file__).resolve().parent
assert Path.cwd().resolve() == ROOT
sys.path.insert(0, str(ROOT / 'backend'))

for key in list(os.environ):
    if key.startswith('SMTP_') or key in {
        'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY', 'PYTHONPATH',
    }:
        os.environ.pop(key, None)

blocked_opens = []
smtp_attempts = []
personal_root = (ROOT / 'instance').resolve()
personal_files = {(ROOT / name).resolve() for name in ['.env', '.env.local']}


def audit(event, args):
    if event != 'open' or not isinstance(args[0], (str, bytes, os.PathLike)):
        return
    candidate = Path(os.fsdecode(args[0])).resolve()
    if candidate.is_relative_to(personal_root) or candidate in personal_files:
        blocked_opens.append(str(candidate.relative_to(ROOT)))
        raise AssertionError('Review wrapper denied access to personal files')


sys.addaudithook(audit)


def forbidden_smtp(*args, **kwargs):
    smtp_attempts.append('blocked')
    raise AssertionError('Review wrapper denied live SMTP')


smtplib.SMTP = smtplib.SMTP_SSL = forbidden_smtp

import pytest


class Isolation:
    @pytest.fixture(autouse=True)
    def empty_configuration_root(self, monkeypatch, tmp_path):
        import app.config as config
        monkeypatch.setattr(config, 'PROJECT_ROOT', tmp_path / 'empty-config-root')


if __name__ == '__main__':
    result = pytest.main(['-v', '-s'], plugins=[Isolation()])
    (OUTPUT / 'isolation-02.json').write_text(json.dumps({
        'observed_at': datetime.now(timezone(timedelta(hours=8))).isoformat(),
        'pytest_exit_code': int(result),
        'configuration_root': 'per-test empty directory; existing test overrides retained',
        'personal_file_open_attempts_blocked': blocked_opens,
        'live_smtp_constructor_attempts_blocked': smtp_attempts,
        'scope': 'this rerun only; does not undo initial run configuration reads',
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    sys.exit(result)
