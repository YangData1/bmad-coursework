import { test } from 'node:test'
import assert from 'node:assert/strict'
import { serverUpdatedAt } from '../src/servers.js'

for (const [iso, ms, local] of [
  ['1970-01-01T00:00:00.000Z', 0, '1970/01/01 08:00:00.000（北京时间）'],
  ['1970-01-01T00:00:00.001Z', 1, '1970/01/01 08:00:00.001（北京时间）'],
  ['2026-11-29T15:59:59.999Z', 1795967999999, '2026/11/29 23:59:59.999（北京时间）'],
  ['2026-11-29T16:00:00.001Z', 1795968000001, '2026/11/30 00:00:00.001（北京时间）'],
  ['2026-11-29T23:59:59.999Z', 1795996799999, '2026/11/30 07:59:59.999（北京时间）'],
  ['2026-11-30T00:00:00.001Z', 1795996800001, '2026/11/30 08:00:00.001（北京时间）'],
]) test(`Y21-F03：ISO瞬间${iso}只做一次北京时间显示并保留毫秒`, () => {
  assert.equal(Date.parse(iso), ms)
  assert.equal(new Date(iso).toISOString(), iso)
  assert.equal(serverUpdatedAt(iso), local)
})
