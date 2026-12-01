<script setup>
// 时间线入口：按布景渲染案头版或册页版
import { computed } from 'vue'

import { useThemeStore } from '../stores/theme'
import TimelineClassic from './TimelineClassic.vue'
import TimelineDesk from './TimelineDesk.vue'

const themeStore = useThemeStore()
const isDesk = computed(() => themeStore.homeStyle === 'desk')
</script>

<template>
  <TimelineDesk v-if="isDesk" />
  <TimelineClassic v-else />
</template>
