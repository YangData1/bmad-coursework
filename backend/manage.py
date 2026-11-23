"""从项目根运行：uv run python backend/manage.py --help。"""

import argparse
from pathlib import Path
import secrets
import sqlite3
import click

from app import create_app
from app.config import ConfigurationError, PROJECT_ROOT, load_config
from app.data.migrations import MigrationError, upgrade


def main():
    parser = argparse.ArgumentParser(description="本机应用基础维护与启动")
    parser.add_argument("command", choices=("configure-local", "init-db", "bootstrap-head", "dev", "serve"))
    parser.add_argument("--mode", choices=("bootstrap", "development", "demo"))
    parser.add_argument("--port", type=int)
    parser.add_argument("--login", help="首次引导的指定系统登录名；其他核对参数由本机交互输入。")
    args = parser.parse_args()
    try:
        if args.command == "configure-local":
            path = PROJECT_ROOT / "instance" / "config.toml"
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x", encoding="utf-8") as file:
                file.write(
                    '# 仅本机保存，禁止提交或发送到聊天。\nAPP_MODE = "bootstrap"\n'
                    f'SECRET_KEY = "{secrets.token_hex(32)}"\n'
                    f'OTP_HMAC_KEY = "{secrets.token_hex(32)}"\n'
                    'DATABASE_PATH = "instance/app.sqlite3"\n'
                )
            print("已生成本机 bootstrap 配置和独立随机密钥；邮件依赖未配置。")
            return 0
        overrides = {"APP_MODE": args.mode} if args.mode else {}
        if args.command == "init-db":
            config = load_config(overrides)
            result = upgrade(config["DATABASE_PATH"], config["DB_BUSY_TIMEOUT_MS"])
            print(f"结构版本={result['version']}，本次迁移={result['applied']}；仅升级结构，不创建业务账号或授予资格。")
            if result["backup"]:
                print("升级前备份已写入同一本机数据目录。")
            return 0
        app = create_app(overrides)
        if args.command == 'bootstrap-head':
            if not args.login:
                parser.error('bootstrap-head 必须明确指定 --login 系统登录名。')
            app.cli.main(args=['bootstrap-head', '--login', args.login], standalone_mode=False)
            return 0
        if args.command == "dev":
            app.run(host="127.0.0.1", port=args.port or 5000, debug=False)
        else:
            from waitress import serve
            print(f"Waitress 启动于 http://127.0.0.1:{args.port or 8000}，模式={app.config['APP_MODE']}", flush=True)
            serve(app, host="127.0.0.1", port=args.port or 8000)
        return 0
    except (ConfigurationError, MigrationError, sqlite3.DatabaseError, OSError, click.ClickException, click.Abort):
        # 配置错误本身只含键名和指导；数据库/IO异常不打印路径或原始文本。
        import sys
        error = sys.exception()
        if isinstance(error, click.Abort):
            print('已取消；未执行初始化。')
        elif isinstance(error, (ConfigurationError, MigrationError, click.ClickException)):
            print(f"启动/维护已拒绝：{error}")
        elif isinstance(error, FileExistsError) and args.command == "configure-local":
            print("本机配置已存在，拒绝覆盖。")
        else:
            print("启动/维护已拒绝：本机数据库或文件不可用，请核对配置、迁移和占用情况。")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
