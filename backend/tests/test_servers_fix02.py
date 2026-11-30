"""Y21-F03：ISO对外契约与库存UTC毫秒分开验证，不改库存及迁移。"""

from datetime import datetime, timezone, timedelta
import re

import pytest

from app import create_app
from app.data.database import opened
from app.services import servers as service
from app.services.registration import iso
from test_auth import login
from test_membership_review import setup
from test_servers import directory, post


@pytest.mark.parametrize('ms,expected', [
    (0, '1970-01-01T00:00:00.000Z'),
    (1, '1970-01-01T00:00:00.001Z'),
    (1795967999999, '2026-11-29T15:59:59.999Z'),
    (1795968000001, '2026-11-29T16:00:00.001Z'),
    (1795996799999, '2026-11-29T23:59:59.999Z'),
    (1795996800001, '2026-11-30T00:00:00.001Z'),
])
def test_y21_f03_created_and_read_iso_exact_database_ms(directory, app, monkeypatch, ms, expected):
    monkeypatch.setattr(service, 'now_ms', lambda: ms)
    response = post(directory[0], {'name': 'F03毫秒边界 ' + str(ms)})
    assert response.status_code == 201
    saved = response.json['data']['server']
    assert isinstance(saved['updated_at'], str)
    assert re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z', saved['updated_at'])
    assert saved['updated_at'] == expected == iso(ms)
    decoded = datetime.fromisoformat(saved['updated_at'])
    delta = decoded - datetime(1970, 1, 1, tzinfo=timezone.utc)
    assert delta // timedelta(milliseconds=1) == ms
    for actor in directory[:3]:
        result = actor.get('/api/servers')
        assert result.status_code == 200 and result.json['data']['servers'] == [saved]
    with opened(app.config['DATABASE_PATH']) as db:
        row = dict(db.execute('SELECT * FROM servers WHERE id=?', (saved['id'],)).fetchone())
        assert type(row['updated_at']) is int and row['updated_at'] == row['created_at'] == ms
        assert db.execute('SELECT typeof(updated_at) FROM servers').fetchone()[0] == 'integer'
    assert post(directory[0], {'name': 'F03毫秒边界 ' + str(ms)}).status_code == 409
    for _ in range(2):
        assert directory[2].get('/api/servers').json['data']['servers'] == [saved]
    restarted = create_app({key: app.config[key] for key in ['APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY']})
    actor = restarted.test_client()
    assert login(actor, 'Review_申请1').status_code == 200
    assert actor.get('/api/servers').json['data']['servers'] == [saved]
    with opened(app.config['DATABASE_PATH']) as db:
        assert dict(db.execute('SELECT * FROM servers WHERE id=?', (saved['id'],)).fetchone()) == row
