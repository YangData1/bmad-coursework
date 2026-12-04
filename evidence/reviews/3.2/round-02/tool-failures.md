# 本轮工具诊断与失败历史

1. 查找修复封存脚本时误读不存在的 `scripts/capture_demotion_notice_ack_fix.py`。随后用 `rg --files scripts -g '*ack*'` 找到实际 `capture_demotion_notice_ack_delivery.py` 并完整读取。未创建猜测路径或修改产品。
2. 查找密码重置helper时，`rg`的一个参数为不存在的 `scripts/password_reset_edge_helpers.mjs`；已有目标 `verify_password_reset_edge.mjs` 的搜索结果正常，随后读取实际 `verify_password_reset_runtime.py`、`password-reset-edge-probe.mjs` 和后端原API/测试helper，完成隔离路径核对。

这两项是只读路径诊断，不计产品测试失败或成功。输出被显示预算截断的部分按相关文件和段落补读。9次实际验证命令均退出0，详见各 `*-command.json`；没有删改原失败。原开发/首评/修复期间的红测和中间版本证据保持原字节，包括修前10失败和后补边界10通过/1失败。

原首评探针明确断言缺陷存在，原件不适合作为修后绿色断言直接运行。本轮在新目录保留原场景，只把“被阻塞”断言改为“旧请求仍悬挂时新操作已完成”，保存 `original-probe-assertion-changes.patch`；原脚本及修前运行结果保持，没有把预期改变导致的红测误报产品回归。
