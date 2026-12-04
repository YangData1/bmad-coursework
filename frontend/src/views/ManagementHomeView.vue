<script setup>
import { nextTick, onMounted } from 'vue'
import { auth } from '../auth.js'
import StatusNotice from '../components/StatusNotice.vue'
import { headTransferResult, clearHeadTransferResult, focusHeadTransferResult } from '../head-transfer-result.js'
onMounted(async () => {
  await nextTick()
  if (auth.state.status === 'authenticated' && auth.state.permissions?.management && !auth.state.permissions.head && !auth.state.identityNotice) focusHeadTransferResult(auth.state.account.account_id)
})
</script>

<template>
  <header><p class="eyebrow">跨课题组服务器资源使用登记与协调系统</p><h1>管理</h1></header>
  <section class="panel">
    <template v-if="auth.state.status === 'error'">
      <StatusNotice error>{{ auth.state.error }}</StatusNotice><button @click="auth.check">核对当前登录状态</button>
    </template>
    <StatusNotice v-else-if="auth.state.status !== 'authenticated'">正在核实当前身份…</StatusNotice>
    <template v-else-if="auth.state.permissions?.management">
      <div class="sensitive"><h2>选择管理事项</h2><p>当前管理者：{{ auth.state.account.login_name }}</p>
        <p>当前角色：{{ auth.state.permissions.head ? '唯一主管理员' : '普通管理员' }}</p>
        <div v-if="headTransferResult.accountId === auth.state.account.account_id && !auth.state.permissions.head && !auth.state.identityNotice" id="head-transfer-result" aria-live="polite">
          <StatusNotice :error="headTransferResult.kind === 'unknown'">{{ headTransferResult.message }}</StatusNotice>
          <button id="head-transfer-result-close" class="secondary" @click="clearHeadTransferResult">关闭结果提示</button>
        </div>
        <RouterLink to="/management/members" class="management-card"><strong>成员管理</strong><span>选择待审核申请，核对申请人、平台账号和课题组，反馈审核结果。</span></RouterLink>
        <RouterLink to="/management/servers" class="management-card"><strong>服务器管理</strong><span>登记原平台完整名称及可选识别说明，供有效成员查看服务器清单。</span></RouterLink>
        <RouterLink v-if="auth.state.permissions?.head" to="/management/administrators" class="management-card"><strong>角色与交接</strong><span>任命或降级普通管理员，向现有有效管理员移交唯一职责。</span></RouterLink>
      </div>
    </template>
    <StatusNotice v-else error>当前无管理权限。请从本人入口继续办理。</StatusNotice>
    <RouterLink to="/account" class="text-link">我的账号</RouterLink>
  </section>
</template>
