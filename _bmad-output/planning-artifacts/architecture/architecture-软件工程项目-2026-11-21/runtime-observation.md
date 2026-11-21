# 本机环境与包登记观察

2026-11-21（Asia/Shanghai），事先说明仅读取版本后执行。未安装依赖、修改全局环境、生成业务系统或创建业务数据库。

## 本机实际读取

| 工具或包 | 观察结果 |
| --- | --- |
| Python | 3.14.5；Python启动器仅列出该版本 |
| Python附带SQLite运行库 | 3.50.4 |
| 当前Python环境Flask | 3.1.3已安装 |
| 当前Python环境Werkzeug | 3.1.8已安装 |
| 当前Python环境waitress、pytest、Flask-WTF | 包元数据未发现，不据此虚称已可运行 |
| Node | 24.16.0 |
| npm | 11.13.0 |
| uv | 0.13.9，版本字符串含2026-11-17 |
| 常见路径Edge | 157.0.4341.60 |
| 常见路径Chrome | 本次未发现，不等于搜索了全部安装位置或断言未安装 |

这些是已有工具观察，不是项目环境隔离、依赖锁或运行测试。最终项目应使用专属虚拟环境及锁文件；不把全局已安装包当作交付可复现的证据。

## 公开包登记观察

仅准备依赖候选，不能将“latest”自动当作项目选择。兼容范围取服务返回字段，具体组合和实际运行后续仍需核对。

| 包 | 本次返回版本及声明 | 来源 |
| --- | --- | --- |
| Flask | 3.1.3；Python>=3.9 | [PyPI](https://pypi.org/pypi/Flask/json) |
| Werkzeug | 本轮HTTPS握手超时，未获得登记结果；本机已装版本单列上表 | [PyPI查询目标](https://pypi.org/pypi/Werkzeug/json) |
| waitress | 3.0.2；Python>=3.9.0，返回分类列到3.13 | [PyPI](https://pypi.org/pypi/waitress/json) |
| pytest | 9.2.0；Python>=3.10，返回分类含3.14 | [PyPI](https://pypi.org/pypi/pytest/json) |
| Flask-WTF | 1.3.0；Python>=3.10 | [PyPI](https://pypi.org/pypi/Flask-WTF/json) |
| Vue | 3.5.46 | [npm](https://registry.npmjs.org/vue/latest) |
| Vite | 8.3.8；Node ^20.19.0或>=22.12.0 | [npm](https://registry.npmjs.org/vite/latest) |
| create-vue | 3.24.0；Node ^22.18.0或>=24.12.0 | [npm](https://registry.npmjs.org/create-vue/latest) |
| vue-router | 5.5.1；返回Vue ^3.5.34或^4.0.0等peer范围 | [npm](https://registry.npmjs.org/vue-router/latest) |

当前Node版本落在本次Vite及create-vue声明范围内；仅凭包下限或分类不能宣称Python3.14/全部依赖组合已实测。路由、CSRF、测试和应用服务器等工具还没有因本轮查询自动成为用户已批准的独立决定；最终取必要、可说明的组合，避免机械追随latest增加无关依赖。

真实SMTP收发、登录状态、权限、并发、前端构建和浏览器业务测试均未执行，结果待验证。
