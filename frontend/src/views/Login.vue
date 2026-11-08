<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'

import SealLogo from '../components/common/SealLogo.vue'
import { useUserStore } from '../stores/user'

const router = useRouter()
const userStore = useUserStore()

const username = ref('')
const password = ref('')
const errorMsg = ref('')
const locked = ref(false)
const submitting = ref(false)

// 已登录访问 /login 直接跳工作台
if (userStore.user) {
  router.replace('/')
}

const canSubmit = computed(
  () => username.value.trim() && password.value && !locked.value && !submitting.value,
)

async function submit() {
  if (!canSubmit.value) return
  errorMsg.value = ''
  submitting.value = true
  try {
    await userStore.login(username.value.trim(), password.value)
    const redirect = router.currentRoute.value.query.redirect
    router.replace(typeof redirect === 'string' ? redirect : '/')
  } catch (err) {
    if (err?.code === 42901) {
      locked.value = true
      errorMsg.value = '稍后再来，喝口水'
    } else {
      errorMsg.value = err?.message || '账号或密码不对，再试一次'
    }
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div class="login-page paper-grain">
    <div class="login-card">
      <div class="logo-row">
        <SealLogo :size="56" />
      </div>
      <h1 class="site-name">廿一札记</h1>
      <p class="site-sub">写给自己的档案</p>

      <form class="form" @submit.prevent="submit">
        <div class="field" :class="{ error: errorMsg && !locked }">
          <input
            v-model="username"
            type="text"
            placeholder="账号"
            autocomplete="username"
            :disabled="locked"
          />
        </div>
        <div class="field" :class="{ error: errorMsg && !locked }">
          <input
            v-model="password"
            type="password"
            placeholder="密码"
            autocomplete="current-password"
            :disabled="locked"
          />
        </div>
        <p v-if="errorMsg" class="error-text">{{ errorMsg }}</p>

        <button class="submit-btn" type="submit" :disabled="!canSubmit">
          {{ locked ? '稍后再来，喝口水' : submitting ? '正在打开…' : '打开册子' }}
        </button>
      </form>
    </div>
    <p class="foot-note">此站仅一人可入</p>
  </div>
</template>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  /* 背景透明，让 body 的纸纹理透出来 */
}

.login-card {
  width: 360px;
  padding: 48px 40px 40px;
  background: var(--color-card);
  border: 1px solid var(--color-line);
  border-radius: var(--radius-card);
  display: flex;
  flex-direction: column;
  align-items: center;
}

.logo-row {
  margin-bottom: 16px;
}

.site-name {
  font-size: 28px;
  margin-bottom: 4px;
}

.site-sub {
  font-size: 13px;
  color: var(--color-text-2);
  letter-spacing: 0.15em;
  margin-bottom: 32px;
}

.form {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.field input {
  width: 100%;
  border: none;
  border-bottom: 1px solid var(--color-line);
  background: transparent;
  padding: 8px 2px;
  font-size: 16px;
  font-family: var(--font-body);
  color: var(--color-text);
  outline: none;
  transition: border-color 0.2s ease, transform 0.2s ease;
}
.field input:focus {
  border-bottom-color: var(--color-accent);
  transform: translateY(-1px);
}
.field.error input {
  border-bottom-color: var(--color-accent);
}
.field input::placeholder {
  color: var(--color-text-2);
  opacity: 0.7;
}

.error-text {
  font-size: 13px;
  color: var(--color-accent);
  margin-top: -8px;
}

.submit-btn {
  margin-top: 8px;
  width: 100%;
  padding: 10px 0;
  border: none;
  border-radius: 8px;
  background: var(--color-accent);
  color: var(--color-photo-white);
  font-size: 16px;
  font-family: var(--font-serif);
  letter-spacing: 0.1em;
  transition: background 0.16s ease;
}
.submit-btn:hover:not(:disabled) {
  background: var(--color-accent-deep);
}
.submit-btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.foot-note {
  margin-top: 32px;
  font-size: 12px;
  color: var(--color-text-2);
  letter-spacing: 0.1em;
}
</style>
