<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { auth } from '../auth.js'
import { createServers, serverUpdatedAt } from '../servers.js'
import { createServerCorrection } from '../server-correction.js'
import { createServerDisabling } from '../server-disabling.js'
import { createServerEnabling } from '../server-enabling.js'
import FormField from '../components/FormField.vue'
import StatusNotice from '../components/StatusNotice.vue'

const props = defineProps({ managing: { type: Boolean, default: false } })
const model = createServers(auth, undefined, { managing: () => props.managing })
const { state } = model
const correction = createServerCorrection(auth, undefined, {
  refreshList: model.loadVerified,
  onSaved: updateListedServer,
  latestServer: model.latestServer,
})
const edit = correction.state
const disabling = createServerDisabling(auth, undefined, {
  refreshList: model.loadVerified,
  onSaved: updateListedServer,
  latestServer: model.latestServer,
})
const disabled = disabling.state
const enabling = createServerEnabling(auth, undefined, {
  refreshList: model.loadVerified, onSaved: updateListedServer, latestServer: model.latestServer,
})
const enabled = enabling.state
const enableDialog = ref(null)
const disableDialog = ref(null)
function updateListedServer(row) {
  const current = model.observeServer(row)
  correction.observeServer(current); disabling.observeServer(current); enabling.observeServer(current)
}
watch(() => enabled.confirmation, async value => {
  await nextTick()
  if (value && enabled.confirmation === value && !enableDialog.value?.open) {
    enableDialog.value?.showModal(); document.getElementById('cancel-enable')?.focus()
  } else if (!enabled.confirmation && enableDialog.value?.open) enableDialog.value.close()
})
watch(() => disabled.confirmation, async value => {
  await nextTick()
  if (value && disabled.confirmation === value && !disableDialog.value?.open) {
    disableDialog.value?.showModal(); document.getElementById('cancel-disable')?.focus()
  } else if (!disabled.confirmation && disableDialog.value?.open) disableDialog.value.close()
})
watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.shared,
  auth.state.permissions?.management, props.managing], () => {
  if (!state.verifying && !state.saving && !edit.verifying && !edit.busy && !disabled.verifying && !disabled.busy && !enabled.verifying && !enabled.busy && auth.state.status === 'authenticated' && auth.state.account && auth.state.permissions?.shared &&
    (!props.managing || auth.state.permissions?.management)) void model.load()
}, { immediate: true, flush: 'sync' })
let focusActivity = 0
const focusEvents = ['keydown', 'pointerdown', 'input', 'focusin']
function noteFocusActivity() { ++focusActivity }
onMounted(() => {
  for (const event of focusEvents) document.addEventListener(event, noteFocusActivity, true)
})
onBeforeUnmount(() => {
  for (const event of focusEvents) document.removeEventListener(event, noteFocusActivity, true)
  model.dispose(); correction.dispose(); disabling.dispose(); enabling.dispose()
})
async function save() {
  await model.save(); await nextTick()
  document.getElementById(Object.keys(state.fields)[0] || 'server-save-feedback')?.focus()
}
async function saveCorrection() {
  if (edit.busy || edit.needsRefresh || !edit.saved) return
  await completeCorrection(() => correction.save(), () =>
    document.getElementById(Object.keys(edit.fields)[0]) || document.getElementById('correction-feedback'))
}
async function selectCorrection(id) {
  await completeCorrection(() => correction.select(id), selected =>
    selected ? document.getElementById('correction-name') : null)
}
async function completeCorrection(action, destination) {
  const activity = focusActivity
  const pending = action()
  // action同步建立操作代次，再捕获归属；不能仅比目标ID（切走再返回仍是旧操作）。
  const ownsOperation = correction.captureOperation()
  const result = await pending
  await nextTick()
  if (ownsOperation() && activity === focusActivity) destination(result)?.focus()
}
async function completeDisabling(action, destination) {
  const activity = focusActivity, pending = action(), ownsOperation = disabling.captureOperation()
  const result = await pending
  await nextTick()
  if (ownsOperation() && activity === focusActivity) destination(result)?.focus()
}
async function selectDisabling(id) {
  await completeDisabling(() => disabling.select(id), () => document.getElementById('disable-feedback'))
}
async function cancelDisabling() {
  const id = disabled.targetId
  disabling.cancel(); await nextTick()
  if (disabled.targetId === id && auth.state.permissions?.management) document.getElementById('ask-disable')?.focus()
}
async function confirmDisabling() {
  const confirmation = disabled.confirmation
  disableDialog.value?.close(); await nextTick()
  if (!confirmation || disabled.confirmation !== confirmation) return
  await completeDisabling(() => disabling.confirm(), () => document.getElementById('disable-feedback'))
}
function trapDisable(event) {
  if (event.key !== 'Tab') return
  const buttons = [...disableDialog.value.querySelectorAll('button:not(:disabled)')]
  if (event.shiftKey && document.activeElement === buttons[0]) { event.preventDefault(); buttons.at(-1)?.focus() }
  else if (!event.shiftKey && document.activeElement === buttons.at(-1)) { event.preventDefault(); buttons[0]?.focus() }
}
async function completeEnabling(action, destination) {
  const activity = focusActivity, pending = action(), ownsOperation = enabling.captureOperation()
  const result = await pending
  await nextTick()
  if (ownsOperation() && activity === focusActivity) destination(result)?.focus()
}
async function selectEnabling(id) {
  await completeEnabling(() => enabling.select(id), () => document.getElementById('enable-feedback'))
}
async function cancelEnabling() {
  const id = enabled.targetId
  enabling.cancel(); await nextTick()
  if (enabled.targetId === id && auth.state.permissions?.management) document.getElementById('ask-enable')?.focus()
}
async function confirmEnabling() {
  const confirmation = enabled.confirmation
  enableDialog.value?.close(); await nextTick()
  if (!confirmation || enabled.confirmation !== confirmation) return
  await completeEnabling(() => enabling.confirm(), () => document.getElementById('enable-feedback'))
}
function trapEnable(event) {
  if (event.key !== 'Tab') return
  const buttons = [...enableDialog.value.querySelectorAll('button:not(:disabled)')]
  if (event.shiftKey && document.activeElement === buttons[0]) { event.preventDefault(); buttons.at(-1)?.focus() }
  else if (!event.shiftKey && document.activeElement === buttons.at(-1)) { event.preventDefault(); buttons[0]?.focus() }
}
</script>

<template>
  <header><p class="eyebrow">跨课题组服务器资源使用登记与协调系统</p><h1>{{ managing ? '服务器管理' : '服务器列表' }}</h1></header>
  <section v-if="auth.state.status === 'error'" class="panel"><StatusNotice error>{{ auth.state.error }}</StatusNotice><button @click="auth.check">核对当前登录状态</button></section>
  <StatusNotice v-else-if="state.verifying || edit.verifying || disabled.verifying || enabled.verifying || auth.state.status !== 'authenticated'">正在核实当前身份…</StatusNotice>
  <StatusNotice v-else-if="!auth.state.permissions?.shared || (managing && !auth.state.permissions?.management)" error>当前无权访问此清单页面，请前往“成员资格”查看本人状态。</StatusNotice>
  <div v-else class="sensitive">
    <section v-if="managing" class="panel server-panel">
      <h2>新增服务器</h2>
      <p>填写原平台上显示的完整名称，可附识别说明，供有效成员核对同一项服务器。</p>
      <form novalidate @submit.prevent="save">
        <fieldset :disabled="state.saving">
          <FormField id="name" v-model="state.name" label="原平台完整名称（必填）" autocomplete="off" :error="state.fields.name" hint="去掉首尾空白后精确判重，保留内部空格和大小写。" />
          <div class="form-field">
            <label for="description">识别说明（可选）</label>
            <textarea id="description" v-model="state.description" rows="3" :aria-invalid="!!state.fields.description" :aria-describedby="state.fields.description ? 'description-error' : undefined"></textarea>
            <p v-if="state.fields.description" id="description-error" class="field-error">{{ state.fields.description }}</p>
          </div>
          <button type="submit">{{ state.saving ? '正在保存…' : '保存服务器' }}</button>
        </fieldset>
      </form>
      <div id="server-save-feedback" tabindex="-1" aria-live="polite">
        <StatusNotice v-if="state.saveStatus === 'saving'">正在保存服务器清单…</StatusNotice>
        <StatusNotice v-else-if="state.saveMessage" :error="state.saveStatus !== 'saved'">{{ state.saveMessage }}</StatusNotice>
      </div>
      <RouterLink to="/servers" class="text-link">查看成员服务器列表</RouterLink>
      <RouterLink to="/management" class="text-link server-back">返回管理</RouterLink>
    </section>
    <section v-if="managing" class="panel server-panel" aria-labelledby="correction-heading" :aria-busy="edit.busy">
      <h2 id="correction-heading">修正原服务器资料</h2>
      <p v-if="edit.targetId == null">请在下方已登记清单中选择“修正此服务器”，在本页核对原对象后修改。</p>
      <template v-else>
        <p>当前原服务器 ID：{{ edit.targetId }}</p>
        <StatusNotice v-if="edit.status === 'loading'">正在读取原服务器资料…</StatusNotice>
        <div v-if="edit.saved" class="server-text">
          <h3>当前已保存：{{ edit.saved.name }}</h3>
          <p>{{ edit.saved.description || '未填写识别说明' }}</p>
          <p>清单状态：{{ edit.saved.enabled ? '已启用' : '已停用' }} · 版本：{{ edit.saved.version }} · 更新时间：{{ serverUpdatedAt(edit.saved.updated_at) }}</p>
        </div>
        <p>这里只修正本系统清单资料，保留原ID和全部登记；实际资源信息请在原平台核对。</p>
        <button class="secondary" :disabled="edit.busy" @click="correction.load">{{ edit.busy ? '正在处理…' : '重新读取原服务器 / 核对已保存结果' }}</button>
        <form v-if="edit.saved" novalidate @submit.prevent="saveCorrection">
          <fieldset :disabled="edit.busy || edit.needsRefresh">
            <FormField id="correction-name" v-model="edit.name" label="修正后的完整名称（必填）" autocomplete="off" :error="edit.fields['correction-name']" hint="去掉首尾空白后精确判重，保留内部空格和大小写。" />
            <div class="form-field">
              <label for="correction-description">修正后的识别说明（可选）</label>
              <textarea id="correction-description" v-model="edit.description" rows="3" :aria-invalid="!!edit.fields['correction-description']" :aria-describedby="edit.fields['correction-description'] ? 'correction-description-error' : undefined"></textarea>
              <p v-if="edit.fields['correction-description']" id="correction-description-error" class="field-error">{{ edit.fields['correction-description'] }}</p>
            </div>
            <button type="submit">{{ edit.busy ? '正在保存修正…' : '保存原服务器修正' }}</button>
          </fieldset>
        </form>
        <div id="correction-feedback" tabindex="-1" aria-live="polite">
          <StatusNotice v-if="edit.feedback === 'saving'">正在保存原服务器修正…</StatusNotice>
          <StatusNotice v-else-if="edit.message" :error="!['saved', 'checked'].includes(edit.feedback)">{{ edit.message }}</StatusNotice>
          <StatusNotice v-else-if="edit.needsRefresh && !edit.busy">原目标待核对，请重新读取原服务器后手动修改。</StatusNotice>
        </div>
      </template>
    </section>
    <section v-if="managing" class="panel server-panel" :aria-busy="disabled.busy" aria-labelledby="disable-heading">
      <h2 id="disable-heading">停用原服务器清单项</h2>
      <p v-if="disabled.targetId == null">请在下方选择目标，在本页核对完整名称、当前状态及影响后确认停用。</p>
      <template v-else>
        <p>当前原服务器 ID：{{ disabled.targetId }}</p>
        <div v-if="disabled.saved" class="server-text">
          <h3>{{ disabled.saved.name }}</h3><p>{{ disabled.saved.description || '未填写识别说明' }}</p>
          <p>清单状态：{{ disabled.saved.enabled ? '已启用' : '已停用' }} · 版本：{{ disabled.saved.version }} · 当前未结束登记：{{ disabled.openCount }} 条</p>
        </div>
        <p>本系统仅维护清单和人工登记。实际服务器停用由管理员在 AutoDL 处理，本操作不关闭真实服务器、实例或容器，也不证明资源已释放。</p>
        <button class="secondary" :disabled="disabled.busy" @click="disabling.load">按原服务器核对当前已保存结果</button>
        <button id="ask-disable" class="danger-button" :disabled="disabled.busy || disabled.needsCheck || !disabled.saved?.enabled" @click="disabling.ask">停用已核对的服务器</button>
        <div id="disable-feedback" tabindex="-1" aria-live="polite">
          <StatusNotice v-if="disabled.busy">正在核对或处理原服务器，请勿重复提交…</StatusNotice>
          <StatusNotice v-else-if="disabled.message" :error="['error', 'unknown'].includes(disabled.feedback)">{{ disabled.message }}</StatusNotice>
        </div>
      </template>
    </section>
    <section v-if="managing" class="panel server-panel" :aria-busy="enabled.busy" aria-labelledby="enable-heading">
      <h2 id="enable-heading">重新启用原服务器清单项</h2>
      <p v-if="enabled.targetId == null">请在下方选择原停用服务器，核对原ID、完整名称及当前状态。</p>
      <template v-else>
        <p>当前原服务器 ID：{{ enabled.targetId }}</p>
        <div v-if="enabled.saved" class="server-text">
          <h3>{{ enabled.saved.name }}</h3><p>{{ enabled.saved.description || '未填写识别说明' }}</p>
          <p>清单状态：{{ enabled.saved.enabled ? '已启用' : '已停用' }} · 版本：{{ enabled.saved.version }} · 更新时间：{{ serverUpdatedAt(enabled.saved.updated_at) }}</p>
        </div>
        <p>请先由管理员在 AutoDL 核实原服务器可重新提供使用。本操作只启用原清单项，允许符合资格者需要时新登记；旧结束及管理关闭登记不恢复，真实实验由本人另行处理。</p>
        <button class="secondary" :disabled="enabled.busy" @click="enabling.load">按原服务器核对启用的当前结果</button>
        <button id="ask-enable" :disabled="enabled.busy || enabled.needsCheck || !enabled.saved || enabled.saved.enabled" @click="enabling.ask">重新启用已核对的原服务器</button>
        <div id="enable-feedback" tabindex="-1" aria-live="polite">
          <StatusNotice v-if="enabled.busy">正在核对或处理原服务器，请勿重复提交…</StatusNotice>
          <StatusNotice v-else-if="enabled.message" :error="['error', 'unknown'].includes(enabled.feedback)">{{ enabled.message }}</StatusNotice>
        </div>
      </template>
    </section>
    <section class="panel server-panel" :aria-busy="state.listStatus === 'loading'">
      <h2>已登记服务器</h2>
      <p class="muted">这里只登记清单，实际使用情况请另行核实。</p>
      <button class="secondary" :disabled="state.verifying || state.saving || state.listStatus === 'loading'" @click="model.load">{{ state.listStatus === 'loading' ? '正在读取…' : '刷新清单' }}</button>
      <div aria-live="polite">
        <StatusNotice v-if="state.listStatus === 'loading'">正在读取服务器清单…</StatusNotice>
        <StatusNotice v-else-if="state.listStatus === 'idle'">清单待核对，请点击“刷新清单”重新读取。</StatusNotice>
        <template v-else-if="state.listStatus === 'error'"><StatusNotice error>{{ state.listError }}</StatusNotice><button class="secondary" @click="model.load">重试读取</button></template>
        <StatusNotice v-else-if="state.listStatus === 'empty'">服务器清单为空，尚未登记服务器。</StatusNotice>
        <ul v-else class="server-list">
          <li v-for="server in state.servers" :key="server.id">
            <h3 class="server-text"><RouterLink :to="`/servers/${server.id}`">{{ server.name }}</RouterLink></h3>
            <p class="server-text">{{ server.description || '未填写识别说明' }}</p>
            <p>清单状态：{{ server.enabled ? '已启用' : '已停用' }}（本系统清单状态，不代表实际开机、空闲或可用 GPU）</p>
            <p class="muted">版本：{{ server.version }} · 更新时间：{{ serverUpdatedAt(server.updated_at) }}</p>
            <button v-if="managing" class="secondary" :data-correct-server="server.id" @click="selectCorrection(server.id)">修正此服务器</button>
            <button v-if="managing" class="secondary" :data-disable-server="server.id" @click="selectDisabling(server.id)">核对停用此服务器</button>
            <button v-if="managing" class="secondary" :data-enable-server="server.id" @click="selectEnabling(server.id)">核对重新启用此服务器</button>
          </li>
        </ul>
      </div>
    </section>
  </div>
  <dialog ref="disableDialog" aria-labelledby="disable-title" @cancel.prevent="cancelDisabling" @keydown="trapDisable">
    <template v-if="disabled.confirmation && auth.state.status === 'authenticated' && auth.state.permissions?.management && !disabled.verifying">
      <h2 id="disable-title">确认停用服务器清单项</h2>
      <p class="server-text">{{ disabled.confirmation.name }}</p>
      <p>该台不再提供使用，禁止新登记和更新计划；以“服务器停用”为原因关闭该台当时全部未结束登记，包括成员资格已撤销者的遗留登记。</p>
      <p>已本人结束的登记及其他服务器不改。本操作仅处理清单和人工登记；实际停用由管理员在 AutoDL 处理，不表示真实任务已停止或资源已释放。</p>
      <div class="dialog-actions"><button id="cancel-disable" class="secondary" @click="cancelDisabling">取消</button><button id="confirm-disable" class="danger-button" @click="confirmDisabling">确认停用并管理关闭</button></div>
    </template>
  </dialog>
  <dialog ref="enableDialog" aria-labelledby="enable-title" @cancel.prevent="cancelEnabling" @keydown="trapEnable">
    <template v-if="enabled.confirmation && auth.state.status === 'authenticated' && auth.state.permissions?.management && !enabled.verifying">
      <h2 id="enable-title">确认重新启用原服务器清单项</h2>
      <p class="server-text">{{ enabled.confirmation.name }}</p>
      <p>原服务器 ID：{{ enabled.confirmation.id }} · 已核对管理版本：{{ enabled.confirmation.version }}</p>
      <p>请先由管理员在 AutoDL 核实原服务器可重新提供使用。只启用原清单项，允许符合资格的成员需要时新登记。</p>
      <p>旧结束及管理关闭登记不恢复，不恢复成员资格或角色。本系统不控制 AutoDL、不启动或恢复真实实验，也不证明资源空闲；真实实验需本人另行处理。</p>
      <div class="dialog-actions"><button id="cancel-enable" class="secondary" @click="cancelEnabling">取消</button><button id="confirm-enable" @click="confirmEnabling">确认重新启用原服务器</button></div>
    </template>
  </dialog>
</template>
