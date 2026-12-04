<script setup>
import { nextTick, onBeforeUnmount, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { auth } from './auth.js'
import { clearHeadTransferResult } from './head-transfer-result.js'
const router = useRouter()
const { state } = auth
let noticeRouting = false
async function routeNotice() {
  if (noticeRouting) return
  const destination = state.identityNotice && router.currentRoute.value.path !== '/login' ? '/login'
    : !state.identityNotice && state.status === 'authenticated' && router.currentRoute.value.meta.head && !state.permissions?.head
      ? (state.permissions?.management ? '/management' : '/account') : null
  if (!destination) return
  noticeRouting = true
  try { await router.replace(destination) }
  finally {
    noticeRouting = false
    // 导航自己的身份核实期间若又降级/撤销，接续最新去向，不能丢掉提醒。
    if (state.status !== 'checking') void routeNotice()
  }
}
function suspend() {
  // 同步隐藏以覆盖浏览器保存旧页面快照的时点，Vue随后移除旧内容。
  document.documentElement.classList.add('identity-unverified')
  if (router.currentRoute.value.meta.protected || state.status === 'authenticated' || state.busy) auth.suspend()
}
async function verify() {
  await auth.check()
  if (state.status === 'checking') return
  await nextTick()
  document.documentElement.classList.remove('identity-unverified')
  if (state.status === 'anonymous' && router.currentRoute.value.meta.protected) await router.replace('/login')
  else await routeNotice()
}
function visibility() { if (document.hidden) suspend(); else void verify() }
watch(() => state.status, async status => {
  if (status === 'anonymous') clearHeadTransferResult()
  // 返回标签时若提交仍在处理中，后续核实结束也必须解除旧页遮挡。
  if (status !== 'checking' && !document.hidden) {
    await nextTick()
    document.documentElement.classList.remove('identity-unverified')
  }
  if (status !== 'checking') await routeNotice()
})
onMounted(() => {
  window.addEventListener('pagehide', suspend)
  window.addEventListener('pageshow', verify)
  window.addEventListener('focus', verify)
  document.addEventListener('visibilitychange', visibility)
})
onBeforeUnmount(() => {
  window.removeEventListener('pagehide', suspend)
  window.removeEventListener('pageshow', verify)
  window.removeEventListener('focus', verify)
  document.removeEventListener('visibilitychange', visibility)
})
</script>

<template>
  <div class="layout">
    <aside aria-label="当前功能">
      <p class="brand">服务器资源登记</p>
      <template v-if="state.status === 'authenticated' && state.account">
        <p class="nav-identity sensitive">当前登录：{{ state.account.login_name }}</p>
        <RouterLink v-if="state.permissions?.shared" to="/servers" class="navigation" :class="{ selected: $route.meta.shared && $route.path.startsWith('/servers/') }" active-class="selected">服务器列表</RouterLink>
        <RouterLink v-if="state.permissions?.shared" to="/platform-accounts" class="navigation" active-class="selected">账号查找</RouterLink>
        <RouterLink to="/account" class="navigation" active-class="selected">我的账号</RouterLink>
        <RouterLink to="/membership" class="navigation" active-class="selected">成员资格</RouterLink>
        <RouterLink v-if="state.permissions?.management" to="/management" class="navigation" :class="{ selected: $route.meta.management || $route.meta.head }" active-class="selected">管理</RouterLink>
      </template>
      <template v-else>
        <RouterLink to="/" class="navigation" exact-active-class="selected">运行准备</RouterLink>
        <RouterLink to="/register" class="navigation" active-class="selected">注册系统账号</RouterLink>
        <RouterLink to="/login" class="navigation" active-class="selected">登录入口</RouterLink>
      </template>
    </aside>
    <main id="main-content"><RouterView /></main>
  </div>
</template>
