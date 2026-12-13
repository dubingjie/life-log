<script setup>
// P7 归档搜索入口：按设置里的「布景」渲染案头版或册页版
import { computed } from 'vue'

import { useThemeStore } from '../stores/theme'
import ArchiveClassic from './ArchiveClassic.vue'
import ArchiveDesk from './ArchiveDesk.vue'

const themeStore = useThemeStore()
const isDesk = computed(() => themeStore.homeStyle === 'desk')
</script>

<template>
  <ArchiveDesk v-if="isDesk" />
  <ArchiveClassic v-else />
</template>
