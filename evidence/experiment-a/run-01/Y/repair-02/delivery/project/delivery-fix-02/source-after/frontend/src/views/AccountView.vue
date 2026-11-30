<script setup>
import { useRouter } from 'vue-router'
import { auth } from '../auth.js'
import StatusNotice from '../components/StatusNotice.vue'
import EmailChangePanel from '../components/EmailChangePanel.vue'
const router = useRouter()
const { state } = auth
const membership = { none: '尚未获得成员资格', active: '有效成员', revoked: '成员资格已撤销' }
const roles = { member: '普通账号（无管理身份）', admin: '管理员', head: '主管理员' }
async function logout() { if (await auth.logout()) await router.replace('/login') }
async function retry() {
  await auth.check()
  if (state.status === 'anonymous') await router.replace('/login')
}
</script>

<template>
  <header><p class="eyebrow">跨课题组服务器资源使用登记与协调系统</p><h1>我的账号</h1></header>
  <section class="panel">
    <StatusNotice v-if="state.notice">{{ state.notice }}</StatusNotice>
    <StatusNotice v-if="state.status === 'checking'">正在核实当前身份…</StatusNotice>
    <template v-else-if="state.status === 'error'">
      <StatusNotice error>{{ state.error }}</StatusNotice>
      <button :disabled="state.busy" @click="retry">核对当前登录状态</button>
    </template>
    <template v-else-if="state.status === 'authenticated' && state.account">
      <div class="sensitive">
        <h2>本人身份摘要</h2>
        <dl class="identity">
          <dt>系统登录名</dt><dd data-account="login">{{ state.account.login_name }}</dd>
          <dt>已验证邮箱</dt><dd data-account="email">{{ state.account.email }}</dd>
          <dt>当前成员资格</dt><dd>{{ membership[state.account.membership_status] }}</dd>
          <dt>当前角色</dt><dd>{{ roles[state.account.role] }}</dd>
        </dl>
      </div>
    </template>
    <p v-else-if="state.status !== 'checking' && state.status !== 'error'">当前未登录。<RouterLink to="/login">前往登录</RouterLink></p>
    <EmailChangePanel v-if="state.status !== 'anonymous'" />
    <template v-if="state.status === 'authenticated' && state.account">
      <StatusNotice>登录只确认当前本人身份。共享及管理能力须以当前资格和权限为准。</StatusNotice>
      <p><RouterLink to="/membership" class="text-link">查看或办理本人成员资格</RouterLink></p>
      <p v-if="state.account.role === 'head'" class="muted">主管理员同时具备有效成员和管理员能力。当前可从管理入口审核成员申请、撤销普通成员资格；服务器管理、管理员任免和主管理员交接尚未交付。</p>
      <p v-else-if="state.account.role === 'admin'" class="muted">管理员同时具备有效成员能力。当前可从管理入口审核成员申请、撤销普通成员资格；服务器管理、管理员任免和主管理员交接尚未交付。</p>
      <button :disabled="state.busy" @click="logout">退出登录</button>
    </template>
  </section>
</template>
