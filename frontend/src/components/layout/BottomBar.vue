<script setup>
// 底栏：矮、安静、信息量小。统计来自 /api/dashboard/summary
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'

import { dashboardApi } from '../../api'
import { useThemeStore } from '../../stores/theme'

const route = useRoute()
const themeStore = useThemeStore()
const summary = ref(null)
const onDesk = computed(() => route.path === '/' && themeStore.homeStyle === 'desk')

onMounted(async () => {
  try {
    summary.value = await dashboardApi.summary()
  } catch {
    // 底栏是装饰性信息，失败时保持占位
  }
})
</script>

<template>
  <footer class="bottombar" :class="{ 'on-desk': onDesk }">
    <span class="stats mono">
      共 {{ summary?.record_count ?? '--' }} 条记录 · {{ summary?.photo_count ?? '--' }} 张照片 ·
      连续记录 {{ summary?.continuous_days ?? '--' }} 天
    </span>
    <span class="backup mono">备份于 {{ summary?.last_backup_at?.slice(0, 10) ?? '--' }}</span>
  </footer>
</template>

<style scoped>
.bottombar {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 40px;
  font-size: 12px;
  color: var(--color-text-2);
  background: color-mix(in srgb, var(--color-bg) 88%, transparent);
  border-top: 1px solid var(--color-line);
  opacity: 0.6;
  transition: opacity 0.2s ease;
  z-index: 100;
}
.bottombar:hover {
  opacity: 1;
}
.bottombar.on-desk {
  background: rgba(224, 210, 180, 0.85);
  border-top-color: rgba(150, 125, 90, 0.35);
  color: rgba(90, 74, 56, 0.85);
}

@media (max-width: 1024px) {
  .bottombar {
    display: none;
  }
}
</style>
