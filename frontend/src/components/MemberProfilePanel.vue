<script setup>
import { nextTick, onBeforeUnmount, watch } from 'vue'
import { auth } from '../auth.js'
import { createProfile } from '../member-profile.js'
import StatusNotice from './StatusNotice.vue'
const model = createProfile(auth)
const { state } = model
const memberships = { active: '有效成员', revoked: '成员资格已撤销', none: '尚未获得成员资格' }
const roles = { member: '普通成员', admin: '管理员', head: '主管理员' }
const time = value => new Intl.DateTimeFormat('zh-CN', { timeZone: 'Asia/Shanghai', dateStyle: 'medium', timeStyle: 'medium' }).format(new Date(value))
watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.management], () => {
  if (auth.state.status === 'authenticated' && auth.state.permissions?.management && !state.busy) void model.resume()
}, { immediate: true, flush: 'sync' })
async function choose(id) { if (await model.select(id)) { await nextTick(); document.getElementById('profile-target')?.focus() } }
async function submit() {
  await model.submit(); await nextTick()
  const field = Object.keys(state.fields).find(key => ['platform_account', 'research_group'].includes(key))
  document.getElementById(field ? `profile-${field}` : 'profile-feedback')?.focus()
}
onBeforeUnmount(model.dispose)
</script>

<template>
  <section v-if="auth.state.status === 'authenticated' && auth.state.permissions?.management" class="panel profile-panel sensitive">
    <h2>平台账号与课题组关联维护</h2>
    <p>成员通过现实已有渠道联系提出变更后，请先核对平台账号归属和课题组，再修改原关联。保存前仍使用旧的已核对资料。</p>
    <button class="secondary" :disabled="state.busy" @click="model.refresh">核对最新资料列表及所选成员</button>
    <StatusNotice v-if="state.listStatus === 'loading'">正在读取已核对资料列表…</StatusNotice>
    <StatusNotice v-else-if="state.listStatus === 'error'" error>{{ state.listError }}</StatusNotice>
    <p v-else-if="state.listStatus === 'ready' && !state.members.length">暂无已核对资料。申请草稿不属于可修改的当前关联。</p>
    <div v-else-if="state.listStatus === 'ready'" class="table-scroll" tabindex="0" aria-label="已核对关联列表">
      <table><thead><tr><th>系统账号及当前平台账号</th><th>资格与角色</th><th>处理</th></tr></thead><tbody>
        <tr v-for="row in state.members" :key="row.account_id" :aria-selected="state.selected === row.account_id">
          <td><strong>{{ row.login_name }}</strong><span class="table-detail">{{ row.verified_profile.platform_account }}</span></td>
          <td>{{ memberships[row.membership_status] }} · {{ roles[row.role] }}</td>
          <td><button class="secondary" :disabled="state.busy" :aria-label="`核对资料：${row.login_name}`" @click="choose(row.account_id)">核对并修改关联</button></td>
        </tr>
      </tbody></table>
    </div>
    <h2 id="profile-target" tabindex="-1">{{ state.selected === null ? '选择成员后在此核对资料' : '当前所选成员的关联资料' }}</h2>
    <div id="profile-feedback" tabindex="-1" aria-live="polite"><StatusNotice v-if="state.error" error>{{ state.error }}</StatusNotice><StatusNotice v-if="state.notice">{{ state.notice }}</StatusNotice></div>
    <StatusNotice v-if="state.busy">正在核实或保存所选资料，请勿重复提交…</StatusNotice>
    <StatusNotice v-else-if="state.status === 'loading'">正在读取目标已保存资料…</StatusNotice>
    <button v-if="state.status === 'error' || state.uncertain || state.needsRefresh" :disabled="state.busy" @click="model.refresh">核对目标当前已保存资料</button>
    <template v-if="state.target">
      <dl class="identity">
        <dt>目标系统账号</dt><dd data-profile="login">{{ state.target.login_name }}（ID {{ state.target.account_id }}）</dd>
        <dt>当前已验证邮箱</dt><dd>{{ state.target.email }}</dd>
        <dt>当前资格和角色</dt><dd>{{ memberships[state.target.membership_status] }} · {{ roles[state.target.role] }}</dd>
        <dt>已读取的保存平台账号</dt><dd data-profile="platform">{{ state.target.verified_profile.platform_account }}</dd>
        <dt>已读取的保存课题组</dt><dd data-profile="group">{{ state.target.verified_profile.research_group }}</dd>
        <dt>资料版本及核对时刻（北京时间）</dt><dd>版本 {{ state.target.verified_profile.version }} · {{ time(state.target.verified_profile.verified_at) }}</dd>
      </dl>
      <StatusNotice>仅修改下方已核对关联；不会授予或恢复成员资格、修改邮箱或任免管理角色。平台账号必须与其他系统账号分别关联。</StatusNotice>
      <form @submit.prevent="submit" novalidate>
        <fieldset :disabled="state.busy || state.uncertain || state.needsRefresh">
          <div class="form-field"><label for="profile-platform_account">核对后的平台账号（必填）</label><input id="profile-platform_account" v-model="state.draft.platform_account" :aria-invalid="!!state.fields.platform_account" :aria-describedby="state.fields.platform_account ? 'profile-platform-error' : undefined"><p v-if="state.fields.platform_account" id="profile-platform-error" class="field-error">{{ state.fields.platform_account }}</p></div>
          <div class="form-field"><label for="profile-research_group">核对后的课题组（必填）</label><textarea id="profile-research_group" v-model="state.draft.research_group" rows="3" :aria-invalid="!!state.fields.research_group" :aria-describedby="state.fields.research_group ? 'profile-group-error' : undefined"></textarea><p v-if="state.fields.research_group" id="profile-group-error" class="field-error">{{ state.fields.research_group }}</p></div>
          <button type="submit">{{ state.busy ? '处理中…' : '保存已核对关联' }}</button>
          <button type="button" class="secondary" @click="model.cancel">取消编辑，恢复已保存值</button>
        </fieldset>
      </form>
    </template>
  </section>
</template>

<style scoped>
.profile-panel { margin-top: 24px; }
.profile-panel fieldset > button { margin-right: 12px; }
</style>
