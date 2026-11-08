import { defineStore } from 'pinia'

import request from '../api/request'

export const useUserStore = defineStore('user', {
  state: () => ({
    user: null, // { id, username, nickname, signature }
    checked: false, // 启动时是否已校验过登录态
  }),
  actions: {
    async fetchMe() {
      try {
        this.user = await request.get('/auth/me')
      } catch {
        this.user = null
      } finally {
        this.checked = true
      }
      return this.user
    },
    async login(username, password) {
      this.user = await request.post('/auth/login', { username, password })
      this.checked = true
      return this.user
    },
    async logout() {
      try {
        await request.post('/auth/logout')
      } finally {
        this.clear()
      }
    },
    clear() {
      this.user = null
    },
  },
})
