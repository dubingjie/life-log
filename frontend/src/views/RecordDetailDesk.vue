<script setup>
// P3 记录详情（案头布景）：一叠档案纸上的记录页 —— 原型图 9
// 逻辑与册页版一致，视觉重做；前后记录卡片会预取日期与封面小图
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

// 前后记录的简卡数据（日期 + 封面小图）
const prevCard = ref(null)
const nextCard = ref(null)

const renderedContent = computed(() => renderMarkdown(record.value?.content))
const displayTitle = computed(() => {
  if (!record.value) return ''
  if (record.value.title) return record.value.title
  const plain = record.value.content.replace(/[#>*`\-\[\]()!]/g, '').trim()
  return plain.slice(0, 24) || '无题'
})

async function load() {
  loading.value = true
  prevCard.value = null
  nextCard.value = null
  try {
    record.value = await recordApi.detail(route.params.id)
    loadSideCards()
  } catch (err) {
    if (err?.code === 40401) router.replace('/')
  } finally {
    loading.value = false
  }
}

// 预取前后记录的日期与封面小图（失败静默，只显示箭头）
async function loadSideCards() {
  const tasks = []
  if (record.value.prev_id) {
    tasks.push(
      recordApi
        .detail(record.value.prev_id)
        .then((d) => {
          prevCard.value = {
            date: d.created_at.slice(0, 10),
            thumb: d.cover?.thumbnail_path || d.photos[0]?.thumbnail_path || '',
          }
        })
        .catch(() => {}),
    )
  }
  if (record.value.next_id) {
    tasks.push(
      recordApi
        .detail(record.value.next_id)
        .then((d) => {
          nextCard.value = {
            date: d.created_at.slice(0, 10),
            thumb: d.cover?.thumbnail_path || d.photos[0]?.thumbnail_path || '',
          }
        })
        .catch(() => {}),
    )
  }
  await Promise.all(tasks)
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

// 拍立得的摆放角度（确定性伪随机）
function polaroidStyle(i) {
  const rot = (((i * 37) % 12) - 6) / 1.5
  return { transform: `rotate(${rot}deg)` }
}
</script>

<template>
  <div v-if="!loading && record" class="desk-detail">
    <!-- 一叠档案纸：下层露边的纸 + 主纸 -->
    <div class="paper-stack">
      <div class="sheet-under s1" />
      <div class="sheet-under s2" />
      <span class="side-tape left" />
      <span class="side-tape right" />

      <article class="sheet-main">
        <!-- 顶行：返回 / 更多 -->
        <div class="top-row">
          <span class="back" @click="router.push('/timeline')">← 返回时间线</span>
          <div class="more-wrap">
            <button class="more-btn" @click="moreOpen = !moreOpen">•••</button>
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

        <!-- 元信息行 -->
        <div class="meta-row">
          <time class="mono">{{ formatDateLabel(record.created_at) }}</time>
          <span
            v-if="record.category"
            class="cat-stamp"
            :style="{ '--cat-color': record.category.color }"
          >
            {{ record.category.name }}
          </span>
          <span v-if="record.mood" class="meta-item">{{ record.mood }}</span>
          <span v-if="record.location" class="meta-item">📍 {{ record.location }}</span>
          <span v-if="record.is_pinned" class="meta-item pin">置顶</span>
        </div>

        <!-- 标题 -->
        <h1 class="detail-title serif" @click="goEdit">{{ displayTitle }}</h1>

        <!-- 正文 -->
        <div class="detail-content" v-html="renderedContent" />

        <!-- 拍立得照片：错落叠放 -->
        <div v-if="record.photos.length" class="polaroids">
          <div
            v-for="(p, i) in record.photos"
            :key="p.id"
            class="polaroid"
            :style="polaroidStyle(i)"
            @click="lightboxIndex = i"
          >
            <img :src="p.medium_path" loading="lazy" alt="" />
          </div>
        </div>

        <!-- 行李牌标签 + 关联 -->
        <div v-if="record.tags.length || record.links.length" class="foot-block">
          <div v-if="record.tags.length" class="tag-row">
            <span v-for="t in record.tags" :key="t.id" class="luggage-tag">{{ t.name }}</span>
          </div>
          <p
            v-for="l in record.links"
            :key="l.target_type + l.target_id"
            class="link-row"
            @click="goLink(l)"
          >
            这条记录关联了：{{ l.target_type === 'wish' ? '愿望' : '作品' }}『{{ l.title }}』 →
          </p>
        </div>

        <!-- 前后记录：两条贴胶带的小卡 -->
        <div class="prev-next">
          <button
            class="pn-card"
            :disabled="!record.prev_id"
            @click="record.prev_id && router.push(`/records/${record.prev_id}`)"
          >
            <span class="pn-arrow">‹</span>
            <img v-if="prevCard?.thumb" class="pn-thumb" :src="prevCard.thumb" alt="" />
            <span v-else class="pn-thumb empty" />
            <span class="pn-date mono">{{ prevCard?.date || '上一条' }}</span>
          </button>
          <button
            class="pn-card right"
            :disabled="!record.next_id"
            @click="record.next_id && router.push(`/records/${record.next_id}`)"
          >
            <span class="pn-date mono">{{ nextCard?.date || '下一条' }}</span>
            <img v-if="nextCard?.thumb" class="pn-thumb" :src="nextCard.thumb" alt="" />
            <span v-else class="pn-thumb empty" />
            <span class="pn-arrow">›</span>
          </button>
        </div>
      </article>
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
/* ============ 案头场景：光源左上，投影统一朝右下 ============ */
.desk-detail {
  padding: 24px 0 48px;
}

/* ============ 纸叠 ============ */
.paper-stack {
  position: relative;
  max-width: 860px;
  margin: 0 auto;
  filter: drop-shadow(14px 22px 36px rgba(12, 8, 4, 0.4));
}
.sheet-under {
  position: absolute;
  inset: 0;
  background: linear-gradient(160deg, #efe8d6, #e2d9c2);
  border-radius: 4px;
}
.sheet-under.s1 {
  transform: rotate(1.4deg) translate(8px, 6px);
  background: linear-gradient(160deg, #ece4d0, #ded4bc);
}
.sheet-under.s2 {
  transform: rotate(-1.8deg) translate(-9px, 4px);
}

/* 两侧贴着的胶带 */
.side-tape {
  position: absolute;
  width: 30px;
  height: 86px;
  top: 42%;
  background: url(/textures/tape.png) center / 100% 100%;
  filter: drop-shadow(2px 3px 2px rgba(10, 6, 3, 0.3));
  z-index: 3;
  pointer-events: none;
}
.side-tape.left {
  left: -14px;
  transform: rotate(88deg);
}
.side-tape.right {
  right: -14px;
  transform: rotate(-88deg);
}

.sheet-main {
  position: relative;
  background:
    repeating-linear-gradient(
      180deg,
      transparent 0,
      transparent 35px,
      rgba(122, 107, 92, 0.16) 35px,
      rgba(122, 107, 92, 0.16) 36px
    ),
    url(/textures/card-paper.jpg) center / cover;
  background-position: 0 130px, center;
  border-radius: 4px;
  padding: 40px 56px 44px;
  transform: rotate(0.3deg);
  z-index: 2;
  box-shadow: inset 0 0 0 1px rgba(120, 100, 70, 0.12);
}
/* 纸张厚度 */
.sheet-main::before {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: 4px;
  box-shadow:
    inset -3px -4px 0 rgba(150, 130, 96, 0.2),
    inset 2px 2px 0 rgba(255, 255, 255, 0.45);
  pointer-events: none;
}

/* ============ 顶行 ============ */
.top-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 26px;
  padding-bottom: 16px;
  border-bottom: 1px solid rgba(122, 107, 92, 0.35);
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
  font-size: 16px;
  letter-spacing: 0.1em;
}
.more-btn:hover {
  color: var(--color-text);
}
.more-menu {
  position: absolute;
  right: 0;
  top: 32px;
  width: 140px;
  background: url(/textures/card-paper.jpg) center / cover;
  border-radius: 8px;
  padding: 8px;
  display: flex;
  flex-direction: column;
  z-index: 60;
  box-shadow: 8px 12px 24px rgba(12, 8, 4, 0.35);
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
  background: rgba(122, 107, 92, 0.14);
}
.menu-row.danger {
  color: #a65c41;
}
.menu-divider {
  height: 1px;
  background: rgba(122, 107, 92, 0.35);
  margin: 6px 4px;
}

/* ============ 元信息 ============ */
.meta-row {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
  font-size: 13px;
  color: var(--color-text-2);
  margin-bottom: 22px;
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
  color: #a65c41;
}

/* ============ 标题 / 正文 ============ */
.detail-title {
  font-size: 38px;
  line-height: 1.4;
  margin-bottom: 30px;
  cursor: text;
  color: #4a3f30;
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
  border-left: 2px solid #a65c41;
  padding-left: 16px;
  color: var(--color-text-2);
  margin: 20px 0;
}
.detail-content :deep(code) {
  font-family: var(--font-mono);
  font-size: 0.9em;
  background: rgba(122, 107, 92, 0.12);
  padding: 2px 6px;
  border-radius: 4px;
}
.detail-content :deep(pre) {
  background: rgba(122, 107, 92, 0.14);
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

/* ============ 拍立得 ============ */
.polaroids {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 36px;
}
.polaroid {
  width: 46%;
  min-width: 240px;
  background: #fdfaf3;
  padding: 12px 12px 34px;
  cursor: zoom-in;
  box-shadow:
    8px 12px 22px rgba(12, 8, 4, 0.38),
    inset 0 0 0 1px rgba(120, 100, 70, 0.1);
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}
.polaroid:nth-child(even) {
  margin-top: 24px;
}
.polaroid:hover {
  transform: rotate(0deg) scale(1.02) !important;
  box-shadow:
    12px 18px 32px rgba(12, 8, 4, 0.45),
    inset 0 0 0 1px rgba(120, 100, 70, 0.1);
}
.polaroid img {
  width: 100%;
  height: auto;
  display: block;
  box-shadow: inset 0 0 0 1px rgba(60, 45, 30, 0.15);
}

/* ============ 行李牌标签 ============ */
.foot-block {
  margin-top: 44px;
  padding-top: 22px;
  border-top: 1px dashed rgba(122, 107, 92, 0.45);
}
.tag-row {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 14px;
}
.luggage-tag {
  position: relative;
  padding: 8px 14px 6px;
  background: linear-gradient(160deg, #e9dfc8, #dcd1b6);
  border: 1px solid rgba(122, 107, 92, 0.4);
  border-radius: 3px;
  color: var(--color-text);
  font-size: 12px;
  letter-spacing: 0.06em;
  box-shadow: 2px 3px 5px rgba(12, 8, 4, 0.22);
}
.luggage-tag::before {
  content: '';
  position: absolute;
  top: 3px;
  left: 50%;
  transform: translateX(-50%);
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: rgba(122, 107, 92, 0.35);
  box-shadow: inset 0 1px 1px rgba(60, 45, 30, 0.3);
}
.link-row {
  font-size: 13px;
  color: var(--color-text-2);
  cursor: pointer;
}
.link-row:hover {
  color: #a65c41;
}

/* ============ 前后记录 ============ */
.prev-next {
  display: flex;
  gap: 24px;
  margin-top: 44px;
}
.pn-card {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 14px;
  border: none;
  background: linear-gradient(160deg, #efe7d3, #e3d9bf);
  border-radius: 4px;
  padding: 14px 18px;
  font-size: 14px;
  color: var(--color-text);
  text-align: left;
  box-shadow:
    5px 8px 14px rgba(12, 8, 4, 0.3),
    inset 0 0 0 1px rgba(120, 100, 70, 0.12);
  transition: transform 0.16s ease, box-shadow 0.16s ease;
}
.pn-card.right {
  text-align: right;
}
.pn-card:hover:not(:disabled) {
  transform: translateY(-3px);
  box-shadow:
    8px 13px 20px rgba(12, 8, 4, 0.36),
    inset 0 0 0 1px rgba(120, 100, 70, 0.12);
}
.pn-card:disabled {
  opacity: 0.4;
  cursor: default;
}
.pn-arrow {
  font-size: 22px;
  color: var(--color-text-2);
  flex-shrink: 0;
}
.pn-thumb {
  width: 52px;
  height: 52px;
  object-fit: cover;
  background: #fdfaf3;
  padding: 3px;
  box-shadow: 2px 3px 5px rgba(12, 8, 4, 0.3);
  flex-shrink: 0;
}
.pn-thumb.empty {
  background: rgba(122, 107, 92, 0.15);
}
.pn-date {
  font-size: 15px;
  color: var(--color-text);
}

/* ============ 回到顶部 / 大图 ============ */
.back-top {
  position: fixed;
  right: 96px;
  bottom: 56px;
  border: none;
  background: linear-gradient(160deg, #efe7d3, #e3d9bf);
  color: var(--color-text-2);
  font-size: 12px;
  padding: 8px 14px;
  border-radius: 8px;
  z-index: 90;
  box-shadow: 4px 6px 12px rgba(12, 8, 4, 0.3);
}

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
.lb-img {
  max-width: 86vw;
  max-height: 86vh;
  border: 8px solid #fdfaf3;
  border-radius: 2px;
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.5);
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

@media (max-width: 1024px) {
  .sheet-main {
    padding: 32px 24px;
  }
  .polaroid {
    width: 100%;
  }
  .polaroid:nth-child(even) {
    margin-top: 0;
  }
  .side-tape {
    display: none;
  }
}
</style>
