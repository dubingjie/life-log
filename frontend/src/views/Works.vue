<script setup>
// P6 作品集入口：按设置里的「布景」渲染案头版或册页版
import { computed } from 'vue'

import { useThemeStore } from '../stores/theme'
import WorksClassic from './WorksClassic.vue'
import WorksDesk from './WorksDesk.vue'

const themeStore = useThemeStore()
const isDesk = computed(() => themeStore.homeStyle === 'desk')
</script>

<template>
  <WorksDesk v-if="isDesk" />
  <WorksClassic v-else />
</template>
