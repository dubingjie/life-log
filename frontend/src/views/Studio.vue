<script setup>
// 美化工坊入口：按设置里的「布景」渲染案头版或册页版
import { computed } from 'vue'

import { useThemeStore } from '../stores/theme'
import StudioClassic from './StudioClassic.vue'
import StudioDesk from './StudioDesk.vue'

const themeStore = useThemeStore()
const isDesk = computed(() => themeStore.homeStyle === 'desk')
</script>

<template>
  <StudioDesk v-if="isDesk" />
  <StudioClassic v-else />
</template>
