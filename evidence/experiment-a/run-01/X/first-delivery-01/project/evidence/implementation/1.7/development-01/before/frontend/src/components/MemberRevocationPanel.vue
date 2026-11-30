<script setup>
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { auth } from '../auth.js'
import { createRevocation } from '../membership-revocation.js'
import StatusNotice from './StatusNotice.vue'
const model = createRevocation(auth)
const { state } = model
const dialog = ref(null)
const memberships = { active: '有效成员', revoked: '成员资格已撤销', none: '尚未获得成员资格' }
const roles = { member: '普通成员', admin: '管理员', head: '主管理员' }
watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.management], () => {
  if (auth.state.status === 'authenticated' && auth.state.permissions?.management && !state.busy) void model.load()
}, { immediate: true, flush: 'sync' })
watch(() => state.confirmation, async value => {
  await nextTick()
  if (value && !dialog.value?.open) { dialog.value?.showModal(); document.getElementById('cancel-revocation')?.focus() }
  else if (!value && dialog.value?.open) dialog.value.close()
})
async function focusFeedback() { await nextTick(); document.getElementById('revocation-feedback')?.focus() }
async function choose(id) { await model.select(id); await nextTick(); document.getElementById('member-target')?.focus() }
async function cancel() { dialog.value?.close(); model.cancel(); await nextTick(); document.getElementById('ask-revocation')?.focus() }
async function confirm() { await model.confirm(); await focusFeedback() }
function trap(event) {
  if (event.key !== 'Tab') return
  const controls = [...dialog.value.querySelectorAll('button:not(:disabled)')]
  const first = controls[0], last = controls.at(-1)
  if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus() }
  else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus() }
}
onBeforeUnmount(model.dispose)
</script>

<template>
  <section v-if="auth.state.status === 'authenticated' && auth.state.permissions?.management" class="panel revocation-panel sensitive">
    <h2>成员资格维护</h2>
    <p>正常离组建议本人先结束登记；未收尾或无法联系仍可撤销。这里仅收回本系统权限，不控制 AutoDL 或停止真实任务。</p>
    <button class="secondary" :disabled="state.busy" @click="model.refresh">核对当前成员列表和目标资格</button>
    <StatusNotice v-if="state.listStatus === 'loading'">正在读取当前成员…</StatusNotice>
    <StatusNotice v-else-if="state.listStatus === 'error'" error>{{ state.listError }}</StatusNotice>
    <p v-else-if="state.listStatus === 'ready' && !state.members.length">暂无有效或已撤销资格的成员。</p>
    <div v-else-if="state.listStatus === 'ready'" class="table-scroll" tabindex="0" aria-label="当前成员列表">
      <table><thead><tr><th>系统账号与已核对资料</th><th>当前资格与角色</th><th>处理</th></tr></thead><tbody>
        <tr v-for="row in state.members" :key="row.account_id" :aria-selected="state.selected === row.account_id">
          <td><strong>{{ row.login_name }}</strong><span v-if="row.verified_profile" class="table-detail">已核对平台账号：{{ row.verified_profile.platform_account }}</span></td>
          <td>{{ memberships[row.membership_status] }} · {{ roles[row.role] }}</td>
          <td><button class="secondary" :disabled="state.busy" :aria-label="`选择成员：${row.login_name}`" @click="choose(row.account_id)">选择成员</button></td>
        </tr>
      </tbody></table>
    </div>
    <h2 id="member-target" tabindex="-1">{{ state.selected === null ? '选择成员后在此处理' : '当前所选成员' }}</h2>
    <div id="revocation-feedback" tabindex="-1" aria-live="polite"><StatusNotice v-if="state.error" error>{{ state.error }}</StatusNotice><StatusNotice v-if="state.notice">{{ state.notice }}</StatusNotice></div>
    <StatusNotice v-if="state.busy">正在核对或处理所选成员，请勿重复提交…</StatusNotice>
    <StatusNotice v-else-if="state.status === 'loading'">正在读取目标当前资格…</StatusNotice>
    <button v-if="state.status === 'error' || state.uncertain" :disabled="state.busy" @click="model.refresh">核对目标当前资格</button>
    <template v-if="state.target">
      <dl class="identity">
        <dt>系统账号</dt><dd data-member="login">{{ state.target.login_name }}（ID {{ state.target.account_id }}）</dd>
        <dt>已验证邮箱</dt><dd>{{ state.target.email }}</dd>
        <dt>当前资格和角色</dt><dd data-member="status">{{ memberships[state.target.membership_status] }} · {{ roles[state.target.role] }}</dd>
        <template v-if="state.target.verified_profile"><dt>已核对平台账号</dt><dd>{{ state.target.verified_profile.platform_account }}</dd><dt>已核对课题组</dt><dd>{{ state.target.verified_profile.research_group }}</dd></template>
      </dl>
      <button v-if="model.revocable(state.target)" id="ask-revocation" class="danger-button" :disabled="state.busy || state.uncertain" @click="model.ask">撤销普通成员资格</button>
      <p v-else-if="state.target.role !== 'member'">管理人员须先按角色规则处理，不能在成员资格维护中直接撤销。</p>
      <p v-else>此账号当前不可撤销有效资格。误撤销需由本人使用原账号重新申请，再由管理员核对审核。</p>
    </template>
    <dialog ref="dialog" aria-labelledby="revoke-title" @cancel.prevent="cancel" @keydown="trap">
      <h2 id="revoke-title">确认撤销普通成员资格</h2>
      <p>目标系统账号：<strong data-member="confirmation">{{ state.confirmation?.login_name }}</strong></p>
      <p>收回共享查看及登记操作权限；原账号、已核对资料、邮箱和遗留记录保留，不自动结束登记，不表示真实任务已经停止。未收尾不阻止撤销。</p>
      <p>误撤销后由本人用原账号重新申请并重新审核，获批前不恢复权限。</p>
      <div class="dialog-actions"><button id="cancel-revocation" class="secondary" @click="cancel">取消</button><button id="confirm-revocation" class="danger-button" @click="confirm">确认撤销资格</button></div>
    </dialog>
  </section>
</template>
