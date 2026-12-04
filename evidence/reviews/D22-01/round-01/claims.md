# D22-01修复自检报告（待新聊天独立评审）

用户授权后，先在新建主项目外临时根登记绝对路径及433项保护指纹，再实际运行原六项。主项目HEAD仍为bb6ef6a6c1e20128467847f933f063ac08599a96/main。本报告为原处理聊天开发自检，D22-01继续medium/defer/open，不能自行独立关闭。

## 修前事实

- git-before-01：原六项真实执行，5通过、1失败；失败为0006_probe.sql与0006_servers.sql重号，迁移器拒绝连续编号。每项原JUnit及完整日志保留，没有删除或改写失败。
- isolation-before-01：新增虚构污染回归失败。仅在临时检出副本创建的虚构instance/config.toml被启动子进程读取；DB_BUSY_TIMEOUT_MS=-1污染被继承而令启动失败。虚构哨兵不变，无真实邮件/网络，未读取个人配置。这不是重新打开已独立关闭的S18公共pytest前置问题。

## 修复范围

仅backend/tests/test_git_checkout.py和新增backend/tests/test_git_checkout_isolation.py：探针由真实scripts()链计算下一编号，当前0009；统一剔除APP/SMTP/Git/Python继承环境；启动子进程在导入app前安装自己的文件/SQLite/SMTP/网络边界，使用空配置根，明确正常模式种子，不能依赖父pytest审计钩子。正常产品配置加载器、业务代码、已应用0001—0008、属性和锁均未改。

未来升级测试仍真实git add/checkout-index，校验全部旧迁移记录、升级前备份无probe表、升级后probe表及新版本启动。未用hash/blob检查替代执行。此六项中的既有库是按当前八条迁移建立的虚构v8库；不冒称每一个历史业务版本全路径升级已验。app源码仍复制，SQL来自真实检出；完整当前HEAD干净安装/运行另待验。

## 重测和集合关系

| 轮次 | 实际结果 | 说明 |
| --- | --- | --- |
| git-after-01 | 原六项通过、新隔离断言1失败 | 新断言把真实SQLite file URI误比普通路径；另存失败，未削弱隔离边界 |
| git-after-02 | 23/23通过 | 原六项6＋子进程隔离5＋迁移9＋公共隔离3；外层护栏运行 |
| ordinary-after-01 | 23/23通过 | 最终源码直接python -m pytest，无pytest_guard/wrapper插件；验证隔离不依赖本轮外层保护 |
| ordinary-after-02 | 23/23通过 | 增加helper在git init前输出/核实每个仓库绝对路径后的最终源码，仍为普通入口 |

23项是同一组重测，不跨轮累加。六项逐项修前/修后结论、绝对路径、命令与结果见d22-results.json、各轮-command.json、JUnit及log；最终普通入口为ordinary-after-02，源码/测试指纹单独记录。四个负向子进程用虚构文件、SQLite URI和SMTP/SMTP_SSL构造触发边界，独立网络兜底异常不能满足提交防护断言。公共隔离guards轮的虚构故意越界事件是预期拒绝，不是个人访问。

## 待独立确认与下一步

送审完整源码差异见d22-source.patch，指纹见d22-delivery.json，新空白聊天请求见independent-review-request.md。未经独立确认不关闭D22-01；不改原评审及原接受收口。按用户顺序随后做O26-01隔离取证，原根因仍未知。

保护结果见protection-current.json；本次预期已有保护文件变化仅Git测试一份，新增测试/台账/规格/采集工具另列交付。主项目索引、HEAD与受保护业务/规则/SQL/锁保持。20条故事done/162点、史诗/冲刺/项目状态及实验A期限保持，无Git暂存提交推送。
