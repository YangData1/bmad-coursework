<script setup>
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { auth } from '../auth.js'
import { createAdministration } from '../administration.js'
import { createActionFocus } from '../action-focus.js'
import { reportHeadTransfer, clearHeadTransferResult, beginHeadTransferFocus, headTransferResult } from '../head-transfer-result.js'
import StatusNotice from '../components/StatusNotice.vue'
clearHeadTransferResult()
const model = createAdministration(auth, undefined, reportHeadTransfer), { state } = model
const dialog = ref(null)
const roles = { member: '普通成员', admin: '普通管理员', head: '主管理员' }
const memberships = { active: '有效成员', none: '尚未获资格', revoked: '资格已撤销' }
const canFocus = () => auth.state.status === 'authenticated' && auth.state.permissions?.head
const focus = createActionFocus({ document, window, afterRender: nextTick, allowed: canFocus,
  captureContext: model.captureOperation })
const feedback = () => document.getElementById('administration-feedback')
const choose = id => focus.run(() => model.select(id), feedback)
let preparingRefresh = false
async function prepareRefresh() {
  preparingRefresh = true
  try { return auth.state.account || await auth.check() }
  finally { preparingRefresh = false }
}
const refresh = () => focus.run(model.refresh, feedback, { prepare: prepareRefresh })
const cancel = () => {
  const kind = state.confirmation?.kind
  return focus.run(model.cancel, () => document.getElementById(kind === 'transfer' ? 'ask-transfer' : kind === 'demote' ? 'ask-demotion' : 'ask-appointment') || feedback())
}
const confirm = () => {
  const ticket = state.confirmation?.kind === 'transfer' ? beginHeadTransferFocus(document, window, auth.state.account.account_id) : null
  return focus.run(model.confirm, feedback).finally(() => {
    if (!headTransferResult.message || (auth.state.status === 'authenticated' && auth.state.permissions?.head)) ticket?.cancel()
  })
}
function trap(event) {
  if (event.key !== 'Tab') return
  const controls = [...dialog.value.querySelectorAll('button:not(:disabled)')]
  const first = controls[0], last = controls.at(-1)
  if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus() }
  else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus() }
}
watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.head], () => {
  if (canFocus() && !preparingRefresh && !state.busy && !state.verifying) void model.load()
}, { immediate: true, flush: 'sync' })
watch(() => state.confirmation, async value => {
  await nextTick()
  if (value && value === state.confirmation && canFocus() && !dialog.value?.open) { dialog.value?.showModal(); document.getElementById('cancel-appointment')?.focus() }
  else if (!state.confirmation && dialog.value?.open) dialog.value.close()
})
onBeforeUnmount(() => { focus.dispose(); model.dispose() })
</script>

<template>
  <header><p class="eyebrow">跨课题组服务器资源使用登记与协调系统</p><h1>角色与交接</h1></header>
  <section class="panel">
    <template v-if="auth.state.status === 'error'"><StatusNotice error>未能核实当前身份，请重试核对。</StatusNotice><button @click="refresh">核对当前身份和原账号状态</button></template>
    <StatusNotice v-else-if="auth.state.status !== 'authenticated'">正在核实当前身份…</StatusNotice>
    <template v-else-if="auth.state.permissions?.head">
      <div class="sensitive">
        <h2>任命、降级与主管理员交接</h2><p>选择有效成员任命或降级；向另一现有有效管理员移交唯一职责。当前主管理员不能直接降级。</p>
        <button id="refresh-administration" class="secondary" @click="refresh">核对当前成员和原账号状态</button>
        <p v-if="state.busy">正在核对或处理；长时间未返回时可用上方按钮核对当前身份和原账号，不会重发任免或交接。</p>
        <div id="administration-feedback" tabindex="-1" aria-live="polite"><StatusNotice v-if="state.message" :error="state.feedback === 'error' || state.feedback === 'unknown'">{{ state.message }}</StatusNotice></div>
        <StatusNotice v-if="state.status === 'loading'">正在读取当前资格、角色与归属…</StatusNotice>
        <p v-else-if="state.status === 'ready' && !state.members.length">暂无可查看的有效或已撤销资格成员。</p>
        <div v-if="state.members.length" class="table-scroll" tabindex="0" aria-label="角色管理成员列表">
          <table><thead><tr><th>系统账号与已核对平台关联</th><th>资格与角色</th><th>选择</th></tr></thead><tbody>
            <tr v-for="row in state.members" :key="row.account_id" :aria-selected="row.account_id === state.targetId">
              <td>{{ row.login_name }}（ID {{ row.account_id }}）<span v-if="row.verified_profile" class="table-detail">{{ row.verified_profile.platform_account }} · {{ row.verified_profile.research_group }}</span></td>
              <td>{{ memberships[row.membership_status] }} · {{ roles[row.role] }}</td>
              <td><button class="secondary" :aria-label="`选择角色目标：${row.login_name}`" @click="choose(row.account_id)">选择成员</button></td>
            </tr>
          </tbody></table>
        </div>
        <template v-if="state.target">
          <h2>当前所选成员</h2><dl class="identity">
            <dt>原系统账号</dt><dd data-administration="target">{{ state.target.login_name }}（ID {{ state.target.account_id }}）</dd>
            <dt>当前资格与角色</dt><dd>{{ memberships[state.target.membership_status] }} · {{ roles[state.target.role] }}</dd>
            <template v-if="state.target.verified_profile"><dt>已核对平台账号</dt><dd>{{ state.target.verified_profile.platform_account }}</dd><dt>课题组</dt><dd>{{ state.target.verified_profile.research_group }}</dd></template>
          </dl>
          <button v-if="model.appointable()" id="ask-appointment" :disabled="state.busy" @click="model.ask()">任命为普通管理员</button>
          <template v-else-if="model.demotable()">
            <div class="dialog-actions"><button id="ask-demotion" class="danger-button" :disabled="state.busy" @click="model.ask('demote')">降级为普通成员</button>
            <button v-if="model.transferable()" id="ask-transfer" :disabled="state.busy" @click="model.ask('transfer')">移交唯一主管理员职责</button></div>
          </template>
          <p v-else>目标当前不适用任命或降级。需要时请核对当前状态后重新选择。</p>
        </template>
      </div>
      <dialog ref="dialog" aria-labelledby="appointment-title" @cancel.prevent="cancel" @keydown="trap">
        <h2 id="appointment-title">{{ state.confirmation?.kind === 'transfer' ? '确认移交唯一主管理员职责' : state.confirmation?.kind === 'demote' ? '确认降级普通管理员' : '确认任命普通管理员' }}</h2>
        <template v-if="state.confirmation?.kind === 'transfer'">
          <p>当前主管理员：<strong>{{ state.confirmation.actor.login_name }}（ID {{ state.confirmation.actor.account_id }}）</strong></p>
          <p>已核对平台账号：{{ state.confirmation.actor.verified_profile?.platform_account }} · {{ state.confirmation.actor.verified_profile?.research_group }}</p>
          <p><strong>当前主管理员 → 普通管理员</strong>，仍为有效成员。</p>
        </template>
        <p>原系统账号：<strong>{{ state.confirmation?.target.login_name }}（ID {{ state.confirmation?.target.account_id }}）</strong></p>
        <p>已核对平台账号：{{ state.confirmation?.target.verified_profile?.platform_account }}</p>
        <p>课题组：{{ state.confirmation?.target.verified_profile?.research_group }}</p>
        <p><strong>{{ state.confirmation?.kind === 'transfer' ? '接班人为现有有效管理员：普通管理员 → 唯一主管理员' : state.confirmation?.kind === 'demote' ? '普通管理员 → 普通成员' : '普通成员 → 普通管理员' }}</strong></p>
        <p v-if="state.confirmation?.kind === 'demote'">立即收回管理权限，保留成员资格、原登录、资料、密码、邮箱和本人登记；经提醒可免重输密码继续普通成员功能。这不是撤销成员资格，不会结束登记，唯一主管理员保持。</p>
        <p v-else-if="state.confirmation?.kind === 'transfer'">成功后接班人唯一在任，双方原账号、登录、成员资格、资料、密码、邮箱和本人登记保留。你仍可办理成员及服务器管理，但不能单方撤回；只有新主管理员可核对后再次移交。不需要重新登录。</p>
        <p v-else>可分担成员及服务器管理，保留普通成员和本人登记能力；不取得任免管理员或交接主管理员的权限。原账号、资料、密码、邮箱和登记保持，唯一主管理员不变。</p>
        <div class="dialog-actions"><button id="cancel-appointment" class="secondary" @click="cancel">取消</button><button id="confirm-appointment" @click="confirm">{{ state.confirmation?.kind === 'transfer' ? '确认交接' : state.confirmation?.kind === 'demote' ? '确认降级' : '确认任命' }}</button></div>
      </dialog>
    </template>
    <StatusNotice v-else error>当前只有主管理员可以读取和办理角色管理。请从本人或许可管理入口继续。</StatusNotice>
    <RouterLink to="/management" class="text-link">返回管理</RouterLink>
  </section>
</template>
