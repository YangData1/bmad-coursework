<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { auth } from '../auth.js'
import { createUsageRegistration, createEndRegistration, createUpdateRegistration } from '../usage-registrations.js'
import { serverUpdatedAt } from '../servers.js'
import FormField from '../components/FormField.vue'
import StatusNotice from '../components/StatusNotice.vue'

const route = useRoute()
const model = createUsageRegistration(auth)
const { state, canCreate, overdue, isOverdue } = model
const end = createEndRegistration(auth, model)
const ending = end.state
const update = createUpdateRegistration(auth, model, end)
const updating = update.state
const dialog = ref(null)
watch(() => ending.confirmation, async value => {
  await nextTick()
  if (value && !dialog.value?.open) { dialog.value?.showModal(); document.getElementById('cancel-end')?.focus() }
  else if (!value && dialog.value?.open) dialog.value.close()
})
watch(() => route.params.id, () => { void model.load(route.params.id) }, { flush: 'sync' })
watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.shared], () => {
  if (!ending.busy && !updating.busy && !state.verifying && !state.saving && auth.state.status === 'authenticated' && auth.state.permissions?.shared) void model.load(route.params.id)
}, { immediate: true, flush: 'sync' })
watch(() => state.kind, () => { if (state.kind === 'unknown') state.date = ''; state.fields = {} })
watch(() => updating.kind, () => { if (updating.kind === 'unknown') updating.date = ''; updating.fields = {} })
onMounted(model.startClock)
onBeforeUnmount(() => { update.dispose(); end.dispose(); model.dispose() })
async function cancelEnd() { dialog.value?.close(); end.cancel(); await nextTick(); document.getElementById('ask-end')?.focus() }
async function confirmEnd() { await end.confirm(); await nextTick(); document.getElementById('end-feedback')?.focus() }
async function checkEnd() { await end.checkResult(); await nextTick(); document.getElementById('end-feedback')?.focus() }
function trapEnd(event) {
  if (event.key !== 'Tab') return
  const buttons = [...dialog.value.querySelectorAll('button:not(:disabled)')]
  const first = buttons[0], last = buttons.at(-1)
  if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus() }
  else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus() }
}
async function save() {
  await model.save(); await nextTick()
  const field = Object.keys(state.fields)[0]
  document.getElementById(field === 'estimate_kind' ? 'estimate-at' : field || 'registration-feedback')?.focus()
}
async function saveUpdate() {
  await update.save(); await nextTick()
  const field = Object.keys(updating.fields)[0]
  document.getElementById(field === 'estimate_kind' ? 'update-at' : field === 'expected_end_at' ? 'update-date' : field === 'change_note' ? 'update-note' : 'update-feedback')?.focus()
}
</script>

<template>
  <RouterLink to="/servers" class="text-link">返回服务器列表</RouterLink>
  <header><p class="eyebrow">跨课题组服务器资源使用登记与协调系统</p><h1>服务器详情</h1></header>
  <section v-if="auth.state.status === 'error'" class="panel"><StatusNotice error>{{ auth.state.error }}</StatusNotice><button @click="auth.check">核对当前登录状态</button></section>
  <StatusNotice v-else-if="state.verifying || auth.state.status !== 'authenticated'">正在核实当前身份…</StatusNotice>
  <StatusNotice v-else-if="!auth.state.permissions?.shared" error>当前无权读取服务器及登记，请前往“成员资格”查看本人状态。</StatusNotice>
  <div v-else class="sensitive">
    <div id="update-feedback" tabindex="-1" aria-live="polite">
      <StatusNotice v-if="updating.busy">正在核对或保存本人计划，请勿重复提交…</StatusNotice>
      <StatusNotice v-else-if="updating.feedback" :error="updating.uncertain || updating.conflict || Object.keys(updating.fields).length > 0">{{ updating.feedback }}</StatusNotice>
      <p v-if="updating.result?.ended_at">原登记 {{ updating.result.id }} 已{{ updating.result.end_kind === 'self' ? '本人结束' : '因服务器停用管理关闭' }}，结束时间：{{ serverUpdatedAt(updating.result.ended_at) }}</p>
      <button v-if="updating.uncertain && updating.context" :disabled="updating.busy" @click="update.checkResult">按原登记编号核对更新结果</button>
      <button v-else-if="updating.conflict" :disabled="updating.busy" @click="update.refresh">刷新最新计划后手动修改</button>
    </div>
    <StatusNotice v-if="state.status === 'idle' || state.status === 'loading'">正在读取服务器目标和本人登记…</StatusNotice>
    <section v-else-if="['error', 'missing'].includes(state.status)" class="panel">
      <StatusNotice error>{{ state.error }}</StatusNotice>
      <StatusNotice v-if="state.outcome === 'unknown'" error>{{ state.feedback }}</StatusNotice>
      <button :disabled="updating.busy" @click="updating.uncertain ? update.checkResult() : update.refresh()">重试核对已保存结果</button>
      <StatusNotice v-if="ending.feedback" :error="ending.uncertain">{{ ending.feedback }}</StatusNotice>
      <button v-if="ending.context" :disabled="ending.busy" @click="checkEnd">按原登记编号核对结束结果</button>
    </section>
    <template v-else-if="state.server">
      <section class="panel server-panel">
        <h2 class="server-text">{{ state.server.name }}</h2>
        <p>清单状态：{{ state.server.enabled ? '已启用' : '已停用' }}</p>
        <p class="server-text">{{ state.server.description || '未填写识别说明' }}</p>
      </section>
      <StatusNotice>这里显示人工计划，不代表实时占用或资源空闲。请在 AutoDL 开机后立即办理登记，无须等待终端任务成功运行；实际使用情况仍须回 AutoDL 核实。</StatusNotice>
      <section class="panel server-panel">
        <h2>我的登记</h2>
        <div id="end-feedback" tabindex="-1" aria-live="polite">
          <StatusNotice v-if="ending.busy">正在核对或处理原登记，请勿重复提交…</StatusNotice>
          <StatusNotice v-else-if="ending.feedback" :error="ending.uncertain">{{ ending.feedback }}</StatusNotice>
          <p v-if="ending.result?.ended_at">原登记编号：{{ ending.result.id }} · 结束方式：{{ ending.result.end_kind === 'self' ? '本人结束' : '服务器停用管理关闭' }} · 结束时间：{{ serverUpdatedAt(ending.result.ended_at) }}</p>
          <button v-if="ending.context" class="secondary" :disabled="ending.busy || state.saving" @click="checkEnd">按原登记编号核对结束结果</button>
        </div>
        <div id="registration-feedback" tabindex="-1" aria-live="polite">
          <StatusNotice v-if="state.saving">正在核对并保存本人登记…</StatusNotice>
          <StatusNotice v-else-if="state.feedback" :error="['error', 'unknown'].includes(state.outcome)">{{ state.feedback }}</StatusNotice>
        </div>
        <div v-if="state.registration" class="saved-registration">
          <h3>本人已保存的未结束登记</h3>
          <p class="estimate-value">{{ state.registration.estimate_kind === 'unknown' ? '无法预计' : serverUpdatedAt(state.registration.expected_end_at) }}</p>
          <p v-if="overdue" class="registration-warning" role="status">已过预计时间，待本人更新</p>
          <p>最后更新时间：{{ serverUpdatedAt(state.registration.updated_at) }}</p>
          <p v-if="state.registration.change_note" class="server-text">本次说明：{{ state.registration.change_note }}</p>
          <p class="muted">登记编号：{{ state.registration.id }} · 版本：{{ state.registration.version }} · 当前服务器上的本人记录</p>
          <form v-if="updating.base?.id === state.registration.id" class="update-plan" novalidate @submit.prevent="saveUpdate">
            <fieldset :disabled="updating.busy || updating.uncertain || updating.conflict || ending.busy || ending.uncertain || !!ending.confirmation">
              <legend>更新本人计划</legend>
              <div class="estimate-options">
                <label><input id="update-at" v-model="updating.kind" type="radio" value="at" name="update-kind" />具体预计结束时间</label>
                <label><input id="update-unknown" v-model="updating.kind" type="radio" value="unknown" name="update-kind" />无法预计</label>
              </div>
              <FormField v-if="updating.kind === 'at'" id="update-date" v-model="updating.date" type="datetime-local" label="新预计结束时间（完整日期、北京时间）" hint="具体新预计须严格晚于提交时的当前北京时间。" :error="updating.fields.expected_end_at" />
              <div class="form-field">
                <label for="update-note">本次计划说明{{ update.noteRequired.value ? '（必填）' : '（选填）' }}</label>
                <textarea id="update-note" v-model="updating.note" rows="3" :aria-required="update.noteRequired.value" :aria-invalid="!!updating.fields.change_note" :aria-describedby="updating.fields.change_note ? 'update-note-hint update-note-error' : 'update-note-hint'"></textarea>
                <p id="update-note-hint" class="muted">{{ update.noteRequired.value ? '延长原具体预计或从具体时间改为无法预计，请填写非空白说明。' : '提前预计、无法预计改具体未来等未延期情形，不强制说明。' }}</p>
                <p v-if="updating.fields.change_note" id="update-note-error" class="field-error">{{ updating.fields.change_note }}</p>
              </div>
              <button id="save-update" type="submit" :disabled="!update.canUpdate.value">{{ updating.busy ? '正在保存…' : '保存本人计划更新' }}</button>
            </fieldset>
          </form>
          <button id="ask-end" class="danger-button" :disabled="!end.canEnd.value" @click="end.ask">结束本人登记</button>
        </div>
        <template v-else>
          <p>本人暂无未结束登记。</p>
          <StatusNotice v-if="!state.server.enabled" error>服务器清单项已停用，不能新建登记。</StatusNotice>
          <form v-else novalidate @submit.prevent="save">
            <fieldset :disabled="state.saving || state.verifying || state.updating || state.outcome === 'unknown' || ending.busy || ending.uncertain">
              <legend>本次使用的预计结束时间</legend>
              <div class="estimate-options" :aria-describedby="state.fields.estimate_kind ? 'estimate-kind-error' : undefined">
                <label><input id="estimate-at" v-model="state.kind" type="radio" value="at" name="estimate-kind" />具体预计结束时间</label>
                <label><input v-model="state.kind" type="radio" value="unknown" name="estimate-kind" />无法预计</label>
              </div>
              <p v-if="state.fields.estimate_kind" id="estimate-kind-error" class="field-error">{{ state.fields.estimate_kind }}</p>
              <FormField v-if="state.kind === 'at'" id="expected_end_at" v-model="state.date" type="datetime-local" label="预计结束时间（完整日期、北京时间）" hint="按北京时间填写未来日期和时间，不随浏览器所在地改变。" :error="state.fields.expected_end_at" />
              <button type="submit" :disabled="!canCreate || ending.busy || ending.uncertain">{{ state.saving ? '正在保存…' : '保存本人使用登记' }}</button>
            </fieldset>
          </form>
        </template>
        <button class="secondary" :disabled="state.saving || state.verifying || ending.busy || updating.busy" @click="update.refresh">核对已保存结果</button>
      </section>
      <section class="panel shared-plans" aria-labelledby="shared-plans-title">
        <h2 id="shared-plans-title">各成员未结束计划</h2>
        <p class="muted">联系资料来自当前已核对关联及已验证邮箱，供您自行在系统外联系；是否可用仍须回 AutoDL 核实。</p>
        <p v-if="state.plans.length === 0" role="status">暂无未结束登记</p>
        <div v-else class="table-scroll" tabindex="0" role="region" aria-label="各成员计划表，可横向滚动查看完整信息">
          <table>
            <caption class="muted">当前服务器上的人工计划，时间均为北京时间</caption>
            <thead><tr><th scope="col">AutoDL平台账号</th><th scope="col">预计与计划说明</th><th scope="col">最后更新时间</th><th scope="col">已核对课题组</th><th scope="col">当前邮箱与资格提示</th></tr></thead>
            <tbody>
              <tr v-for="plan in state.plans" :key="plan.id" :data-registration-id="plan.id">
                <td><span class="server-text">{{ plan.platform_account }}</span><span v-if="plan.account_id === auth.state.account.account_id" class="status-tag">我</span></td>
                <td><span>{{ plan.estimate_kind === 'unknown' ? '无法预计' : serverUpdatedAt(plan.expected_end_at) }}</span><p v-if="isOverdue(plan)" class="registration-warning" role="status">已过预计时间，待本人更新</p><p v-if="plan.change_note" class="server-text">{{ plan.change_note }}</p></td>
                <td>{{ serverUpdatedAt(plan.updated_at) }}</td>
                <td class="server-text">{{ plan.research_group }}</td>
                <td><span class="server-text">{{ plan.email }}</span><p v-if="plan.member_disabled" class="registration-warning">成员已停用，实际使用情况未确认</p></td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </template>
  </div>
  <dialog ref="dialog" aria-labelledby="end-title" @cancel.prevent="cancelEnd" @keydown="trapEnd">
    <h2 id="end-title">确认结束本人登记</h2>
    <template v-if="ending.confirmation">
      <p class="server-text">服务器：{{ ending.confirmation.name }}</p>
      <p class="server-text">本人系统账号：{{ ending.confirmation.login_name }} · 原登记编号：{{ ending.confirmation.id }}</p>
      <p>对应计划：{{ ending.confirmation.estimate_kind === 'unknown' ? '无法预计' : serverUpdatedAt(ending.confirmation.expected_end_at) }}</p>
      <p v-if="ending.confirmation.change_note" class="server-text">{{ ending.confirmation.change_note }}</p>
      <p>正常收尾请先在 AutoDL 关闭自己账号下与该服务器本次使用相关的实例／容器，释放本人占用，再结束人工登记。</p>
      <p>本按钮只保存登记结束，不会自动关机、停止任务、检测或证明资源已释放；其他成员可能仍在使用，不代表整台服务器空闲。</p>
      <p>原记录不能恢复。仍需使用时，须在资格有效、服务器启用且没有本人未结束登记时新建登记。</p>
      <div class="dialog-actions"><button id="cancel-end" class="secondary" @click="cancelEnd">取消</button><button id="confirm-end" class="danger-button" @click="confirmEnd">确认结束本人登记</button></div>
    </template>
  </dialog>
</template>
