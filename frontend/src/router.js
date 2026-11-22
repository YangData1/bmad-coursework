import { createRouter, createWebHistory } from 'vue-router'
import SetupView from './views/SetupView.vue'
import RegisterView from './views/RegisterView.vue'
import LoginView from './views/LoginView.vue'

export default createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', alias: '/setup', component: SetupView },
    { path: '/register', component: RegisterView },
    { path: '/login', component: LoginView },
  ],
})
