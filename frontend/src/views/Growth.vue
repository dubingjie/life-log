<script setup>
// P9 目标与成长入口：按设置里的「布景」渲染案头版或册页版
import { computed } from 'vue'

import { useThemeStore } from '../stores/theme'
import GrowthClassic from './GrowthClassic.vue'
import GrowthDesk from './GrowthDesk.vue'

const themeStore = useThemeStore()
const isDesk = computed(() => themeStore.homeStyle === 'desk')
</script>

<template>
  <GrowthDesk v-if="isDesk" />
  <GrowthClassic v-else />
</template>
