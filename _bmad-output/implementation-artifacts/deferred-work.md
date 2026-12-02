# 延后事项接续

## Deferred from: code review of spec-2-4-end-own-registration（2026-12-02）

- **D22-01 / medium / defer，未关闭**：沿故事2.2原独立评审编号接续，非本次新增缺陷。`backend/tests/test_git_checkout.py:49`固定写入`0006_probe.sql`，当前已有0006—0008迁移，迁移解析器要求从0001连续编号，因此未来迁移探针仍重号。原Git检出六项含临时仓库`git add/checkout-index`，本任务禁止暂存，整模块未执行；指纹一致不代表检出通过。后续须在明确授权隔离仓库暂存的任务中适配探针并执行原六项，不由本记录自动关闭。原始证据：`evidence/reviews/2.2/round-01/report.md`；本次影响核对：`evidence/reviews/2.4/round-01/report.md`。
