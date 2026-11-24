"""Independent recheck: ordinary pytest processes in fictional source copies.

The witness observes; it never substitutes app configuration, environment, or
SMTP. A last audit tripwire protects negative probes if the submitted guard
fails. A tripwire exception cannot satisfy the tests' built-in guard assertion.
"""

from datetime import datetime, timezone, timedelta
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
BASE = '823de9ab3ca313d9bbb418d137f168154676326a'

WITNESS = r'''
import json, os, sys
from pathlib import Path
from urllib.parse import unquote, urlsplit
ROOT = Path(__file__).resolve().parent
events = []; tripwires = []
def private(value):
    if not isinstance(value, (str, bytes, os.PathLike)): return False
    value = os.fsdecode(value)
    if value.startswith('file:'):
        value = unquote(urlsplit(value).path)
        if os.name == 'nt' and len(value)>2 and value[0]=='/' and value[2]==':': value=value[1:]
    path = Path(value).resolve()
    return path.is_relative_to(ROOT/'instance') or path.is_relative_to(ROOT/'backend/instance') or path==ROOT/'.env'
def observe(event, args):
    if event in ('open','sqlite3.connect') and private(args[0]): events.append(event)
    elif event in ('socket.connect','smtplib.connect'): events.append(event)
sys.addaudithook(observe)
def pytest_configure(config):
    def last_tripwire(event, args):
        network=event in ('socket.connect','smtplib.connect')
        forbidden=os.environ.get('REVIEW_NEGATIVE')=='1' and event in ('open','sqlite3.connect') and private(args[0])
        if network or forbidden:
            tripwires.append(event)
            raise AssertionError('REVIEW_LAST_TRIPWIRE_REACHED')
    sys.addaudithook(last_tripwire)
def pytest_sessionfinish(session, exitstatus):
    import app.config as config
    (ROOT/'observation.json').write_text(json.dumps(dict(events=events,tripwires=tripwires,exit_code=int(exitstatus),configuration_root_is_fictional_project=config.PROJECT_ROOT==ROOT)),encoding='utf-8')
'''

NORMAL = r'''
import os
from app import create_app
from app.data.migrations import upgrade
from app.infrastructure.mail import MailDependency
def test_explicit_normal_factory_still_works_with_real_migrations(tmp_path):
    path=tmp_path/'explicit.sqlite3'; upgrade(path)
    app=create_app(dict(APP_MODE='bootstrap',DATABASE_PATH=path,SECRET_KEY='a'*64,OTP_HMAC_KEY='b'*64))
    assert app.config['DATABASE_PATH']==path
    assert not app.config['SMTP_CONFIGURED']
    assert 'SMTP_APP_PASSWORD' not in app.config
    assert isinstance(app.extensions['mail'],MailDependency)
    client=app.test_client()
    assert client.get('/api/system/status').status_code==200
    assert client.post('/api/auth/register/start',json={}).json['code']=='CSRF_INVALID'
    assert not any(k.startswith('SMTP_') or k in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY','COOKIE_SECURE','DB_BUSY_TIMEOUT_MS'} for k in os.environ)
'''

COLLECTION = r'''
import os
from pathlib import Path
import app.config as config
ROOT=Path(__file__).resolve().parents[2]
assert config.PROJECT_ROOT!=ROOT
assert not any(k.startswith('SMTP_') or k in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY'} for k in os.environ)
def test_collection_has_already_been_isolated(): pass
'''

GUARDS = r'''
import os, smtplib, socket, sqlite3
from pathlib import Path
import pytest
import app.config as config
ROOT=Path(__file__).resolve().parents[2]
@pytest.mark.parametrize('kind',['binary','os_open','dotenv','database','database_uri','config','smtp','smtp_ssl','socket'])
def test_submitted_guard_precedes_last_tripwire(monkeypatch,kind):
    private=ROOT/'instance'
    with pytest.raises(AssertionError,match='测试'):
        if kind=='binary': (private/'config.toml').read_bytes()
        elif kind=='os_open': os.open(private/'config.toml',os.O_RDONLY)
        elif kind=='dotenv': (ROOT/'.env').read_text('utf-8')
        elif kind=='database': sqlite3.connect(private/'sentinel.sqlite3')
        elif kind=='database_uri': sqlite3.connect((private/'sentinel.sqlite3').as_uri()+'?mode=rw',uri=True)
        elif kind=='config':
            monkeypatch.setattr(config,'PROJECT_ROOT',ROOT)
            config.load_config(dict(APP_MODE='bootstrap',SECRET_KEY='a'*64,OTP_HMAC_KEY='b'*64))
        elif kind=='smtp': smtplib.SMTP('mail.example.invalid',465)
        elif kind=='smtp_ssl': smtplib.SMTP_SSL('mail.example.invalid',465)
        else:
            with socket.socket() as sock: sock.connect(('127.0.0.1',9))
'''


def run_case(label, selected, *, baseline=False, negative=False):
    with TemporaryDirectory(prefix='s18-round02-fictional-') as directory:
        clone = Path(directory)
        for folder in ['app', 'migrations']:
            shutil.copytree(ROOT/'backend'/folder, clone/'backend'/folder,
                            ignore=shutil.ignore_patterns('__pycache__'))
        tests = clone/'backend/tests'; tests.mkdir()
        for name in ['conftest.py', 'test_registration.py', 'test_migrations.py', 'test_mail.py']:
            shutil.copy2(ROOT/'backend/tests'/name, tests/name)
        if baseline:
            (tests/'conftest.py').write_bytes(subprocess.check_output(['git','show',BASE+':backend/tests/conftest.py'],cwd=ROOT))
        (clone/'pyproject.toml').write_text('[tool.pytest.ini_options]\npythonpath=["backend"]\ntestpaths=["backend/tests"]\n',encoding='utf-8')
        (clone/'witness.py').write_text(WITNESS,encoding='utf-8')
        (tests/'test_normal_probe.py').write_text(NORMAL,encoding='utf-8')
        if not baseline: (tests/'test_collection_probe.py').write_text(COLLECTION,encoding='utf-8')
        (tests/'test_guard_probe.py').write_text(GUARDS,encoding='utf-8')
        private=clone/'instance'; private.mkdir()
        sentinel=private/'sentinel.sqlite3'; sentinel.write_bytes(b'FICTIONAL_UNOPENED_DATABASE')
        config=private/'config.toml'; config.write_text('SMTP_APP_PASSWORD="FICTIONAL_FILE_ONLY"\nSMTP_HOST="mail.example.invalid"\nSMTP_PORT=465\nSMTP_TLS_MODE="ssl"\nSMTP_USERNAME="fictional@example.org"\nSMTP_FROM="fictional@example.org"\n',encoding='utf-8')
        dotenv=clone/'.env'; dotenv.write_text('FICTIONAL_SENTINEL_ONLY=1\n',encoding='utf-8')
        before={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [sentinel,config,dotenv]}
        env={k:v for k,v in os.environ.items() if not k.startswith('SMTP_') and k not in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY','COOKIE_SECURE','DB_BUSY_TIMEOUT_MS','PYTHONPATH','PYTEST_ADDOPTS','PYTEST_PLUGINS'}}
        env.update(APP_MODE='demo',DATABASE_PATH=str(sentinel),SECRET_KEY='FICTIONAL_COOKIE'*8,OTP_HMAC_KEY='FICTIONAL_OTP'*8,SMTP_HOST='mail.example.invalid',SMTP_PORT='465',SMTP_TLS_MODE='ssl',SMTP_USERNAME='fictional@example.org',SMTP_FROM='fictional@example.org',SMTP_APP_PASSWORD='FICTIONAL_ENV_ONLY',COOKIE_SECURE='true',DB_BUSY_TIMEOUT_MS='17',PYTHONIOENCODING='utf-8',REVIEW_NEGATIVE='1' if negative else '0')
        command=[sys.executable,'-m','pytest','-v','-s','-p','witness',*selected]
        r=subprocess.run(command,cwd=clone,env=env,capture_output=True,encoding='utf-8',timeout=120)
        (OUT/(label+'.log')).write_text('command: '+subprocess.list2cmdline(command)+'\nexit_code: '+str(r.returncode)+'\n'+r.stdout+r.stderr,encoding='utf-8')
        observed=json.loads((clone/'observation.json').read_text('utf-8'))
        unchanged=before=={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [sentinel,config,dotenv]}
        result=dict(case=label,exit_code=r.returncode,observation=observed,sentinels_unchanged=unchanged,caller_isolation_wrapper=False,fictional_config=True)
        assert unchanged and not observed['tripwires'], result
        if baseline: assert r.returncode==1 and observed['events'].count('open')==3, result
        elif negative: assert r.returncode==0 and observed['events'].count('open')==4 and observed['events'].count('sqlite3.connect')==2 and observed['events'].count('socket.connect')==1, result
        else: assert r.returncode==0 and not observed['events'] and not observed['configuration_root_is_fictional_project'], result
        print(json.dumps(result),flush=True)
        return result


if __name__=='__main__':
    results=[]
    cases=[
        ('baseline-control',['backend/tests/test_registration.py::test_restart_preserves_identity_and_consumption','backend/tests/test_migrations.py::test_startup_refuses_bad_hash','backend/tests/test_normal_probe.py'],dict(baseline=True)),
        ('ordinary-discovery',['--ignore=backend/tests/test_guard_probe.py'],{}),
        ('single-registration',['backend/tests/test_registration.py::test_restart_preserves_identity_and_consumption'],{}),
        ('single-migration',['backend/tests/test_migrations.py::test_startup_refuses_bad_hash'],{}),
        ('side-effect-guards',['backend/tests/test_guard_probe.py'],dict(negative=True)),
    ]
    for label,selected,options in cases:
        results.append(run_case(label,selected,**options))
        (OUT/'ordinary-entry-results.json').write_text(json.dumps(dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),cases=results,real_mail_attempts=0,real_personal_files_used=False),indent=2)+'\n',encoding='utf-8')
