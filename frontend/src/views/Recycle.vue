<script setup>
// 回收站入口：按设置里的「布景」渲染案头版或册页版
import { computed } from 'vue'

import { useThemeStore } from '../stores/theme'
import RecycleClassic from './RecycleClassic.vue'
import RecycleDesk from './RecycleDesk.vue'

const themeStore = useThemeStore()
const isDesk = computed(() => themeStore.homeStyle === 'desk')
</script>

<template>
  <RecycleDesk v-if="isDesk" />
  <RecycleClassic v-else />
</template>
