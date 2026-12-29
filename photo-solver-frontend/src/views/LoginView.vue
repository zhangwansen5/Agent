<template>
  <div class="login-page">
    <div class="login-shell">
      <!-- 左侧品牌展示区 -->
      <section class="brand-panel">
        <div class="brand-head">
          <BrandMark :size="40" />
          <span class="brand-name">拍照识题 Agent</span>
        </div>

        <div class="hero">
          <p class="hero-eyebrow">AI 学习助手</p>
          <h1 class="hero-title">
            拍下题目，<br />
            <span class="hero-highlight">一步步</span>带你解出来。
          </h1>
          <p class="hero-desc">
            上传题目照片或直接输入文字，Agent 会识别题干、联网检索解题方法，并给出结构化的解析过程。
          </p>
        </div>

        <ul class="feature-list">
          <li v-for="item in features" :key="item.title" class="feature-item">
            <span class="feature-icon">
              <el-icon :size="17"><component :is="item.icon" /></el-icon>
            </span>
            <span class="feature-text">
              <span class="feature-title">{{ item.title }}</span>
              <span class="feature-desc">{{ item.desc }}</span>
            </span>
          </li>
        </ul>

        <div class="brand-foot">拍照识题 Agent · 第二周周考技能项目</div>

        <!-- 装饰数学符号 -->
        <span class="deco deco-1">∑</span>
        <span class="deco deco-2">√</span>
        <span class="deco deco-3">x²</span>
        <span class="deco deco-4">π</span>
        <span class="deco deco-5">∫</span>
      </section>

      <!-- 右侧表单区 -->
      <section class="form-panel">
        <div class="form-card">
          <div class="form-head">
            <h2>{{ mode === 'login' ? '欢迎回来' : '创建账号' }}</h2>
            <p>{{ mode === 'login' ? '登录后继续你的解题之旅' : '注册一个新账号，注册成功后即可登录' }}</p>
          </div>

          <el-form
            ref="formRef"
            :model="form"
            :rules="rules"
            label-position="top"
            size="large"
            class="auth-form"
            @submit.prevent="handleSubmit"
          >
            <el-form-item label="用户名" prop="username">
              <el-input
                v-model="form.username"
                placeholder="请输入用户名（3-20 位）"
                :prefix-icon="User"
                clearable
                autocomplete="username"
                maxlength="20"
              />
            </el-form-item>

            <el-form-item label="密码" prop="password">
              <el-input
                v-model="form.password"
                type="password"
                show-password
                placeholder="请输入密码（6-32 位）"
                :prefix-icon="Lock"
                :autocomplete="mode === 'login' ? 'current-password' : 'new-password'"
                maxlength="32"
                @keyup.enter="handleSubmit"
              />
            </el-form-item>

            <el-form-item v-if="mode === 'register'" label="确认密码" prop="confirmPassword">
              <el-input
                v-model="form.confirmPassword"
                type="password"
                show-password
                placeholder="请再次输入密码"
                :prefix-icon="Lock"
                autocomplete="new-password"
                maxlength="32"
                @keyup.enter="handleSubmit"
              />
            </el-form-item>

            <el-button type="primary" class="submit-btn" :loading="submitting" @click="handleSubmit">
              {{ mode === 'login' ? '登 录' : '注 册' }}
            </el-button>
          </el-form>

          <div class="mode-switch">
            <template v-if="mode === 'login'">
              还没有账号？
              <button type="button" class="link-btn" @click="switchMode('register')">立即注册</button>
            </template>
            <template v-else>
              已经有账号了？
              <button type="button" class="link-btn" @click="switchMode('login')">返回登录</button>
            </template>
          </div>

          <div class="api-note">
            <el-icon><Connection /></el-icon>
            <span>
              本页调用接口：<code>POST /api/v1/auth/login</code>
              <template v-if="mode === 'register'">、<code>POST /api/v1/auth/register</code></template>
            </span>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Lock, User } from '@element-plus/icons-vue'
import BrandMark from '@/components/BrandMark.vue'
import { useAuthStore } from '@/stores/auth'
import { getErrorMessage } from '@/api/http'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const features = [
  { icon: 'Camera', title: '拍照 / 上传识题', desc: '上传题目照片，自动识别题干内容' },
  { icon: 'Search', title: '联网检索解法', desc: '调用联网搜索，找到解题方法与知识点' },
  { icon: 'Star', title: '对话中收藏题目', desc: '“把这道题加入收藏”，随时回看解析' },
  { icon: 'ChatDotRound', title: '流式输出解析', desc: '结构化解题步骤实时呈现，清晰易懂' },
]

const mode = ref('login')
const submitting = ref(false)
const formRef = ref(null)

const form = reactive({
  username: '',
  password: '',
  confirmPassword: '',
})

const rules = computed(() => ({
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 20, message: '用户名长度需在 3 到 20 位之间', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 32, message: '密码长度需在 6 到 32 位之间', trigger: 'blur' },
  ],
  ...(mode.value === 'register'
    ? {
        confirmPassword: [
          { required: true, message: '请再次输入密码', trigger: 'blur' },
          {
            validator: (rule, value, callback) => {
              if (value !== form.password) callback(new Error('两次输入的密码不一致'))
              else callback()
            },
            trigger: 'blur',
          },
        ],
      }
    : {}),
}))

function switchMode(nextMode) {
  if (submitting.value) return
  mode.value = nextMode
  form.password = ''
  form.confirmPassword = ''
  nextTick(() => formRef.value?.clearValidate())
}

async function handleSubmit() {
  if (submitting.value) return
  try {
    await formRef.value.validate()
  } catch {
    return
  }

  const username = form.username.trim()
  const password = form.password

  submitting.value = true
  try {
    if (mode.value === 'register') {
      await authStore.register({ username, password })
      ElMessage.success('注册成功，请登录')
      mode.value = 'login'
      form.username = username
      form.password = ''
      form.confirmPassword = ''
      nextTick(() => formRef.value?.clearValidate())
      return
    }

    await authStore.login({ username, password })
    ElMessage.success('登录成功')
    const redirect =
      typeof route.query.redirect === 'string' &&
      route.query.redirect.startsWith('/') &&
      !route.query.redirect.startsWith('//')
        ? route.query.redirect
        : '/chat'
    await router.replace(redirect)
  } catch (error) {
    ElMessage.error(
      getErrorMessage(error, mode.value === 'login' ? '登录失败，请检查用户名或密码' : '注册失败，请稍后重试'),
    )
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 28px;
  background:
    radial-gradient(circle at 12% 18%, rgba(79, 110, 247, 0.12) 0%, transparent 42%),
    radial-gradient(circle at 88% 82%, rgba(124, 58, 237, 0.1) 0%, transparent 42%),
    #f4f6fb;
}

.login-shell {
  width: 100%;
  max-width: 1080px;
  min-height: 640px;
  display: flex;
  border-radius: 28px;
  overflow: hidden;
  background: #fff;
  box-shadow: 0 24px 70px rgba(30, 41, 120, 0.18);
}

/* ---------- 左侧品牌区 ---------- */
.brand-panel {
  position: relative;
  flex: 1.08;
  padding: 44px 48px 36px;
  display: flex;
  flex-direction: column;
  color: #fff;
  overflow: hidden;
  background: linear-gradient(155deg, #1e2a78 0%, #3a4cd4 46%, #6b4ade 100%);
}

.brand-panel::before {
  content: '';
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(255, 255, 255, 0.055) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255, 255, 255, 0.055) 1px, transparent 1px);
  background-size: 38px 38px;
  mask-image: radial-gradient(circle at 40% 35%, #000 0%, transparent 78%);
  pointer-events: none;
}

.brand-panel::after {
  content: '';
  position: absolute;
  width: 420px;
  height: 420px;
  right: -160px;
  bottom: -190px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(167, 139, 250, 0.55) 0%, transparent 68%);
  pointer-events: none;
}

.brand-head {
  position: relative;
  z-index: 2;
  display: flex;
  align-items: center;
  gap: 12px;
}

.brand-head .brand-mark {
  box-shadow: 0 8px 22px rgba(0, 0, 0, 0.25);
}

.brand-name {
  font-size: 19px;
  font-weight: 700;
  letter-spacing: 0.4px;
}

.hero {
  position: relative;
  z-index: 2;
  margin-top: 58px;
}

.hero-eyebrow {
  display: inline-flex;
  align-items: center;
  margin: 0 0 16px;
  padding: 5px 13px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.15);
  border: 1px solid rgba(255, 255, 255, 0.22);
  font-size: 12.5px;
  letter-spacing: 1px;
  backdrop-filter: blur(4px);
}

.hero-title {
  margin: 0;
  font-size: 38px;
  line-height: 1.32;
  font-weight: 800;
  letter-spacing: 0.5px;
}

.hero-highlight {
  background: linear-gradient(90deg, #fde68a 0%, #fbbf24 100%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.hero-desc {
  margin: 18px 0 0;
  max-width: 400px;
  font-size: 14.5px;
  line-height: 1.8;
  color: rgba(255, 255, 255, 0.82);
}

.feature-list {
  position: relative;
  z-index: 2;
  list-style: none;
  margin: 38px 0 0;
  padding: 0;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px 16px;
  max-width: 470px;
}

.feature-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.14);
  backdrop-filter: blur(6px);
}

.feature-icon {
  flex-shrink: 0;
  width: 30px;
  height: 30px;
  border-radius: 9px;
  background: rgba(255, 255, 255, 0.18);
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.feature-text {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}

.feature-title {
  font-size: 13.5px;
  font-weight: 600;
}

.feature-desc {
  font-size: 11.5px;
  line-height: 1.5;
  color: rgba(255, 255, 255, 0.72);
}

.brand-foot {
  position: relative;
  z-index: 2;
  margin-top: auto;
  padding-top: 30px;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.55);
  letter-spacing: 0.4px;
}

.deco {
  position: absolute;
  z-index: 1;
  font-family: Georgia, 'Times New Roman', serif;
  font-style: italic;
  color: rgba(255, 255, 255, 0.12);
  pointer-events: none;
  user-select: none;
  animation: float 7s ease-in-out infinite;
}

.deco-1 {
  top: 46px;
  right: 38px;
  font-size: 84px;
}

.deco-2 {
  top: 150px;
  right: 96px;
  font-size: 62px;
  animation-delay: -2s;
}

.deco-3 {
  bottom: 92px;
  right: 44px;
  font-size: 52px;
  font-weight: 700;
  animation-delay: -4s;
}

.deco-4 {
  bottom: 190px;
  left: 46%;
  font-size: 58px;
  animation-delay: -1s;
}

.deco-5 {
  top: 210px;
  left: -18px;
  font-size: 110px;
  animation-delay: -3s;
}

@keyframes float {
  0%,
  100% {
    transform: translateY(0) rotate(-4deg);
  }
  50% {
    transform: translateY(-12px) rotate(3deg);
  }
}

/* ---------- 右侧表单区 ---------- */
.form-panel {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px 44px;
  background:
    radial-gradient(circle at 85% 8%, rgba(79, 110, 247, 0.07) 0%, transparent 38%),
    #fbfcff;
}

.form-card {
  width: 100%;
  max-width: 380px;
}

.form-head h2 {
  margin: 0;
  font-size: 27px;
  font-weight: 800;
  color: #111827;
  letter-spacing: 0.3px;
}

.form-head p {
  margin: 8px 0 0;
  font-size: 14px;
  color: var(--text-secondary);
}

.auth-form {
  margin-top: 28px;
}

.auth-form :deep(.el-form-item) {
  margin-bottom: 20px;
}

.auth-form :deep(.el-form-item__label) {
  font-size: 13.5px;
  font-weight: 600;
  color: #374151;
  margin-bottom: 6px;
  line-height: 1.4;
}

.auth-form :deep(.el-input__wrapper) {
  border-radius: 11px;
  padding: 4px 14px;
  box-shadow: 0 0 0 1px #dfe5f2 inset;
  background: #fff;
  transition: box-shadow 0.15s ease;
}

.auth-form :deep(.el-input__wrapper:hover) {
  box-shadow: 0 0 0 1px #b9c6ee inset;
}

.auth-form :deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 1.5px var(--brand-primary) inset;
}

.auth-form :deep(.el-input__inner) {
  height: 42px;
  font-size: 14.5px;
}

.submit-btn {
  width: 100%;
  height: 46px;
  margin-top: 6px;
  border-radius: 12px;
  font-size: 15.5px;
  font-weight: 600;
  letter-spacing: 2px;
  background: var(--brand-gradient);
  border: none;
  box-shadow: 0 10px 22px rgba(79, 110, 247, 0.3);
}

.submit-btn:hover,
.submit-btn:focus {
  filter: brightness(1.05);
}

.mode-switch {
  margin-top: 22px;
  text-align: center;
  font-size: 13.5px;
  color: var(--text-secondary);
}

.link-btn {
  border: none;
  background: transparent;
  padding: 2px 4px;
  color: var(--brand-primary);
  font-size: 13.5px;
  font-weight: 600;
  cursor: pointer;
}

.link-btn:hover {
  text-decoration: underline;
}

.api-note {
  display: flex;
  align-items: flex-start;
  gap: 7px;
  margin-top: 28px;
  padding: 10px 12px;
  border-radius: 10px;
  background: #f4f6fd;
  border: 1px solid #e6ebf8;
  font-size: 12px;
  line-height: 1.6;
  color: var(--text-secondary);
}

.api-note .el-icon {
  margin-top: 2px;
  color: var(--brand-primary);
  flex-shrink: 0;
}

.api-note code {
  font-family: 'JetBrains Mono', 'SFMono-Regular', Menlo, Consolas, monospace;
  font-size: 11.5px;
  color: #3b5bf5;
  background: #e7ecfc;
  padding: 1px 5px;
  border-radius: 4px;
}

/* ---------- 响应式 ---------- */
@media (max-width: 960px) {
  .login-page {
    padding: 16px;
    align-items: flex-start;
  }

  .login-shell {
    flex-direction: column;
    min-height: 0;
    border-radius: 22px;
  }

  .brand-panel {
    padding: 26px 24px 24px;
    flex: none;
  }

  .hero {
    margin-top: 22px;
  }

  .hero-title {
    font-size: 26px;
  }

  .hero-desc {
    margin-top: 10px;
    font-size: 13.5px;
  }

  .feature-list,
  .brand-foot,
  .deco {
    display: none;
  }

  .form-panel {
    padding: 26px 22px 32px;
  }

  .form-head h2 {
    font-size: 23px;
  }
}
</style>
