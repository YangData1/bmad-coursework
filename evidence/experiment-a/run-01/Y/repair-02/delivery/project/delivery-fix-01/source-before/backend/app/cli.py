"""仅本机CLI；没有对应网页或HTTP提权接口。"""

import click
from flask import current_app

from .data.database import opened
from .services.administration import BootstrapError, initialize, preview


def register_cli(app):
    @app.cli.command('bootstrap-head')
    @click.option('--login', required=True, help='负责人明确指定的现有系统登录名；不是邮箱。')
    @click.option('--application-version', type=click.IntRange(min=1))
    @click.option('--platform-account')
    @click.option('--research-group')
    @click.option('--verification-source', help='仅填脱敏核对来源，不填秘密或现实个人资料。')
    @click.option('--confirm', is_flag=True, help='已人工核对并明确确认本次目标；脚本调用须提供全部核对参数。')
    def bootstrap_head(login, application_version, platform_account, research_group, verification_source, confirm):
        config = current_app.config
        try:
            with opened(config['DATABASE_PATH'], config['DB_BUSY_TIMEOUT_MS']) as db:
                target = preview(db, config['APP_MODE'], login)
                click.echo(f"本机目标数据库：{config['DATABASE_PATH']}")
                click.echo(f"指定账号ID={target['account_id']}，系统登录名={target['login_name']}；申请版本={target['application_version']}")
                click.echo(f"当前申请平台账号={target['platform_account']}；课题组={target['research_group']}")
                click.echo('将共同写入已核对资料、active/admin、批准申请及唯一head；原账号和密码保留。不代表日常管理功能已交付。')
                if confirm and any(v is None for v in (application_version, platform_account, research_group, verification_source)):
                    raise BootstrapError('VERIFICATION_REQUIRED', '--confirm 仍须明确提供全部核对参数。')
                version = application_version if application_version is not None else click.prompt('人工核对的申请版本', type=click.IntRange(min=1))
                platform = platform_account if platform_account is not None else click.prompt('人工核对的平台账号')
                group = research_group if research_group is not None else click.prompt('人工核对的课题组')
                source = verification_source if verification_source is not None else click.prompt('脱敏核对来源（不填秘密或现实个人资料）')
                if not confirm:
                    click.confirm('已确认上述数据库、指定账号与核对依据，执行首次初始化？', abort=True, default=False)
                result = initialize(db, config['APP_MODE'], login, application_version=version,
                                    platform_account=platform, research_group=group, verification_source=source)
                click.echo(f"初始化成功：原账号ID={result['account_id']}。核对来源：{result['verification_source']}")
                click.echo('请停止bootstrap服务，使用 --mode demo 或 --mode development 正常启动；以原账号原密码登录。')
        except BootstrapError as error:
            raise click.ClickException(f'{error.code}：{error}') from None
