<script setup>
import { nextTick, onBeforeUnmount, watch } from 'vue'
import { auth } from '../auth.js'
import { createReview } from '../membership-review.js'
import StatusNotice from '../components/StatusNotice.vue'
import MemberRevocationPanel from '../components/MemberRevocationPanel.vue'
import MemberProfilePanel from '../components/MemberProfilePanel.vue'
const model = createReview(auth)
const { state } = model
const labels = { pending: '待审核', approved: '通过', rejected: '未通过' }
const memberships = { none: '尚未获得成员资格', active: '有效成员', revoked: '成员资格已撤销' }
const time = value => new Intl.DateTimeFormat('zh-CN', { timeZone: 'Asia/Shanghai', dateStyle: 'medium', timeStyle: 'medium' }).format(new Date(value))
watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.management], () => {
  if (auth.state.status === 'authenticated' && auth.state.permissions?.management) { if (!state.busy) void model.load() }
  else model.conceal()
}, { immediate: true, flush: 'sync' })
onBeforeUnmount(model.dispose)
async function choose(id) {
  if (await model.select(id)) { await nextTick(); document.getElementById('review-target')?.focus() }
}
async function submit() {
  await model.submit(); await nextTick()
  document.getElementById(Object.keys(state.fields)[0] || 'review-feedback')?.focus()
}
</script>

<template>
  <header><p class="eyebrow">跨课题组服务器资源使用登记与协调系统</p><RouterLink to="/management" class="text-link">返回管理</RouterLink><h1>成员管理</h1></header>
  <section v-if="auth.state.status === 'error'" class="panel"><StatusNotice error>{{ auth.state.error }}</StatusNotice><button @click="model.retry">核对当前登录状态</button></section>
  <StatusNotice v-else-if="auth.state.status !== 'authenticated'">正在核实当前身份…</StatusNotice>
  <StatusNotice v-else-if="!auth.state.permissions?.management" error>当前无成员管理权限。申请详情已清除。</StatusNotice>
  <div v-else class="management-grid sensitive">
    <section class="panel">
      <h2>待审核申请</h2>
      <StatusNotice v-if="state.listStatus === 'loading'">正在读取待审核申请…</StatusNotice>
      <template v-else-if="state.listStatus === 'error'"><StatusNotice error>{{ state.listError }}</StatusNotice><button :disabled="state.busy" @click="model.retry">重试读取待审核申请</button></template>
      <p v-else-if="state.listStatus === 'ready' && !state.applications.length">暂无待审核申请。这不表示所有成员均已通过。</p>
      <div v-else-if="state.listStatus === 'ready'" class="table-scroll" tabindex="0" aria-label="待审核申请列表">
        <table><thead><tr><th>系统账号与申请资料</th><th>处理</th></tr></thead><tbody>
          <tr v-for="row in state.applications" :key="row.account_id" :aria-selected="state.selected === row.account_id">
            <td><strong>{{ row.login_name }}</strong><span class="table-detail">平台账号：{{ row.platform_account }}</span><span class="table-detail">课题组：{{ row.research_group }}</span><span class="table-detail">待审核 · 版本 {{ row.version }}</span></td>
            <td><button class="secondary" :disabled="state.busy" :aria-label="`核对申请：${row.login_name}`" @click="choose(row.account_id)">核对申请</button></td>
          </tr>
        </tbody></table>
      </div>
      <button class="secondary" :disabled="state.busy" @click="model.retry">核对最新列表及所选申请</button>
    </section>
    <section class="panel review-panel">
      <h2 id="review-target" tabindex="-1">{{ state.selected === null ? '选择申请后在此核对' : '当前所选申请' }}</h2>
      <div id="review-feedback" tabindex="-1" aria-live="polite"><StatusNotice v-if="state.error" error>{{ state.error }}</StatusNotice><StatusNotice v-if="state.notice">{{ state.notice }}</StatusNotice></div>
      <StatusNotice v-if="state.busy">正在处理所选申请，请勿重复提交…</StatusNotice>
      <StatusNotice v-else-if="state.status === 'loading'">正在读取所选账号当前申请…</StatusNotice>
      <button v-if="state.status === 'error' || state.uncertain" :disabled="state.busy" @click="model.retry">核对目标当前申请、资格和资料</button>
      <template v-if="state.target">
        <dl class="identity">
          <dt>系统账号</dt><dd data-review="login">{{ state.target.account.login_name }}（ID {{ state.target.account.account_id }}）</dd>
          <dt>账号已验证邮箱</dt><dd>{{ state.target.account.email }}</dd>
          <dt>当前成员资格</dt><dd>{{ memberships[state.target.account.membership_status] }}</dd>
          <dt>当前申请结果与版本</dt><dd><span class="status-tag">{{ labels[state.target.application.status] }}</span> · 版本 {{ state.target.application.version }}</dd>
          <dt>本轮申请平台账号</dt><dd data-review="platform">{{ state.target.application.platform_account }}</dd>
          <dt>本轮申请课题组</dt><dd>{{ state.target.application.research_group }}</dd>
          <dt>提交时间（北京时间）</dt><dd>{{ time(state.target.application.submitted_at) }}</dd>
          <template v-if="state.target.application.reviewed_at"><dt>处理时间（北京时间）</dt><dd>{{ time(state.target.application.reviewed_at) }}</dd></template>
          <template v-if="state.target.application.status === 'rejected'"><dt>本轮未通过原因</dt><dd class="application-reason">{{ state.target.application.reason }}</dd></template>
        </dl>
        <h2>当前已核对资料</h2>
        <dl v-if="state.target.verified_profile" class="identity"><dt>已核对平台账号</dt><dd>{{ state.target.verified_profile.platform_account }}</dd><dt>已核对课题组</dt><dd>{{ state.target.verified_profile.research_group }}</dd></dl>
        <p v-else>尚无已核对资料。申请内容仅是待核对资料。</p>
        <form v-if="state.target.application.status === 'pending' && state.target.account.membership_status !== 'active'" @submit.prevent="submit" novalidate>
          <StatusNotice>请先依据现实私有云加入关系、已有账号对应关系及课题组人工核对。邮箱验证、申请内容和唯一键不能代替归属核对。通过只授予本系统普通成员资格，不改变 AutoDL 权限。</StatusNotice>
          <fieldset :disabled="state.busy || state.uncertain">
            <div class="form-field"><label for="decision">核对后的审核结果</label><select id="decision" v-model="state.draft.decision" :aria-invalid="!!state.fields.decision" :aria-describedby="state.fields.decision ? 'decision-error' : undefined"><option value="">请选择</option><option value="approved">通过，授予普通成员资格</option><option value="rejected">未通过，反馈原因</option></select><p v-if="state.fields.decision" id="decision-error" class="field-error">{{ state.fields.decision }}</p></div>
            <div v-if="state.draft.decision === 'rejected'" class="form-field"><label for="reason">未通过原因（必填）</label><textarea id="reason" v-model="state.draft.reason" rows="4" :aria-invalid="!!state.fields.reason" :aria-describedby="state.fields.reason ? 'reason-error' : undefined"></textarea><p v-if="state.fields.reason" id="reason-error" class="field-error">{{ state.fields.reason }}</p><p class="field-hint">说明需要补正的内容；仅本人及有职责管理员可见。</p></div>
            <button type="submit">{{ state.busy ? '处理中…' : '保存审核结果' }}</button>
          </fieldset>
        </form>
        <p v-else class="muted">此申请当前不可审核。请核对最新结果，不重复提交旧审核。</p>
      </template>
    </section>
  </div>
  <MemberProfilePanel />
  <MemberRevocationPanel />
</template>
