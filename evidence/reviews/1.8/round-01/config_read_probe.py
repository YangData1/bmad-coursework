"""Reproduce the inherited config-read boundary using fictional temp config only."""

from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'backend'))
import app.config as config


if __name__ == '__main__':
    with TemporaryDirectory(prefix='review18-fake-config-') as name:
        fake_root = Path(name)
        fake_file = fake_root / 'instance/config.toml'
        fake_file.parent.mkdir()
        fake_file.write_text('SMTP_APP_PASSWORD = "FICTIONAL_SENTINEL_ONLY"\n', encoding='utf-8')
        reads = []
        original = Path.read_text

        def tracked(path, *args, **kwargs):
            if path == fake_file:
                reads.append('fictional config read')
            return original(path, *args, **kwargs)

        with patch.object(config, 'PROJECT_ROOT', fake_root), patch.object(Path, 'read_text', tracked):
            loaded = config.load_config({
                'APP_MODE': 'bootstrap', 'DATABASE_PATH': fake_root / 'test.sqlite3',
                'SECRET_KEY': 'a' * 64, 'OTP_HMAC_KEY': 'b' * 64,
            })
        result = {
            'observed_at': datetime.now(timezone(timedelta(hours=8))).isoformat(),
            'fake_config_was_read': bool(reads),
            'fake_mail_secret_retained_in_config': loaded.get('SMTP_APP_PASSWORD') == 'FICTIONAL_SENTINEL_ONLY',
            'database_override_respected': loaded['DATABASE_PATH'] == fake_root / 'test.sqlite3',
            'personal_file_access': False, 'real_mail_attempts': 0,
        }
        assert result['fake_config_was_read'] and result['fake_mail_secret_retained_in_config']
        (Path(__file__).parent / 'config-read-probe.json').write_text(
            json.dumps(result, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(result))
