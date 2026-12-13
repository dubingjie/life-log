<script setup>
// P4 写记录入口：按设置里的「布景」渲染案头版或册页版
import { computed } from 'vue'

import { useThemeStore } from '../stores/theme'
import WriteClassic from './WriteClassic.vue'
import WriteDesk from './WriteDesk.vue'

const themeStore = useThemeStore()
const isDesk = computed(() => themeStore.homeStyle === 'desk')
</script>

<template>
  <WriteDesk v-if="isDesk" />
  <WriteClassic v-else />
</template>
