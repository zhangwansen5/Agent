import http from './http'

/** 注册：POST /api/v1/auth/register */
export const register = (data) => http.post('/auth/register', data)

/** 登录：POST /api/v1/auth/login */
export const login = (data) => http.post('/auth/login', data)

/** 获取当前登录用户：GET /api/v1/auth/me */
export const getMe = () => http.get('/auth/me')
