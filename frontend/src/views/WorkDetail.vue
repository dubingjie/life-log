<script setup>
// 作品详情入口：按设置里的「布景」渲染案头版或册页版
import { computed } from 'vue'

import { useThemeStore } from '../stores/theme'
import WorkDetailClassic from './WorkDetailClassic.vue'
import WorkDetailDesk from './WorkDetailDesk.vue'

const themeStore = useThemeStore()
const isDesk = computed(() => themeStore.homeStyle === 'desk')
</script>

<template>
  <WorkDetailDesk v-if="isDesk" />
  <WorkDetailClassic v-else />
</template>
