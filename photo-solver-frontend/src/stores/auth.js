import { defineStore } from 'pinia'
import * as authApi from '@/api/auth'
import {
  getToken,
  setToken,
  getStoredUser,
  setStoredUser,
  clearAuthStorage,
} from '@/utils/auth-storage'

/**
 * 用户登录状态（JWT）
 */
export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: getToken(),
    user: getStoredUser(),
    loggingIn: false,
  }),

  getters: {
    isAuthenticated: (state) => Boolean(state.token),
    displayName: (state) => state.user?.username || '同学',
    initial: (state) => (state.user?.username || '同').slice(0, 1).toUpperCase(),
  },

  actions: {
    /** 登录：POST /api/v1/auth/login */
    async login(form) {
      this.loggingIn = true
      try {
        const data = await authApi.login({ username: form.username, password: form.password })
        const token = data?.access_token || data?.token
        if (!token) throw new Error('登录接口未返回 access_token 字段')
        this.token = token
        setToken(token)

        // 约定登录响应带 user 字段；若后端没带，再调用 /auth/me 兜底获取
        if (data.user && data.user.username) {
          this.user = data.user
          setStoredUser(data.user)
        } else {
          await this.fetchMe()
        }
        return this.user
      } finally {
        this.loggingIn = false
      }
    },

    /** 注册：POST /api/v1/auth/register */
    async register(form) {
      return authApi.register({ username: form.username, password: form.password })
    },

    /** 获取当前用户信息：GET /api/v1/auth/me */
    async fetchMe() {
      const user = await authApi.getMe()
      if (user && user.username) {
        this.user = user
        setStoredUser(user)
      }
      return user
    },

    /** 退出登录（仅清理本地凭证） */
    logout() {
      this.token = ''
      this.user = null
      clearAuthStorage()
    },
  },
})
