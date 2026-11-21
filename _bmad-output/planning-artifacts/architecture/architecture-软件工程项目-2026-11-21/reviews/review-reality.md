# 技术存在性、版本与适用性顺序核对

2026-11-21；同一助手执行配置的技术核对维度，无子agent或独立评审。最初Werkzeug登记查询超时后已重查到3.1.8，不把失败当验证通过。

| 选择/种子 | 证据与实际限制 |
| --- | --- |
| Flask3.1.3及模块/会话 | [包登记](https://pypi.org/pypi/Flask/3.1.3/json)、[Blueprint](https://flask.palletsprojects.com/en/stable/blueprints/)、[会话](https://flask.palletsprojects.com/en/stable/quickstart/#sessions)；本机包已装，未实现业务 |
| Python3.14.5与SQLite3.50.4 | 本机读取版本；[Python sqlite3事务](https://docs.python.org/3.14/library/sqlite3.html#transaction-control)、[SQLite部分索引](https://www.sqlite.org/partialindex.html)；显式SQL短事务在临时文件验证，迁移/真实授权未实现 |
| Werkzeug3.1.8 | [登记](https://pypi.org/pypi/Werkzeug/3.1.8/json)、[密码哈希](https://werkzeug.palletsprojects.com/en/stable/utils/#module-werkzeug.security)；scrypt及check接口有据，不等于密码策略已测 |
| Flask-WTF1.3.0 | [登记](https://pypi.org/pypi/Flask-WTF/1.3.0/json)、[CSRF JSON/AJAX](https://flask-wtf.readthedocs.io/en/1.2.x/csrf/)；文档系列用于已存在CSRFProtect机制，具体1.3组合与错误JSON需实现实测 |
| Waitress3.0.2 | [登记](https://pypi.org/pypi/waitress/3.0.2/json)、[Flask部署说明](https://flask.palletsprojects.com/en/stable/deploying/waitress/)确认Windows/应用工厂；声明Python>=3.9、分类到3.13，不虚称3.14组合已验证 |
| pytest9.2.0 | [登记](https://pypi.org/pypi/pytest/9.2.0/json)声明>=3.10并分类3.14；当前未安装项目或运行应用测试 |
| Node24.16/npm11.13/uv0.13.9 | 本机版本读取，非项目构建/锁验证；命令与PATH仍按交付环境记录 |
| Vue3.5.46/Vite8.3.8/plugin6.0.7 | [Vue登记](https://registry.npmjs.org/vue/3.5.46)、[Vite登记](https://registry.npmjs.org/vite/8.3.8)、[插件登记](https://registry.npmjs.org/@vitejs/plugin-vue/6.0.7)；Node/peer声明范围覆盖种子组合，未做构建 |
| Vue Router4.6.4 | [准确版本登记](https://registry.npmjs.org/vue-router/4.6.4)要求Vue^3.5.0，选择满足十二页的较简单路线；当前latest5并非自动必要，不强加其额外peer生态 |
| create-vue3.24.0 | [登记](https://registry.npmjs.org/create-vue/3.24.0)、[官方起步](https://vuejs.org/guide/quick-start.html)；当前Node24.16满足>=24.12。明确JS/Router选择，未执行脚手架或声称默认已生成本项目 |
| QQ SMTP/标准库 | [QQ服务开启](https://service.mail.qq.com/detail/123/141)、[SMTP](https://docs.python.org/3.14/library/smtplib.html)、[secrets](https://docs.python.org/3.14/library/secrets.html)、[hmac](https://docs.python.org/3.14/library/hmac.html)；QQ旧帮助有过时入口，当前账号/授权/端口/TLS/限额须实施时核实，不据教程数值伪报连通 |

检查结论：命名工具与机制有据，必要组合被标为种子和待运行验证；没有把latest或已有全局包冒充实际依赖锁。明确保留Waitress/Python3.14运行、前端构建和真实SMTP三个验证依赖，按首次实现/收信验收前重访，无需改动已选业务范围。
