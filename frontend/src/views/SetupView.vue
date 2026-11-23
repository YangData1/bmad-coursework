<script setup>
import { onMounted, ref } from 'vue'
import { request } from '../api.js'
import StatusNotice from '../components/StatusNotice.vue'

const loading = ref(true)
const result = ref(null)
const error = ref('')

async function check() {
  loading.value = true
  error.value = ''
  result.value = null
  try { result.value = await request('/api/system/status') }
  catch (failure) { error.value = failure.message }
  finally { loading.value = false }
}
onMounted(check)
</script>

<template>
  <header>
    <p class="eyebrow">跨课题组服务器资源使用登记与协调系统</p>
    <h1>运行准备</h1>
    <p class="muted">可从左侧办理邮箱验证注册，或使用邮箱、系统登录名配合同一密码登录，查看本人身份摘要并退出登录。注册和登录不授予成员资格。</p>
  </header>
  <section class="panel" aria-labelledby="connection-title" :aria-busy="loading">
    <h2 id="connection-title">本机连接</h2>
    <StatusNotice v-if="loading">正在检查应用连接，请稍候……</StatusNotice>
    <StatusNotice v-else-if="error" error>{{ error }}</StatusNotice>
    <template v-else-if="result">
      <StatusNotice>应用基础已连接</StatusNotice>
      <p v-if="result.mode === 'bootstrap'">当前为初始化准备模式，共享与管理功能保持关闭。完成本机首次引导后，须停止准备模式并正常启动。</p>
      <p>{{ result.mail_message }}</p>
    </template>
    <button type="button" :disabled="loading" @click="check">{{ loading ? '检查中……' : '重新检查' }}</button>
  </section>
  <p class="muted boundary">系统用于人工登记与联系协调。实际资源使用仍需本人在 AutoDL 核实。</p>
</template>
