"""当前应用基础真实进程验证。专用临时库，不连接SMTP，不生成账号数据。"""

import argparse
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import hashlib
from http.cookiejar import CookieJar
import json
import os
from pathlib import Path
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def http(url, *, method="GET", headers=None, opener=None):
    request = urllib.request.Request(url, method=method, headers=headers or {}, data=b"{}" if method == "POST" else None)
    try:
        response = (opener or urllib.request.build_opener()).open(request, timeout=3)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        return response.status, response.read().decode("utf-8"), dict(response.headers)


def wait_url(url):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        try:
            if http(url)[0] == 200:
                return
        except (OSError, urllib.error.URLError):
            pass
        time.sleep(.1)
    raise RuntimeError("进程未在30秒内提供HTTP响应")


def flags():
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}


@contextmanager
def server(command, cwd, env, log):
    with log.open("w", encoding="utf-8") as output:
        process = subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT, **flags())
        try:
            yield process
        finally:
            if process.poll() is None:
                if os.name == "nt":
                    subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True, **flags())
                else:
                    process.terminate()
                process.wait(timeout=15)


def run(command, cwd, env, evidence, name, *, expected=0):
    result = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240, **flags())
    (evidence / f"{name}.log").write_text(
        f"命令：{subprocess.list2cmdline(command)}\n退出码：{result.returncode}\n" + result.stdout + result.stderr,
        encoding="utf-8",
    )
    if result.returncode != expected:
        raise RuntimeError(f"{name}退出码{result.returncode}，详见单独日志")
    return result


def verify(root, evidence, clean=False, edge=False):
    evidence.mkdir(parents=True, exist_ok=True)
    uv, npm, node = shutil.which("uv"), shutil.which("npm.cmd" if os.name == "nt" else "npm"), shutil.which("node")
    env = dict(os.environ, PYTHONIOENCODING="utf-8", UV_LINK_MODE="copy")
    # 不继承个人应用/SMTP配置；专用bootstrap库仅应用当前迁移，无账号数据。
    for key in list(env):
        if key.startswith("SMTP_") or key in {"APP_MODE", "DATABASE_PATH", "SECRET_KEY", "OTP_HMAC_KEY", "UV_PROJECT_ENVIRONMENT", "VIRTUAL_ENV"}:
            env.pop(key)
    # bootstrap运行也显式屏蔽本机文件里的SMTP配置；本工具不执行邮件业务。
    env.update(SMTP_HOST='', SMTP_TLS_MODE='', SMTP_USERNAME='', SMTP_FROM='', SMTP_APP_PASSWORD='')
    runroot = root
    if clean:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        runroot = root / ".analysis" / f"t01-clean-{stamp}"
        runroot.mkdir(parents=True)
        for name in ("pyproject.toml", "uv.lock", ".python-version", ".gitattributes", "README.md", "config.example.toml", ".env.example"):
            shutil.copy2(root / name, runroot / name)
        for name in ("backend", "frontend", "scripts"):
            shutil.copytree(root / name, runroot / name, ignore=shutil.ignore_patterns(".venv", "node_modules", "dist", "__pycache__", ".pytest_cache"))
        run([uv, "sync", "--frozen", "--group", "dev"], runroot, env, evidence, "clean-uv-sync")
        run([npm, "--prefix", "frontend", "ci"], runroot, env, evidence, "clean-npm-ci")
        run([npm, "--prefix", "frontend", "run", "build"], runroot, env, evidence, "clean-build")
        run([uv, "run", "--frozen", "python", "-m", "pytest", "-v"], runroot, env, evidence, "clean-pytest")
        run([npm, "--prefix", "frontend", "test"], runroot, env, evidence, "clean-frontend-tests")
    python = str(runroot / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))
    if clean:
        run([python, "backend/manage.py", "configure-local"], runroot, env, evidence, "clean-configure-local")
        run([python, "backend/manage.py", "configure-local"], runroot, env, evidence, "clean-configure-no-overwrite", expected=1)
    probe = runroot / ".analysis" / f"runtime-{time.time_ns()}"
    probe.mkdir(parents=True)
    import secrets
    env.update(APP_MODE="bootstrap", DATABASE_PATH=str(probe / "runtime.sqlite3"), SECRET_KEY=secrets.token_hex(32), OTP_HMAC_KEY=secrets.token_hex(32))
    run([python, "backend/manage.py", "init-db"], runroot, env, evidence, "init-db")
    run([python, "backend/manage.py", "serve", "--mode", "demo"], runroot, env, evidence, "normal-mode-no-head", expected=1)
    backend_port, vite_port, waitress_port = free_port(), free_port(), free_port()
    env["BACKEND_PORT"] = str(backend_port)
    checks = []
    with server([python, "backend/manage.py", "dev", "--port", str(backend_port)], runroot, env, evidence / "flask-dev.log"):
        wait_url(f"http://127.0.0.1:{backend_port}/api/system/status")
        with server([npm, "--prefix", "frontend", "run", "dev", "--", "--port", str(vite_port)], runroot, env, evidence / "vite.log"):
            base = f"http://127.0.0.1:{vite_port}"
            wait_url(base)
            assert http(base)[0] == 200
            assert json.loads(http(base + "/api/system/status")[1])["data"]["mode"] == "bootstrap"
            jar = CookieJar()
            opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
            token = json.loads(http(base + "/api/auth/csrf", opener=opener)[1])["data"]["csrf_token"]
            assert http(base + "/api/not-delivered", method="POST", opener=opener)[0] == 422
            assert http(base + "/api/not-delivered", method="POST", headers={"X-CSRFToken": token}, opener=opener)[0] == 404
            assert json.loads(http(base + "/api/missing")[1])["code"] == "NOT_FOUND"
            if edge:
                dev_evidence = evidence / "dev-edge"
                dev_evidence.mkdir(parents=True, exist_ok=True)
                run([node, "scripts/verify_edge.mjs", base, str(dev_evidence)], runroot, env, evidence, "dev-edge")
            checks.append("Vite页面、相对/api代理、真实Cookie/CSRF及JSON404通过")
    def database_state():
        db = sqlite3.connect(env["DATABASE_PATH"])
        try:
            return db.execute("SELECT version,script_hash,applied_at FROM schema_migrations").fetchall()
        finally:
            db.close()
    before = database_state()
    for attempt in (1, 2):
        with server([python, "backend/manage.py", "serve", "--port", str(waitress_port)], runroot, env, evidence / f"waitress-{attempt}.log"):
            base = f"http://127.0.0.1:{waitress_port}"
            wait_url(base + "/api/system/status")
            status, html, _ = http(base)
            assert status == 200 and 'id="app"' in html
            assert http(base + "/setup")[0] == 200
            asset = re.search(r'src="([^"]+\.js)"', html).group(1)
            assert http(base + asset)[0] == 200
            for path in ("/api/missing", "/assets/missing.js", "/missing.css"):
                status, body, _ = http(base + path)
                assert status == 404 and json.loads(body)["ok"] is False
            if edge and attempt == 1:
                run([node, "scripts/verify_edge.mjs", base, str(evidence)], runroot, env, evidence, "edge")
        assert database_state() == before
    checks.append("Python/Waitress构建同源、页面深链接、真实JS资源、API/静态404及重启持久化通过")
    connection = sqlite3.connect(env['DATABASE_PATH'])
    try:
        actual_tables = [r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    finally:
        connection.close()
    state = {
        "recorded_at": datetime.now(timezone(timedelta(hours=8))).isoformat(),
        "code_baseline": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip(),
        "code_state": "当前未提交工作区；文件指纹见本次交付manifest，不以HEAD冒充当前源码",
        "clean_directory": str(runroot) if clean else None,
        "python": sys.version, "sqlite": sqlite3.sqlite_version,
        "checks": checks, "normal_mode_without_head": "按约拒绝（退出1）",
        "tables": actual_tables, "mail": "未配置；未发信；test使用MockSMTP",
        "locks": {name: hashlib.sha256((runroot / name).read_bytes()).hexdigest() for name in ("uv.lock", "frontend/package-lock.json")},
    }
    (evidence / "runtime-results.json").write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(state, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clean", action="store_true")
    parser.add_argument("--edge", action="store_true")
    parser.add_argument("--output", required=True)
    options = parser.parse_args()
    verify(ROOT, Path(options.output).resolve(), options.clean, options.edge)
