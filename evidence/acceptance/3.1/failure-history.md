# 3.1失败、修正与重测

1. `backend-target-01.log`：41通过1失败。新测试把active管理员重申的既有拒绝写成409，实际接口依当前资格先拒绝403，符合正式权限边界。仅修测试预期，不改产品；`backend-continuity-02.log`1通过，后续全套932及continuity-04两项通过。
2. `runtime-01/demo/edge.log`与`failure-page-*.json/png`：真实Edge进入P12后停在身份核实。原因是createAuth先清account/permissions再置checking，P12在短暂authenticated/null阶段误判失权，清busy导致页面监听重复启动核实。修为只在完整当前身份明确无head权时清权限；追加真实createAuth及页面同款同步监听反例。最终`frontend-all-02.log`540通过，build-02通过，runtime-02及runtime-03两模式各自重启通过。未把此问题归于O26-01；原O26-01根因未知仍保留。
3. `manual-preflight-01/tool-failure.md`：临时stdin入口导入scripts模块缺搜索路径，未执行Edge预检/任命。新增专用预检入口，`manual-preflight-02`通过；人工初始库及业务状态不变。

定向检查后追加了列表旧角色保护、UI交互代次保护焦点和弹窗Tab循环；最终前端全套及两模式Edge覆盖。没有删除原失败、覆写原日志或把机器预检填成人工结果。实际范围/源码版本分别见每个`*-command.json`。

4. 完整差异自检将profile参数化SQL读取从服务层归回数据层，业务语义保持；backend-final-05共90项、runtime-04两模式/重启、manual-preflight-03新副本通过，旧副本保留并停止。不是新增需求或未来故事实现。
5. 默认git diff --check把CRLF新增行报告为尾随空白；命令级core.whitespace=cr-at-eol按Windows换行核对通过，未修改配置或规则，未重写已有文档前缀。属于工具换行口径，非产品测试失败。
