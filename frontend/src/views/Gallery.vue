<script setup>
// P5 相册入口：按设置里的「布景」渲染案头版或册页版
import { computed } from 'vue'

import { useThemeStore } from '../stores/theme'
import GalleryClassic from './GalleryClassic.vue'
import GalleryDesk from './GalleryDesk.vue'

const themeStore = useThemeStore()
const isDesk = computed(() => themeStore.homeStyle === 'desk')
</script>

<template>
  <GalleryDesk v-if="isDesk" />
  <GalleryClassic v-else />
</template>
