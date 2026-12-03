<script setup>
import { nextTick, onBeforeUnmount, onMounted, watch } from 'vue'
import { auth } from '../auth.js'
import { createServers, serverUpdatedAt } from '../servers.js'
import { createServerCorrection } from '../server-correction.js'
import FormField from '../components/FormField.vue'
import StatusNotice from '../components/StatusNotice.vue'

const props = defineProps({ managing: { type: Boolean, default: false } })
const model = createServers(auth, undefined, { managing: () => props.managing })
const { state } = model
const correction = createServerCorrection(auth, undefined, {
  refreshList: model.loadVerified,
  onSaved: row => { state.servers = state.servers.map(server => server.id === row.id ? row : server) },
})
const edit = correction.state
watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.shared,
  auth.state.permissions?.management, props.managing], () => {
  if (!state.verifying && !state.saving && !edit.verifying && !edit.busy && auth.state.status === 'authenticated' && auth.state.account && auth.state.permissions?.shared &&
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
  model.dispose(); correction.dispose()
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
</script>

<template>
  <header><p class="eyebrow">跨课题组服务器资源使用登记与协调系统</p><h1>{{ managing ? '服务器管理' : '服务器列表' }}</h1></header>
  <section v-if="auth.state.status === 'error'" class="panel"><StatusNotice error>{{ auth.state.error }}</StatusNotice><button @click="auth.check">核对当前登录状态</button></section>
  <StatusNotice v-else-if="state.verifying || edit.verifying || auth.state.status !== 'authenticated'">正在核实当前身份…</StatusNotice>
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
          </li>
        </ul>
      </div>
    </section>
  </div>
</template>
