<script setup>
import { nextTick, onBeforeUnmount, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { auth } from '../auth.js'
import { createUsageRegistration } from '../usage-registrations.js'
import { serverUpdatedAt } from '../servers.js'
import FormField from '../components/FormField.vue'
import StatusNotice from '../components/StatusNotice.vue'

const route = useRoute()
const model = createUsageRegistration(auth)
const { state, canCreate, overdue, isOverdue } = model
watch(() => route.params.id, () => { void model.load(route.params.id) }, { flush: 'sync' })
watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.shared], () => {
  if (!state.verifying && !state.saving && auth.state.status === 'authenticated' && auth.state.permissions?.shared) void model.load(route.params.id)
}, { immediate: true, flush: 'sync' })
watch(() => state.kind, () => { if (state.kind === 'unknown') state.date = ''; state.fields = {} })
onMounted(model.startClock)
onBeforeUnmount(model.dispose)
async function save() {
  await model.save(); await nextTick()
  const field = Object.keys(state.fields)[0]
  document.getElementById(field === 'estimate_kind' ? 'estimate-at' : field || 'registration-feedback')?.focus()
}
</script>

<template>
  <RouterLink to="/servers" class="text-link">返回服务器列表</RouterLink>
  <header><p class="eyebrow">跨课题组服务器资源使用登记与协调系统</p><h1>服务器详情</h1></header>
  <section v-if="auth.state.status === 'error'" class="panel"><StatusNotice error>{{ auth.state.error }}</StatusNotice><button @click="auth.check">核对当前登录状态</button></section>
  <StatusNotice v-else-if="state.verifying || auth.state.status !== 'authenticated'">正在核实当前身份…</StatusNotice>
  <StatusNotice v-else-if="!auth.state.permissions?.shared" error>当前无权读取服务器及登记，请前往“成员资格”查看本人状态。</StatusNotice>
  <div v-else class="sensitive">
    <StatusNotice v-if="state.status === 'idle' || state.status === 'loading'">正在读取服务器目标和本人登记…</StatusNotice>
    <section v-else-if="['error', 'missing'].includes(state.status)" class="panel">
      <StatusNotice error>{{ state.error }}</StatusNotice>
      <StatusNotice v-if="state.outcome === 'unknown'" error>{{ state.feedback }}</StatusNotice>
      <button @click="model.load(route.params.id)">重试核对已保存结果</button>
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
        <div id="registration-feedback" tabindex="-1" aria-live="polite">
          <StatusNotice v-if="state.saving">正在核对并保存本人登记…</StatusNotice>
          <StatusNotice v-else-if="state.feedback" :error="['error', 'unknown'].includes(state.outcome)">{{ state.feedback }}</StatusNotice>
        </div>
        <div v-if="state.registration" class="saved-registration">
          <h3>本人已保存的未结束登记</h3>
          <p class="estimate-value">{{ state.registration.estimate_kind === 'unknown' ? '无法预计' : serverUpdatedAt(state.registration.expected_end_at) }}</p>
          <p v-if="overdue" class="registration-warning" role="status">已过预计时间，待本人更新</p>
          <p>最后更新时间：{{ serverUpdatedAt(state.registration.updated_at) }}</p>
          <p class="muted">登记编号：{{ state.registration.id }} · 版本：{{ state.registration.version }} · 当前服务器上的本人记录</p>
        </div>
        <template v-else>
          <p>本人暂无未结束登记。</p>
          <StatusNotice v-if="!state.server.enabled" error>服务器清单项已停用，不能新建登记。</StatusNotice>
          <form v-else novalidate @submit.prevent="save">
            <fieldset :disabled="state.saving || state.verifying || state.outcome === 'unknown'">
              <legend>本次使用的预计结束时间</legend>
              <div class="estimate-options" :aria-describedby="state.fields.estimate_kind ? 'estimate-kind-error' : undefined">
                <label><input id="estimate-at" v-model="state.kind" type="radio" value="at" name="estimate-kind" />具体预计结束时间</label>
                <label><input v-model="state.kind" type="radio" value="unknown" name="estimate-kind" />无法预计</label>
              </div>
              <p v-if="state.fields.estimate_kind" id="estimate-kind-error" class="field-error">{{ state.fields.estimate_kind }}</p>
              <FormField v-if="state.kind === 'at'" id="expected_end_at" v-model="state.date" type="datetime-local" label="预计结束时间（完整日期、北京时间）" hint="按北京时间填写未来日期和时间，不随浏览器所在地改变。" :error="state.fields.expected_end_at" />
              <button type="submit" :disabled="!canCreate">{{ state.saving ? '正在保存…' : '保存本人使用登记' }}</button>
            </fieldset>
          </form>
        </template>
        <button class="secondary" :disabled="state.saving || state.verifying" @click="model.load(route.params.id)">核对已保存结果</button>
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
</template>
