<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()
const open = ref(false)

// 写记录页隐藏「＋」
const hidden = computed(() => route.path.startsWith('/write'))

const MENU = [
  { label: '写一篇日记', icon: '✎', to: '/write' },
  { label: '记一句话', icon: '〝', to: '/write?type=1' },
  { label: '加一张照片', icon: '▣', to: '/gallery?upload=1' },
  { label: '记录作品进度', icon: '◇', to: '/write?type=3' },
]

function go(to) {
  open.value = false
  router.push(to)
}
</script>

<template>
  <div v-if="!hidden" class="fab-wrap">
    <transition name="fade">
      <div v-if="open" class="fab-menu" @mouseleave="open = false">
        <button v-for="m in MENU" :key="m.label" class="menu-row" @click="go(m.to)">
          <span class="menu-icon">{{ m.icon }}</span>
          {{ m.label }}
        </button>
      </div>
    </transition>
    <button class="fab" :class="{ open }" title="快速记录" @click="open = !open">＋</button>
  </div>
</template>

<style scoped>
.fab-wrap {
  position: fixed;
  right: 32px;
  bottom: 56px;
  z-index: 120;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 12px;
}

.fab {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  border: none;
  background: var(--cat-growth);
  color: var(--color-photo-white);
  font-size: 24px;
  line-height: 1;
  box-shadow: 0 4px 12px rgba(58, 50, 41, 0.18);
  transition: transform 0.2s ease;
}
.fab:hover {
  transform: scale(1.06);
}
.fab.open {
  transform: rotate(45deg);
}

.fab-menu {
  width: 200px;
  background: var(--color-card);
  border: 1px solid var(--color-line);
  border-radius: 8px;
  padding: 8px;
  display: flex;
  flex-direction: column;
}
.menu-row {
  display: flex;
  align-items: center;
  gap: 10px;
  border: none;
  background: transparent;
  padding: 10px 12px;
  font-size: 14px;
  color: var(--color-text);
  border-radius: 6px;
  text-align: left;
  transition: background 0.16s ease;
}
.menu-row:hover {
  background: var(--color-bg-deep);
}
.menu-icon {
  color: var(--color-text-2);
  width: 20px;
  text-align: center;
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.16s ease, transform 0.16s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
  transform: translateY(6px);
}
</style>
