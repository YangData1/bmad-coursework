<template>
  <div class="layout">
    <aside aria-label="当前功能">
      <p class="brand">服务器资源登记</p>
      <RouterLink to="/" class="navigation" exact-active-class="selected">运行准备</RouterLink>
      <RouterLink to="/register" class="navigation" active-class="selected">注册系统账号</RouterLink>
      <RouterLink to="/login" class="navigation" active-class="selected">登录入口</RouterLink>
    </aside>
    <main id="main-content"><RouterView /></main>
  </div>
</template>
