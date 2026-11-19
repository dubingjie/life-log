<script setup>
// 工作台入口：按设置里的「布景」渲染案头版或册页版（原型图版本 2）
import { computed } from 'vue'

import { useThemeStore } from '../stores/theme'
import DashboardClassic from './DashboardClassic.vue'
import DashboardDesk from './DashboardDesk.vue'

const themeStore = useThemeStore()
const isDesk = computed(() => themeStore.homeStyle === 'desk')
</script>

<template>
  <DashboardDesk v-if="isDesk" />
  <DashboardClassic v-else />
</template>
