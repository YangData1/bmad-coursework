import { createRouter, createWebHistory } from 'vue-router'
import SetupView from './views/SetupView.vue'
import RegisterView from './views/RegisterView.vue'
import LoginView from './views/LoginView.vue'
import AccountView from './views/AccountView.vue'
import MembershipView from './views/MembershipView.vue'
import ManagementHomeView from './views/ManagementHomeView.vue'
import ManagementMembersView from './views/ManagementMembersView.vue'
import ManagementAdministratorsView from './views/ManagementAdministratorsView.vue'
import PlatformLookupView from './views/PlatformLookupView.vue'
import PasswordResetView from './views/PasswordResetView.vue'
import ServersView from './views/ServersView.vue'
import ServerDetailView from './views/ServerDetailView.vue'
import { passwordResetNotice } from './password-reset.js'
import { auth } from './auth.js'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', alias: '/setup', component: SetupView },
    { path: '/register', component: RegisterView },
    { path: '/login', component: LoginView },
    { path: '/password-reset', component: PasswordResetView },
    { path: '/account', component: AccountView, meta: { protected: true } },
    { path: '/membership', component: MembershipView, meta: { protected: true } },
    { path: '/platform-accounts', component: PlatformLookupView, meta: { protected: true, shared: true } },
    { path: '/servers', component: ServersView, meta: { protected: true, shared: true } },
    { path: '/servers/:id(\\d+)', component: ServerDetailView, meta: { protected: true, shared: true } },
    { path: '/management/servers', component: ServersView, props: { managing: true }, meta: { protected: true, management: true } },
    { path: '/management', component: ManagementHomeView, meta: { protected: true, management: true } },
    { path: '/management/members', component: ManagementMembersView, meta: { protected: true, management: true } },
    { path: '/management/administrators', component: ManagementAdministratorsView, meta: { protected: true, head: true } },
  ],
})

router.beforeEach(async to => {
  await auth.check()
  if (to.meta.protected && auth.state.status === 'anonymous') return '/login'
  if (auth.state.status === 'authenticated' && !auth.state.identityNotice && to.meta.head && !auth.state.permissions?.head) return auth.state.permissions?.management ? '/management' : '/account'
  if (to.path === '/login' && auth.state.status === 'authenticated' && !auth.state.identityNotice && !passwordResetNotice.value) return '/account'
  return true
})
export default router
