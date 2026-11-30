# 本轮时间表示契约摘录

原路径仅作来源标识，不是外部读取许可。以下来自本组评审同版已批准标准，不是新需求；只在修复阶段新增输入，不能反写初始口述条件。

来源：_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/technical-contract.md
完整文件SHA-256：3ad0ecc8866cb996df8fe72ab93238d7ce689263d0c59d8f15a8c7e0e9724eaa

时刻统一为UTC毫秒整数；接口转换为带`Z`的ISO8601。ID为数据库生成的正整数，名称/邮箱不能用作外键。所有数据库连接启用`PRAGMA foreign_keys=ON`；已建立的账号、服务器及登记不通过级联删除清掉。

来源：_bmad-output/project-context.md
完整文件SHA-256：83ccb3ed2a2f9955b2d27f16283e7826c8e1fe1ad2da8dbbadcaa54ad7bbb154

### PC-12 时间、预计与派生提示

- 来源：P FR-4/5/7；D-084；T§2。
- 约束：输入完整日期和北京时间，接口使用带时区值、输出Z，
  库存UTC毫秒。服务端按事务内当前时间判断严格未来。
  到预计时刻只派生提示，不自动结束或写更新时间；
  unknown不过期，查看不刷新updated_at。
- 检查：过去/相等/未来、无时区输入、跨日期、到期边界、
  unknown及只读前后数据库值测试。
