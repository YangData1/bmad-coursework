# round-02 AC追溯

本轮只复验F01及受影响回归；不覆盖原首评或声称重新执行全部AC后端断言。

|AC|范围结果|本轮证据|
|---|---|---|
|AC-1.7-01 核对后更新原关联|本轮相关前端/两模式Edge检查符合；不扩称该AC全部后端断言重新执行|profile-34.log、frontend-full.log、两模式Edge，详JSON|
|AC-1.7-02 未核对前及失败仍用旧关联|本轮相关前端/两模式Edge检查符合；不扩称该AC全部后端断言重新执行|profile-34.log、frontend-full.log、两模式Edge，详JSON|
|AC-1.7-03 输入规则与独立唯一|本轮相关前端/两模式Edge检查符合；不扩称该AC全部后端断言重新执行|profile-34.log、frontend-full.log、两模式Edge，详JSON|
|AC-1.7-04 变更后的正确查找|本轮相关前端/两模式Edge检查符合；不扩称该AC全部后端断言重新执行|profile-34.log、frontend-full.log、两模式Edge，详JSON|
|AC-1.7-05 当前权限及对象边界|本轮相关前端/两模式Edge检查符合；不扩称该AC全部后端断言重新执行|profile-34.log、frontend-full.log、两模式Edge，详JSON|
|AC-1.7-06 并发资料修正与旧页|前端/旧版或交叉回归符合；独立连接竞争/故障回滚后端本轮未重跑|profile-34.log、frontend-full.log、两模式Edge，详JSON|
|AC-1.7-07 身份、资格和原记录保留|本轮相关前端/两模式Edge检查符合；不扩称该AC全部后端断言重新执行|profile-34.log、frontend-full.log、两模式Edge，详JSON|
|AC-1.7-08 原子保存、故障与结果不明|本轮相关前端/两模式Edge检查符合；不扩称该AC全部后端断言重新执行|profile-34.log、frontend-full.log、两模式Edge，详JSON|
|AC-1.7-09 共享隐私与同页可操作性|F01对应技术断言通过；独立关闭有保留|profile-34.log、frontend-full.log、两模式Edge，详JSON|
|AC-1.7-10 真实前序联动和证据|F01对应技术断言通过；独立关闭有保留|profile-34.log、frontend-full.log、两模式Edge，详JSON|
|AC-2.1-01 管理者完成新增闭环|本轮相关前端/两模式Edge检查符合；不扩称该AC全部后端断言重新执行|frontend-full.log、两模式Edge，详JSON|
|AC-2.1-02 名称输入与识别边界|本轮相关前端/两模式Edge检查符合；不扩称该AC全部后端断言重新执行|frontend-full.log、两模式Edge，详JSON|
|AC-2.1-03 现有完整名称不重复也不被覆盖|本轮相关前端/两模式Edge检查符合；不扩称该AC全部后端断言重新执行|frontend-full.log、两模式Edge，详JSON|
|AC-2.1-04 有效成员找到同一目标|本轮相关前端/两模式Edge检查符合；不扩称该AC全部后端断言重新执行|frontend-full.log、两模式Edge，详JSON|
|AC-2.1-05 读写权限及CSRF|本轮相关前端/两模式Edge检查符合；不扩称该AC全部后端断言重新执行|frontend-full.log、两模式Edge，详JSON|
|AC-2.1-06 同名和不同名并发新增|前端/旧版或交叉回归符合；独立连接竞争/故障回滚后端本轮未重跑|frontend-full.log、两模式Edge，详JSON|
|AC-2.1-07 排队、撤销或重置后的新入口保护|本轮相关前端/两模式Edge检查符合；不扩称该AC全部后端断言重新执行|frontend-full.log、两模式Edge，详JSON|
|AC-2.1-08 故障回滚和数据库忙碌|前端/旧版或交叉回归符合；独立连接竞争/故障回滚后端本轮未重跑|frontend-full.log、两模式Edge，详JSON|
|AC-2.1-09 提交中及结果不明|本轮相关前端/两模式Edge检查符合；不扩称该AC全部后端断言重新执行|frontend-full.log、两模式Edge，详JSON|
|AC-2.1-10 加载、空结果和只读|本轮相关前端/两模式Edge检查符合；不扩称该AC全部后端断言重新执行|frontend-full.log、两模式Edge，详JSON|
|AC-2.1-11 视觉、完整名称与键盘|本轮相关前端/两模式Edge检查符合；不扩称该AC全部后端断言重新执行|frontend-full.log、两模式Edge，详JSON|
|AC-2.1-12 迁移、持久化与演示|两模式实际进程重启通过；迁移/备份矩阵本轮未重跑|frontend-full.log、两模式Edge，详JSON|
