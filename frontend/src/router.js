import { createRouter, createWebHistory } from 'vue-router'
import SetupView from './views/SetupView.vue'

export default createRouter({
  history: createWebHistory(),
  routes: [{ path: '/', alias: '/setup', component: SetupView }],
})
