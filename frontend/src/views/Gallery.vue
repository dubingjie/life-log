<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { photoApi } from '../api'

const route = useRoute()
const router = useRouter()

const TABS = [
  { key: 'all', label: '全部照片' },
  { key: 'processed', label: '已美化' },
  { key: 'raw', label: '未美化' },
]

const tab = ref('all')
const photos = ref([])
const page = ref(1)
const hasMore = ref(true)
const total = ref(0)
const loading = ref(false)
const lightboxIndex = ref(-1)
const sentinel = ref(null)

let observer = null

const currentPhoto = computed(() => photos.value[lightboxIndex.value])

async function loadMore() {
  if (loading.value || !hasMore.value) return
  loading.value = true
  try {
    const params = { page: page.value, page_size: 30 }
    if (tab.value === 'processed') params.has_processed = true
    if (tab.value === 'raw') params.has_processed = false
    const data = await photoApi.list(params)
    photos.value.push(...data.list)
    total.value = data.total
    hasMore.value = data.has_more
    page.value += 1
  } finally {
    loading.value = false
  }
}

function switchTab(key) {
  if (tab.value === key) return
  tab.value = key
  photos.value = []
  page.value = 1
  hasMore.value = true
  loadMore()
}

onMounted(() => {
  loadMore()
  observer = new IntersectionObserver(
    (entries) => entries[0]?.isIntersecting && loadMore(),
    { rootMargin: '200px' },
  )
  if (sentinel.value) observer.observe(sentinel.value)
  window.addEventListener('keydown', onKeydown)
  if (route.query.upload) fileInput.value?.click()
})

onBeforeUnmount(() => {
  observer?.disconnect()
  window.removeEventListener('keydown', onKeydown)
})

function onKeydown(e) {
  if (lightboxIndex.value < 0) return
  if (e.key === 'Escape') lightboxIndex.value = -1
  if (e.key === 'ArrowLeft' && lightboxIndex.value > 0) lightboxIndex.value -= 1
  if (e.key === 'ArrowRight' && lightboxIndex.value < photos.value.length - 1) lightboxIndex.value += 1
}

const fileInput = ref(null)
async function onPick(e) {
  for (const file of e.target.files) {
    await photoApi.upload(file)
  }
  e.target.value = ''
  photos.value = []
  page.value = 1
  hasMore.value = true
  loadMore()
}

function goRecord(photo) {
  if (photo.record_id) router.push(`/records/${photo.record_id}`)
}
function goStudio(photo) {
  router.push(`/studio/${photo.id}`)
}
</script>

<template>
  <div class="gallery-page">
    <div class="filter-bar">
      <button
        v-for="t in TABS"
        :key="t.key"
        class="filter-tab"
        :class="{ active: tab === t.key }"
        @click="switchTab(t.key)"
      >
        {{ t.label }}
      </button>
      <button class="upload-btn" @click="fileInput?.click()">上传照片</button>
      <input ref="fileInput" type="file" accept=".jpg,.jpeg,.png,.webp" multiple hidden @change="onPick" />
    </div>

    <div v-if="photos.length" class="waterfall">
      <figure
        v-for="(p, i) in photos"
        :key="p.id"
        class="wf-item photo-frame"
        @click="lightboxIndex = i"
      >
        <img :src="p.thumbnail_path" :width="p.width" :height="p.height" loading="lazy" alt="" />
        <figcaption class="wf-info">
          <span class="wf-date mono">{{ p.created_at.slice(5, 16) }}</span>
          <span v-if="p.record_title" class="wf-record">{{ p.record_title }}</span>
          <span class="wf-actions">
            <button v-if="p.record_id" class="wf-btn" @click.stop="goRecord(p)">进记录</button>
            <button class="wf-btn" @click.stop="goStudio(p)">去美化</button>
          </span>
        </figcaption>
        <span v-if="p.processed_path" class="wf-stamp">已美化</span>
      </figure>
    </div>

    <div v-else-if="!loading" class="empty-state">
      <div class="empty-frame">▢</div>
      <p>还没有照片。上传一张，它会自己贴上白边。</p>
      <button class="btn-primary" @click="fileInput?.click()">上传第一张</button>
    </div>

    <p class="load-status">
      <template v-if="loading">正在加载…</template>
      <template v-else-if="photos.length">已加载 {{ photos.length }} / {{ total }} 张</template>
    </p>
    <div ref="sentinel" class="sentinel" />

    <!-- 大图浏览层 -->
    <transition name="fade">
      <div v-if="currentPhoto" class="lightbox" @click.self="lightboxIndex = -1">
        <button
          class="lb-btn prev"
          :disabled="lightboxIndex === 0"
          @click="lightboxIndex -= 1"
        >←</button>
        <div class="lb-body" @click.stop>
          <img class="lb-img" :src="currentPhoto.medium_path" alt="" />
          <div class="lb-info">
            <span class="mono">{{ currentPhoto.created_at }}</span>
            <span v-if="currentPhoto.record_title">来自『{{ currentPhoto.record_title }}』</span>
            <span v-if="currentPhoto.processed_path" class="lb-stamp">已美化</span>
            <button class="lb-studio" @click="goStudio(currentPhoto)">去美化</button>
          </div>
        </div>
        <button
          class="lb-btn next"
          :disabled="lightboxIndex >= photos.length - 1"
          @click="lightboxIndex += 1"
        >→</button>
        <button class="lb-close" @click="lightboxIndex = -1">×</button>
      </div>
    </transition>
  </div>
</template>

<style scoped>
.filter-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 32px;
}
.filter-tab {
  border: 1px solid var(--color-line);
  background: transparent;
  color: var(--color-text-2);
  padding: 6px 16px;
  font-size: 14px;
  font-family: var(--font-body);
  border-radius: 2px;
  transition: all 0.16s ease;
}
.filter-tab.active {
  background: var(--color-accent);
  border-color: var(--color-accent);
  color: var(--color-photo-white);
}
.upload-btn {
  margin-left: auto;
  border: 1px solid var(--color-text-2);
  background: transparent;
  color: var(--color-text);
  padding: 6px 16px;
  font-size: 14px;
  border-radius: 8px;
}
.upload-btn:hover {
  background: var(--color-bg-deep);
}

.waterfall {
  columns: 4 220px;
  column-gap: 16px;
}
.wf-item {
  position: relative;
  break-inside: avoid;
  margin-bottom: 16px;
  cursor: zoom-in;
  overflow: hidden;
}
.wf-item img {
  width: 100%;
  height: auto;
  transition: transform 0.24s ease;
}
.wf-item:hover img {
  transform: scale(1.03);
}
.wf-info {
  position: absolute;
  left: 6px;
  right: 6px;
  bottom: 6px;
  padding: 24px 10px 8px;
  background: linear-gradient(transparent, rgba(58, 50, 41, 0.55));
  color: #fffdf8;
  font-size: 12px;
  display: flex;
  flex-direction: column;
  gap: 2px;
  opacity: 0;
  transition: opacity 0.2s ease;
}
.wf-item:hover .wf-info {
  opacity: 1;
}
.wf-record {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.wf-actions {
  display: flex;
  gap: 8px;
  margin-top: 6px;
}
.wf-btn {
  border: 1px solid rgba(255, 253, 248, 0.7);
  background: transparent;
  color: #fffdf8;
  font-size: 11px;
  padding: 2px 10px;
  border-radius: 2px;
}
.wf-btn:hover {
  background: rgba(255, 253, 248, 0.2);
}
.wf-stamp {
  position: absolute;
  top: 12px;
  right: -2px;
  background: var(--color-accent);
  color: #fffdf8;
  font-size: 11px;
  padding: 2px 8px;
  transform: rotate(3deg);
}

.empty-state {
  text-align: center;
  padding: 96px 0;
  color: var(--color-text-2);
}
.empty-frame {
  font-size: 64px;
  color: var(--color-line);
  margin-bottom: 16px;
}
.empty-state p {
  margin-bottom: 24px;
}
.btn-primary {
  border: none;
  border-radius: 8px;
  background: var(--color-accent);
  color: var(--color-photo-white);
  padding: 10px 32px;
  font-size: 15px;
  font-family: var(--font-serif);
}

.load-status {
  text-align: center;
  font-size: 12px;
  color: var(--color-text-2);
  padding: 24px 0;
}
.sentinel {
  height: 1px;
}

.lightbox {
  position: fixed;
  inset: 0;
  background: var(--color-mask);
  backdrop-filter: blur(4px);
  z-index: 200;
  display: flex;
  align-items: center;
  justify-content: center;
}
.lb-body {
  max-width: 86vw;
}
.lb-img {
  max-width: 86vw;
  max-height: 78vh;
  border: 6px solid var(--color-photo-white);
  border-radius: 2px;
  box-shadow: 0 8px 32px rgba(58, 50, 41, 0.2);
  display: block;
}
.lb-info {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 12px 4px;
  font-size: 13px;
  color: var(--color-text);
}
.lb-stamp {
  color: var(--color-accent);
}
.lb-studio {
  margin-left: auto;
  border: none;
  border-radius: 8px;
  background: var(--color-accent);
  color: var(--color-photo-white);
  font-size: 13px;
  padding: 6px 16px;
}
.lb-btn {
  position: absolute;
  top: 50%;
  transform: translateY(-50%);
  width: 44px;
  height: 44px;
  border-radius: 50%;
  border: 1px solid var(--color-line);
  background: var(--color-card);
  color: var(--color-text);
  font-size: 18px;
}
.lb-btn:disabled {
  opacity: 0.35;
  cursor: default;
}
.lb-btn.prev {
  left: 32px;
}
.lb-btn.next {
  right: 32px;
}
.lb-close {
  position: absolute;
  top: 24px;
  right: 32px;
  width: 40px;
  height: 40px;
  border-radius: 50%;
  border: 1px solid var(--color-line);
  background: var(--color-card);
  color: var(--color-text);
  font-size: 20px;
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

@media (max-width: 768px) {
  .waterfall {
    columns: 2 140px;
  }
}
</style>
