<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { recordApi } from '../api'
import { formatDateLabel, renderMarkdown } from '../utils/format'

const route = useRoute()
const router = useRouter()

const record = ref(null)
const loading = ref(true)
const moreOpen = ref(false)
const lightboxIndex = ref(-1)
const showBackTop = ref(false)

const renderedContent = computed(() => renderMarkdown(record.value?.content))
const displayTitle = computed(() => {
  if (!record.value) return ''
  if (record.value.title) return record.value.title
  const plain = record.value.content.replace(/[#>*`\-\[\]()!]/g, '').trim()
  return plain.slice(0, 24) || '无题'
})

async function load() {
  loading.value = true
  try {
    record.value = await recordApi.detail(route.params.id)
  } catch (err) {
    if (err?.code === 40401) router.replace('/')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  load()
  window.addEventListener('keydown', onKeydown)
  window.addEventListener('scroll', onScroll, { passive: true })
})
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  window.removeEventListener('scroll', onScroll)
})

function onScroll() {
  showBackTop.value = window.scrollY > window.innerHeight * 0.4
}

function onKeydown(e) {
  if (lightboxIndex.value < 0) return
  if (e.key === 'Escape') lightboxIndex.value = -1
  if (e.key === 'ArrowLeft') prevPhoto()
  if (e.key === 'ArrowRight') nextPhoto()
}

function prevPhoto() {
  if (!record.value?.photos.length) return
  lightboxIndex.value =
    (lightboxIndex.value - 1 + record.value.photos.length) % record.value.photos.length
}
function nextPhoto() {
  if (!record.value?.photos.length) return
  lightboxIndex.value = (lightboxIndex.value + 1) % record.value.photos.length
}

function goEdit() {
  moreOpen.value = false
  router.push(`/write/${record.value.id}`)
}

async function togglePin() {
  moreOpen.value = false
  await recordApi.update(record.value.id, { is_pinned: !record.value.is_pinned })
  record.value.is_pinned = !record.value.is_pinned
}

async function doDelete() {
  moreOpen.value = false
  if (!window.confirm('这条记录会进回收站，30 天内可以恢复。确定删除吗？')) return
  await recordApi.remove(record.value.id)
  router.replace('/timeline')
}

function goLink(link) {
  if (link.target_type === 'wish') router.push('/growth')
  else router.push(`/works/${link.target_id}`)
}

function backTop() {
  window.scrollTo({ top: 0, behavior: 'smooth' })
}
</script>

<template>
  <div v-if="!loading && record" class="detail-page">
    <div class="top-row">
      <span class="back" @click="router.push('/timeline')">← 返回时间线</span>
      <div class="more-wrap">
        <button class="more-btn" @click="moreOpen = !moreOpen">⋯ 更多</button>
        <transition name="fade">
          <div v-if="moreOpen" class="more-menu" @mouseleave="moreOpen = false">
            <button class="menu-row" @click="goEdit">编辑</button>
            <button class="menu-row" @click="togglePin">
              {{ record.is_pinned ? '取消置顶' : '置顶' }}
            </button>
            <div class="menu-divider" />
            <button class="menu-row danger" @click="doDelete">删除</button>
          </div>
        </transition>
      </div>
    </div>

    <article class="paper-page">
      <!-- A 元信息 -->
      <div class="meta-row">
        <time class="mono">{{ formatDateLabel(record.created_at) }}</time>
        <span v-if="record.category" class="cat-stamp" :style="{ '--cat-color': record.category.color }">
          {{ record.category.name }}
        </span>
        <span v-if="record.mood" class="meta-item">{{ record.mood }}</span>
        <span v-if="record.location" class="meta-item">📍 {{ record.location }}</span>
        <span v-if="record.is_pinned" class="meta-item pin">置顶</span>
      </div>

      <!-- B 标题 -->
      <h1 class="detail-title serif" @click="goEdit">{{ displayTitle }}</h1>

      <!-- C 正文 -->
      <div class="detail-content" v-html="renderedContent" />

      <!-- 图片 -->
      <div v-if="record.photos.length" class="photo-list">
        <div
          v-for="(p, i) in record.photos"
          :key="p.id"
          class="photo-frame detail-photo"
          @click="lightboxIndex = i"
        >
          <img :src="p.medium_path" :width="p.width" :height="p.height" loading="lazy" alt="" />
        </div>
      </div>

      <!-- D 底部 -->
      <div v-if="record.tags.length || record.links.length" class="foot-block">
        <div v-if="record.tags.length" class="tag-row">
          <span v-for="t in record.tags" :key="t.id" class="tag-chip">{{ t.name }}</span>
        </div>
        <p v-for="l in record.links" :key="l.target_type + l.target_id" class="link-row" @click="goLink(l)">
          这条记录关联了：{{ l.target_type === 'wish' ? '愿望' : '作品' }}『{{ l.title }}』 →
        </p>
      </div>
    </article>

    <!-- E 前后导航 -->
    <div class="prev-next">
      <button
        class="pn-card"
        :disabled="!record.prev_id"
        @click="record.prev_id && router.push(`/records/${record.prev_id}`)"
      >
        <span class="pn-dir">← 上一条</span>
      </button>
      <button
        class="pn-card right"
        :disabled="!record.next_id"
        @click="record.next_id && router.push(`/records/${record.next_id}`)"
      >
        <span class="pn-dir">下一条 →</span>
      </button>
    </div>

    <button v-if="showBackTop" class="back-top" @click="backTop">回到顶部</button>

    <!-- 大图浏览 -->
    <transition name="fade">
      <div v-if="lightboxIndex >= 0" class="lightbox" @click.self="lightboxIndex = -1">
        <button class="lb-btn prev" @click="prevPhoto">←</button>
        <img
          class="lb-img"
          :src="record.photos[lightboxIndex].medium_path"
          alt=""
          @click.stop
        />
        <button class="lb-btn next" @click="nextPhoto">→</button>
        <button class="lb-close" @click="lightboxIndex = -1">×</button>
      </div>
    </transition>
  </div>
</template>

<style scoped>
.detail-page {
  max-width: 760px;
  margin: 0 auto;
}

.top-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 32px;
}
.back {
  color: var(--color-text-2);
  cursor: pointer;
  font-size: 14px;
}
.back:hover {
  color: var(--color-text);
}
.more-wrap {
  position: relative;
}
.more-btn {
  border: none;
  background: transparent;
  color: var(--color-text-2);
  font-size: 14px;
}
.more-btn:hover {
  color: var(--color-text);
}
.more-menu {
  position: absolute;
  right: 0;
  top: 32px;
  width: 140px;
  background: var(--color-card);
  border: 1px solid var(--color-line);
  border-radius: 8px;
  padding: 8px;
  display: flex;
  flex-direction: column;
  z-index: 60;
  box-shadow: 0 4px 16px rgba(58, 50, 41, 0.1);
}
.menu-row {
  border: none;
  background: transparent;
  text-align: left;
  padding: 8px 12px;
  font-size: 14px;
  color: var(--color-text);
  border-radius: 6px;
}
.menu-row:hover {
  background: var(--color-bg-deep);
}
.menu-row.danger {
  color: var(--color-accent);
}
.menu-divider {
  height: 1px;
  background: var(--color-line);
  margin: 6px 4px;
}

.meta-row {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
  font-size: 13px;
  color: var(--color-text-2);
  margin-bottom: 20px;
}
.cat-stamp {
  border: 1px solid var(--cat-color);
  color: var(--cat-color);
  padding: 2px 10px;
  font-size: 12px;
  letter-spacing: 0.1em;
  border-radius: 2px;
}
.meta-item.pin {
  color: var(--color-accent);
}

.detail-title {
  font-size: 36px;
  line-height: 1.4;
  margin-bottom: 32px;
  cursor: text;
}

.detail-content {
  font-size: 16px;
  line-height: 1.9;
}
.detail-content :deep(p) {
  margin-bottom: 20px;
}
.detail-content :deep(h1),
.detail-content :deep(h2),
.detail-content :deep(h3) {
  font-family: var(--font-serif);
  margin: 32px 0 16px;
}
.detail-content :deep(blockquote) {
  border-left: 2px solid var(--color-accent);
  padding-left: 16px;
  color: var(--color-text-2);
  margin: 20px 0;
}
.detail-content :deep(code) {
  font-family: var(--font-mono);
  font-size: 0.9em;
  background: var(--color-bg-deep);
  padding: 2px 6px;
  border-radius: 4px;
}
.detail-content :deep(pre) {
  background: var(--color-bg-deep);
  padding: 16px;
  border-radius: 8px;
  overflow-x: auto;
}
.detail-content :deep(pre code) {
  background: none;
  padding: 0;
}
.detail-content :deep(img) {
  max-width: 100%;
}

.photo-list {
  display: flex;
  flex-direction: column;
  gap: 24px;
  margin-top: 32px;
}
.detail-photo {
  cursor: zoom-in;
}
.detail-photo img {
  width: 100%;
  height: auto;
}

.foot-block {
  margin-top: 48px;
  padding-top: 24px;
  border-top: 1px dashed var(--color-line);
}
.tag-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 12px;
}
.tag-chip {
  border: 1px solid var(--color-line);
  color: var(--color-text-2);
  padding: 3px 10px;
  font-size: 12px;
  border-radius: 2px;
}
.link-row {
  font-size: 13px;
  color: var(--color-text-2);
  cursor: pointer;
}
.link-row:hover {
  color: var(--color-accent);
}

.prev-next {
  display: flex;
  gap: 24px;
  margin-top: 48px;
}
.pn-card {
  flex: 1;
  border: 1px solid var(--color-line);
  background: var(--color-card);
  border-radius: var(--radius-card);
  padding: 20px 24px;
  font-size: 14px;
  color: var(--color-text);
  text-align: left;
  transition: background 0.16s ease;
}
.pn-card.right {
  text-align: right;
}
.pn-card:hover:not(:disabled) {
  background: var(--color-bg-deep);
}
.pn-card:disabled {
  opacity: 0.4;
  cursor: default;
}

.back-top {
  position: fixed;
  right: 96px;
  bottom: 56px;
  border: 1px solid var(--color-line);
  background: var(--color-card);
  color: var(--color-text-2);
  font-size: 12px;
  padding: 8px 14px;
  border-radius: 8px;
  z-index: 90;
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
.lb-img {
  max-width: 86vw;
  max-height: 86vh;
  border: 6px solid var(--color-photo-white);
  border-radius: 2px;
  box-shadow: 0 8px 32px rgba(58, 50, 41, 0.2);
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
</style>
