import { createRouter, createWebHistory } from 'vue-router'

import { useUserStore } from '../stores/user'

const routes = [
  {
    path: '/login',
    name: 'login',
    component: () => import('../views/Login.vue'),
    meta: { public: true },
  },
  {
    path: '/',
    component: () => import('../components/layout/AppLayout.vue'),
    children: [
      { path: '', name: 'dashboard', component: () => import('../views/Dashboard.vue') },
      { path: 'timeline', name: 'timeline', component: () => import('../views/Timeline.vue') },
      { path: 'write/:id?', name: 'write', component: () => import('../views/Write.vue') },
      { path: 'records/:id', name: 'record-detail', component: () => import('../views/RecordDetail.vue') },
      { path: 'gallery', name: 'gallery', component: () => import('../views/Gallery.vue') },
      { path: 'studio/:photoId?', name: 'studio', component: () => import('../views/Studio.vue') },
      { path: 'archive', name: 'archive', component: () => import('../views/Archive.vue') },
      { path: 'works', name: 'works', component: () => import('../views/Works.vue') },
      { path: 'works/:id', name: 'work-detail', component: () => import('../views/WorkDetail.vue') },
      { path: 'collection', name: 'collection', component: () => import('../views/Collection.vue') },
      { path: 'growth', name: 'growth', component: () => import('../views/Growth.vue') },
      { path: 'settings', name: 'settings', component: () => import('../views/Settings.vue') },
      { path: 'recycle', name: 'recycle', component: () => import('../views/Recycle.vue') },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 未登录拦截：启动时先校验一次登录态（GET /api/auth/me）
router.beforeEach(async (to) => {
  const userStore = useUserStore()
  if (!userStore.checked) await userStore.fetchMe()
  if (to.meta.public) {
    // 已登录访问 /login 直接跳工作台
    return userStore.user ? '/' : true
  }
  if (!userStore.user) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  return true
})

export default router
