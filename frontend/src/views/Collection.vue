<script setup>
// P8 收藏馆入口：按设置里的「布景」渲染案头版或册页版
import { computed } from 'vue'

import { useThemeStore } from '../stores/theme'
import CollectionClassic from './CollectionClassic.vue'
import CollectionDesk from './CollectionDesk.vue'

const themeStore = useThemeStore()
const isDesk = computed(() => themeStore.homeStyle === 'desk')
</script>

<template>
  <CollectionDesk v-if="isDesk" />
  <CollectionClassic v-else />
</template>
