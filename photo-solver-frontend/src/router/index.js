import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const routes = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/LoginView.vue'),
    meta: { guest: true, title: '登录' },
  },
  {
    path: '/',
    component: () => import('@/layouts/AppLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      { path: '', redirect: '/chat' },
      {
        path: 'chat',
        name: 'chat',
        component: () => import('@/views/ChatView.vue'),
        meta: { title: '拍照识题' },
      },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/chat' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 登录守卫
// router.beforeEach((to) => {
//   const auth = useAuthStore()

//   if (to.meta.requiresAuth && !auth.isAuthenticated) {
//     const redirect = to.fullPath && to.fullPath !== '/' && to.fullPath !== '/chat' ? to.fullPath : undefined
//     return { name: 'login', query: redirect ? { redirect } : {} }
//   }
//   if (to.meta.guest && auth.isAuthenticated) {
//     return { path: '/chat' }
//   }
//   return true
// })

router.afterEach((to) => {
  document.title = to.meta?.title ? `${to.meta.title} · 拍照识题 Agent` : '拍照识题 Agent'
})

export default router
