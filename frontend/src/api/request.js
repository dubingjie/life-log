import axios from 'axios'

import router from '../router'
import { useUserStore } from '../stores/user'

const request = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: { 'X-Requested-With': 'XMLHttpRequest' },
})

// 成功：剥掉统一响应壳，直接给 data；失败：抛出带 code/message 的错误
request.interceptors.response.use(
  (res) => {
    const body = res.data
    if (body && typeof body === 'object' && 'code' in body) {
      if (body.code === 0) return body.data
      return Promise.reject(body)
    }
    return body
  },
  (err) => {
    const body = err.response?.data
    if (err.response?.status === 401) {
      const userStore = useUserStore()
      userStore.clear()
      // 401 不弹提示，直接跳登录页
      if (userStore.checked && router.currentRoute.value.path !== '/login') {
        router.push({ path: '/login', query: { redirect: router.currentRoute.value.fullPath } })
      }
    }
    return Promise.reject(body ?? { code: 50001, message: '网络异常，请稍后重试' })
  },
)

export default request
