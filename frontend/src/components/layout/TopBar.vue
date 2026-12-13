<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import SealLogo from '../common/SealLogo.vue'
import { useThemeStore } from '../../stores/theme'
import { useUserStore } from '../../stores/user'

const route = useRoute()
const router = useRouter()
const themeStore = useThemeStore()
const userStore = useUserStore()

// 与原型图顶栏一致：时间线 / 写记录 / 照片簿 / 作品集 / 收藏馆 / 目标与成长
const NAV = [
  { label: '时间线', to: '/timeline' },
  { label: '写记录', to: '/write' },
  { label: '照片簿', to: '/gallery' },
  { label: '作品集', to: '/works' },
  { label: '收藏馆', to: '/collection' },
  { label: '目标与成长', to: '/growth' },
]

const shrunk = ref(false)
const avatarOpen = ref(false)
const mobileOpen = ref(false)
// 案头布景：全站顶栏换成灰绿（设计方案 3）
const onDesk = computed(() => themeStore.homeStyle === 'desk')

function onScroll() {
  shrunk.value = window.scrollY > 80
}
onMounted(() => window.addEventListener('scroll', onScroll, { passive: true }))
onBeforeUnmount(() => window.removeEventListener('scroll', onScroll))

function isActive(to) {
  if (to === '/write') return route.path.startsWith('/write') || route.path.startsWith('/records')
  if (to === '/works') return route.path.startsWith('/works')
  return route.path.startsWith(to)
}

function toggleMode() {
  const current = document.documentElement.dataset.mode
  themeStore.setMode(current === 'dark' ? 'light' : 'dark')
}

function goAndClose(to) {
  avatarOpen.value = false
  mobileOpen.value = false
  router.push(to)
}

async function doLogout() {
  avatarOpen.value = false
  mobileOpen.value = false
  await userStore.logout()
  router.replace('/login')
}
</script>

<template>
  <header class="topbar" :class="{ shrunk, 'on-desk': onDesk }">
    <router-link to="/" class="brand">
      <SealLogo :size="28" />
      <span class="brand-name">廿一札记</span>
    </router-link>

    <nav class="main-nav">
      <router-link
        v-for="item in NAV"
        :key="item.to"
        :to="item.to"
        class="nav-item"
        :class="{ active: isActive(item.to) }"
      >
        {{ item.label }}
      </router-link>
    </nav>

    <div class="actions">
      <button class="icon-btn" title="搜索" @click="router.push('/archive')">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
          <circle cx="11" cy="11" r="7" />
          <path d="m20 20-3.5-3.5" />
        </svg>
      </button>
      <button class="icon-btn" title="切换明暗" @click="toggleMode">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
          <circle cx="12" cy="12" r="8" />
          <path d="M12 4a8 8 0 0 0 0 16Z" fill="currentColor" stroke="none" />
        </svg>
      </button>
      <div class="mobile-nav-wrap">
        <button class="icon-btn mobile-nav-btn" title="页面菜单" @click="mobileOpen = !mobileOpen; avatarOpen = false">☰</button>
        <div v-if="mobileOpen" class="mobile-menu">
          <router-link
            v-for="item in NAV"
            :key="item.to"
            :to="item.to"
            class="menu-row"
            :class="{ active: isActive(item.to) }"
            @click="mobileOpen = false"
          >
            {{ item.label }}
          </router-link>
          <button class="menu-row" @click="goAndClose('/archive')">归档搜索</button>
          <button class="menu-row" @click="goAndClose('/settings')">设置</button>
          <button class="menu-row" @click="goAndClose('/recycle')">回收站</button>
        </div>
      </div>
      <div class="avatar-wrap">
        <button class="avatar" title="我的" @click="avatarOpen = !avatarOpen; mobileOpen = false">
          {{ (userStore.user?.nickname || '我').slice(0, 1) }}
        </button>
        <transition name="fade">
          <div v-if="avatarOpen" class="avatar-menu" @mouseleave="avatarOpen = false">
            <button class="menu-row" @click="goAndClose('/archive')">归档搜索</button>
            <button class="menu-row" @click="goAndClose('/settings')">设置</button>
            <button class="menu-row" @click="goAndClose('/recycle')">回收站</button>
            <div class="menu-divider" />
            <button class="menu-row" @click="doLogout">退出登录</button>
          </div>
        </transition>
      </div>
    </div>
  </header>
</template>

<style scoped>
.topbar {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  height: 64px;
  display: flex;
  align-items: center;
  padding: 0 40px;
  gap: 48px;
  z-index: 100;
  background: color-mix(in srgb, var(--color-bg) 88%, transparent);
  backdrop-filter: blur(2px);
  border-bottom: 1px solid var(--color-line);
  transition: height 0.2s ease;
}
.topbar.shrunk {
  height: 56px;
}

/* 桌面态（首页）：设计方案 3 的灰绿顶栏 */
.topbar.on-desk {
  background: linear-gradient(180deg, rgba(126, 130, 99, 0.97), rgba(118, 122, 92, 0.95));
  border-bottom-color: rgba(70, 72, 52, 0.5);
  box-shadow: 0 4px 14px rgba(90, 80, 55, 0.3);
}
.topbar.on-desk .brand-name,
.topbar.on-desk .nav-item,
.topbar.on-desk .icon-btn {
  color: #f0ead8;
}
.topbar.on-desk .nav-item:hover {
  color: #ffffff;
}
.topbar.on-desk .nav-item.active {
  color: #ffffff;
}
.topbar.on-desk .nav-item.active::after {
  background: #e8c9a8;
}
.topbar.on-desk .icon-btn:hover {
  background: rgba(255, 250, 235, 0.14);
}
.topbar.on-desk .avatar {
  background: rgba(255, 250, 235, 0.16);
  border-color: rgba(255, 250, 235, 0.4);
  color: #f0ead8;
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
}
.brand-name {
  font-family: var(--font-serif);
  font-size: 19px;
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: 0.04em;
  white-space: nowrap;
}

.main-nav {
  position: absolute;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  gap: 36px;
}
.nav-item {
  position: relative;
  font-family: var(--font-serif);
  font-size: 16px;
  color: var(--color-text);
  padding: 6px 2px;
  transition: color 0.2s ease;
  white-space: nowrap;
}
.nav-item:hover {
  color: var(--color-accent);
}
.nav-item.active {
  color: var(--color-accent);
}
.nav-item.active::after {
  content: '';
  position: absolute;
  left: 4px;
  right: 4px;
  bottom: -2px;
  height: 2px;
  background: var(--color-accent);
}

.actions {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-left: auto;
}
.icon-btn {
  width: 34px;
  height: 34px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: none;
  background: transparent;
  color: var(--color-text);
  border-radius: 50%;
  transition: background 0.16s ease;
}
.icon-btn:hover {
  background: var(--color-bg-deep);
}
.icon-btn svg {
  width: 20px;
  height: 20px;
}

.avatar-wrap {
  position: relative;
}
.avatar {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  border: 1px solid var(--color-line);
  background: var(--color-bg-deep);
  color: var(--color-text);
  font-family: var(--font-serif);
  font-size: 15px;
  transition: border-color 0.16s ease;
}
.avatar:hover {
  border-color: var(--color-text-2);
}
.avatar-menu {
  position: absolute;
  top: 44px;
  right: 0;
  width: 160px;
  background: var(--color-card);
  border: 1px solid var(--color-line);
  border-radius: 8px;
  padding: 8px;
  display: flex;
  flex-direction: column;
  z-index: 110;
  box-shadow: 0 4px 16px rgba(58, 50, 41, 0.1);
}
.menu-row {
  text-align: left;
  border: none;
  background: transparent;
  padding: 8px 12px;
  font-size: 14px;
  font-family: var(--font-body);
  color: var(--color-text);
  border-radius: 6px;
  transition: background 0.16s ease;
}
.menu-row:hover {
  background: var(--color-bg-deep);
}
.menu-divider {
  height: 1px;
  background: var(--color-line);
  margin: 6px 4px;
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.16s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

.mobile-nav-wrap {
  position: relative;
}
.mobile-nav-btn,
.mobile-menu {
  display: none;
}

@media (max-width: 1024px) {
  .topbar {
    padding: 0 20px;
    gap: 16px;
  }
  .main-nav {
    display: none;
  }
  .mobile-nav-btn {
    display: flex;
  }
  .mobile-menu {
    position: absolute;
    top: 44px;
    right: 0;
    width: 184px;
    max-height: 70vh;
    overflow-y: auto;
    padding: 8px;
    flex-direction: column;
    background: var(--color-card);
    border: 1px solid var(--color-line);
    border-radius: 8px;
    box-shadow: 0 8px 24px rgba(58, 50, 41, 0.18);
    z-index: 120;
  }
  .mobile-menu .menu-row {
    display: block;
    width: 100%;
    text-decoration: none;
  }
  .mobile-menu .menu-row.active {
    color: var(--color-accent);
    background: var(--color-bg-deep);
  }
}

@media (max-width: 480px) {
  .topbar {
    padding: 0 12px;
  }
  .brand {
    gap: 8px;
  }
  .brand-name {
    font-size: 17px;
  }
  .actions {
    gap: 2px;
  }
}
</style>
