"""本人在本机隐藏输入授权码；只修改本次专用隔离配置，不发信。"""

from getpass import getpass
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[4]


if __name__ == '__main__':
    location = json.loads((ROOT / '.analysis/email-change-real-mail-location.json').read_text(encoding='utf-8'))
    workspace = Path(location['workspace']).resolve()
    assert workspace.is_relative_to(ROOT / '.analysis') and workspace.name.startswith('review-isolated-email-change-real-')
    assert location['send_approved'] and location['approved_mail_count'] == 1
    secret = getpass('请在本机输入QQ的SMTP授权码（输入不显示；不是QQ登录密码）：').strip()
    if not secret or any(ch.isspace() for ch in secret):
        raise SystemExit('授权码未填写或含空白，未保存。')
    path = workspace / 'instance/config.toml'
    content = path.read_text(encoding='utf-8')
    content, count = re.subn(r'^SMTP_APP_PASSWORD\s*=.*$', lambda _: 'SMTP_APP_PASSWORD = ' + json.dumps(secret), content, flags=re.MULTILINE)
    assert count == 1
    path.write_text(content, encoding='utf-8')
    print('授权码已保存在本次隔离配置中，未发送邮件。不要截图或发送该配置文件。')
