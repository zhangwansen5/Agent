/**
 * 登录凭证的本地存取（localStorage）
 */
const TOKEN_KEY = 'photo_solver_token'
const USER_KEY = 'photo_solver_user'

function safeGet(key) {
  try {
    return window.localStorage.getItem(key)
  } catch {
    return null
  }
}

function safeSet(key, value) {
  try {
    window.localStorage.setItem(key, value)
  } catch {
    /* 隐私模式下可能不可用，忽略 */
  }
}

function safeRemove(key) {
  try {
    window.localStorage.removeItem(key)
  } catch {
    /* ignore */
  }
}

export function getToken() {
  return safeGet(TOKEN_KEY) || ''
}

export function setToken(token) {
  if (token) safeSet(TOKEN_KEY, token)
  else safeRemove(TOKEN_KEY)
}

export function getStoredUser() {
  const raw = safeGet(USER_KEY)
  if (!raw) return null
  try {
    return JSON.parse(raw)
  } catch {
    return null
  }
}

export function setStoredUser(user) {
  if (user) safeSet(USER_KEY, JSON.stringify(user))
  else safeRemove(USER_KEY)
}

export function clearAuthStorage() {
  safeRemove(TOKEN_KEY)
  safeRemove(USER_KEY)
}
