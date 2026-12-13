<script setup>
// P3 记录详情入口：按设置里的「布景」渲染案头版或册页版
import { computed } from 'vue'

import { useThemeStore } from '../stores/theme'
import RecordDetailClassic from './RecordDetailClassic.vue'
import RecordDetailDesk from './RecordDetailDesk.vue'

const themeStore = useThemeStore()
const isDesk = computed(() => themeStore.homeStyle === 'desk')
</script>

<template>
  <RecordDetailDesk v-if="isDesk" />
  <RecordDetailClassic v-else />
</template>
