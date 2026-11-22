<script setup>
import { onBeforeUnmount } from 'vue'
import { registrationNotice } from '../registration.js'
import StatusNotice from '../components/StatusNotice.vue'
onBeforeUnmount(() => { registrationNotice.value = '' })
</script>

<template>
  <header><p class="eyebrow">跨课题组服务器资源使用登记与协调系统</p><h1>登录入口</h1></header>
  <section class="panel">
    <StatusNotice v-if="registrationNotice">{{ registrationNotice }}</StatusNotice>
    <h2>使用本人原账号继续</h2>
    <p>账号注册和邮箱验证已可办理。密码登录将在故事1.2交付，找回密码将在故事1.9交付。</p>
    <p>邮箱已经注册时，请保留原账号，后续从此处登录或找回；注册不会授予成员资格。</p>
    <RouterLink to="/register" class="button-link">注册本人系统账号</RouterLink>
  </section>
</template>
