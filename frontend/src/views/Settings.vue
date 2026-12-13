<script setup>
// 设置入口：按设置里的「布景」渲染案头版或册页版
import { computed } from 'vue'

import { useThemeStore } from '../stores/theme'
import SettingsClassic from './SettingsClassic.vue'
import SettingsDesk from './SettingsDesk.vue'

const themeStore = useThemeStore()
const isDesk = computed(() => themeStore.homeStyle === 'desk')
</script>

<template>
  <SettingsDesk v-if="isDesk" />
  <SettingsClassic v-else />
</template>
