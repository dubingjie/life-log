<script setup>
// P5 相册（案头布景）：桌上摊开的拍立得照片墙 —— 原型图 10
// 逻辑与册页版一致，视觉重做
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

// 拍立得摆放角度（确定性伪随机，-2.4° ~ 2.4°）
function polaroidRot(i) {
  return (((i * 53) % 48) - 24) / 10
}
</script>

<template>
  <div class="desk-gallery">
    <!-- 印章式筛选 + 上传 -->
    <div class="filter-bar">
      <button
        v-for="t in TABS"
        :key="t.key"
        class="filter-stamp serif"
        :class="{ active: tab === t.key }"
        @click="switchTab(t.key)"
      >
        {{ t.label }}
      </button>
      <span class="bar-line" />
      <span class="bar-count mono">{{ photos.length }} / {{ total }} 张</span>
      <input ref="fileInput" type="file" accept=".jpg,.jpeg,.png,.webp" multiple hidden @change="onPick" />
    </div>

    <!-- 拍立得瀑布流 -->
    <div v-if="photos.length" class="waterfall">
      <figure
        v-for="(p, i) in photos"
        :key="p.id"
        class="polaroid"
        :style="{ transform: `rotate(${polaroidRot(i)}deg)` }"
        @click="lightboxIndex = i"
      >
        <div class="ph-img-wrap">
          <img :src="p.thumbnail_path" :width="p.width" :height="p.height" loading="lazy" alt="" />
          <span v-if="p.processed_path" class="beauty-stamp">已美化</span>
          <div class="ph-actions">
            <button v-if="p.record_id" class="ph-btn" @click.stop="goRecord(p)">进记录</button>
            <button class="ph-btn" @click.stop="goStudio(p)">去美化</button>
          </div>
        </div>
        <figcaption class="ph-caption">
          <span v-if="p.record_title" class="ph-title">{{ p.record_title }}</span>
          <time class="ph-time">{{ p.created_at.slice(11, 16) }}</time>
        </figcaption>
      </figure>

      <!-- 空白相框：上传入口 -->
      <div class="polaroid upload-frame" @click="fileInput?.click()">
        <span class="frame-tape" />
        <div class="upload-inner">
          <span class="upload-plus">＋</span>
          <span class="upload-hint serif">贴上新照片</span>
        </div>
      </div>
    </div>

    <div v-else-if="!loading" class="empty-state">
      <div class="polaroid upload-frame big" @click="fileInput?.click()">
        <span class="frame-tape" />
        <div class="upload-inner">
          <span class="upload-plus">＋</span>
          <span class="upload-hint serif">还没有照片，贴上第一张</span>
        </div>
      </div>
    </div>

    <p class="load-status">
      <template v-if="loading">正在加载…</template>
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
/* ============ 案头场景：光源左上，投影统一朝右下 ============ */
.desk-gallery {
  margin: -88px -280px -64px -40px;
  padding: 108px 280px 48px 40px;
  min-height: 100vh;
}

/* ============ 印章式筛选条 ============ */
.filter-bar {
  display: flex;
  align-items: center;
  gap: 18px;
  margin-bottom: 30px;
}
.filter-stamp {
  border: 2px dashed rgba(122, 107, 92, 0.55);
  background: transparent;
  color: var(--color-text-2);
  padding: 8px 22px;
  font-size: 17px;
  letter-spacing: 0.14em;
  border-radius: 4px;
  transition: all 0.16s ease;
}
.filter-stamp:hover {
  border-color: rgba(166, 92, 65, 0.6);
  color: #a65c41;
}
.filter-stamp.active {
  border: 2px solid #a65c41;
  color: #a65c41;
  box-shadow:
    2px 3px 6px rgba(30, 15, 8, 0.18),
    inset 0 0 0 1px rgba(166, 92, 65, 0.3);
  background: rgba(244, 238, 225, 0.55);
  transform: rotate(-1deg);
}
.bar-line {
  flex: 1;
  border-bottom: 1px solid rgba(122, 107, 92, 0.35);
}
.bar-count {
  font-size: 13px;
  color: var(--color-text-2);
}

/* ============ 拍立得瀑布流 ============ */
.waterfall {
  columns: 5 200px;
  column-gap: 26px;
}
.polaroid {
  position: relative;
  break-inside: avoid;
  margin-bottom: 26px;
  background: #fdfaf3;
  padding: 10px 10px 0;
  cursor: zoom-in;
  box-shadow:
    8px 12px 22px rgba(12, 8, 4, 0.35),
    3px 4px 8px rgba(12, 8, 4, 0.25),
    inset 0 0 0 1px rgba(120, 100, 70, 0.1);
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}
.polaroid:hover {
  transform: rotate(0deg) translateY(-4px) scale(1.02) !important;
  box-shadow:
    12px 18px 32px rgba(12, 8, 4, 0.42),
    4px 6px 12px rgba(12, 8, 4, 0.28);
}
.ph-img-wrap {
  position: relative;
  overflow: hidden;
  box-shadow: inset 0 0 0 1px rgba(60, 45, 30, 0.15);
}
.ph-img-wrap img {
  width: 100%;
  height: auto;
  display: block;
}
.ph-caption {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
  padding: 8px 4px 10px;
}
.ph-title {
  font-size: 12px;
  color: var(--color-text-2);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.ph-time {
  margin-left: auto;
  font-size: 15px;
  color: #6b5d49;
  font-family: var(--font-serif);
  letter-spacing: 0.04em;
}

/* 已美化小红章 */
.beauty-stamp {
  position: absolute;
  top: 10px;
  right: 10px;
  background: #a65c41;
  color: #fdf6e6;
  font-size: 11px;
  padding: 2px 8px;
  transform: rotate(4deg);
  box-shadow: 2px 3px 5px rgba(30, 15, 8, 0.35);
}

/* 悬停操作 */
.ph-actions {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  justify-content: center;
  gap: 10px;
  padding: 26px 10px 10px;
  background: linear-gradient(transparent, rgba(40, 30, 20, 0.55));
  opacity: 0;
  transition: opacity 0.2s ease;
}
.polaroid:hover .ph-actions {
  opacity: 1;
}
.ph-btn {
  border: 1px solid rgba(253, 246, 230, 0.85);
  background: rgba(40, 30, 20, 0.3);
  color: #fdf6e6;
  font-size: 12px;
  padding: 3px 12px;
  border-radius: 3px;
}
.ph-btn:hover {
  background: rgba(253, 246, 230, 0.25);
}

/* 空白相框：上传入口 */
.upload-frame {
  cursor: pointer;
  padding: 10px 10px 10px;
  transform: rotate(1.2deg);
}
.upload-frame.big {
  width: 280px;
  margin: 0 auto;
}
.frame-tape {
  position: absolute;
  width: 72px;
  height: 22px;
  top: -11px;
  left: 50%;
  transform: translateX(-50%) rotate(-3deg);
  background: url(/textures/tape.png) center / 100% 100%;
  filter: drop-shadow(2px 3px 2px rgba(10, 6, 3, 0.3));
  z-index: 2;
}
.upload-inner {
  aspect-ratio: 4 / 3;
  border: 1.5px dashed rgba(122, 107, 92, 0.55);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: var(--color-text-2);
}
.upload-frame:hover .upload-inner {
  border-color: #a65c41;
  color: #a65c41;
}
.upload-plus {
  font-size: 30px;
}
.upload-hint {
  font-size: 14px;
  letter-spacing: 0.06em;
}

.empty-state {
  padding: 72px 0;
  text-align: center;
}
.load-status {
  text-align: center;
  font-size: 12px;
  color: var(--color-text-2);
  padding: 20px 0;
}
.sentinel {
  height: 1px;
}

/* ============ 大图浏览 ============ */
.lightbox {
  position: fixed;
  inset: 0;
  background: rgba(30, 22, 14, 0.82);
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
  border: 8px solid #fdfaf3;
  border-radius: 2px;
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.5);
  display: block;
}
.lb-info {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 12px 4px;
  font-size: 13px;
  color: #efe7d3;
}
.lb-stamp {
  color: #d4886d;
}
.lb-studio {
  margin-left: auto;
  border: none;
  border-radius: 4px;
  background: #a65c41;
  color: #fdf6e6;
  font-size: 13px;
  padding: 6px 16px;
  box-shadow:
    2px 4px 8px rgba(0, 0, 0, 0.35),
    inset 0 1px 0 rgba(255, 220, 190, 0.3);
}
.lb-btn {
  position: absolute;
  top: 50%;
  transform: translateY(-50%);
  width: 44px;
  height: 44px;
  border-radius: 50%;
  border: none;
  background: radial-gradient(circle at 35% 28%, #d4ad74, #8a6a42 55%, #5f4628);
  color: #fdf6e6;
  font-size: 18px;
  box-shadow:
    3px 5px 10px rgba(10, 6, 3, 0.5),
    inset 0 2px 2px rgba(255, 235, 200, 0.35);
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
  border: none;
  background: radial-gradient(circle at 35% 28%, #d4ad74, #8a6a42 55%, #5f4628);
  color: #fdf6e6;
  font-size: 20px;
  box-shadow:
    3px 5px 10px rgba(10, 6, 3, 0.5),
    inset 0 2px 2px rgba(255, 235, 200, 0.35);
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

@media (max-width: 1280px) {
  .desk-gallery {
    margin: -88px -64px -64px -40px;
    padding: 108px 64px 48px 40px;
  }
}
@media (max-width: 1024px) {
  .desk-gallery {
    margin: -88px -20px -64px;
    padding: 108px 20px 48px;
  }
}
@media (max-width: 768px) {
  .waterfall {
    columns: 2 140px;
  }
}
</style>
