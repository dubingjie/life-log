<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { dashboardApi, metaApi, recordApi } from '../api'
import { buildTrack, clamp, groupRecords, rubberBand, visibleRange } from '../utils/timeline'
import { formatDateLabel } from '../utils/format'

const route = useRoute()
const router = useRouter()

// ---------- 工具条状态 ----------
const view = ref('horizontal') // horizontal | vertical
const granularity = ref('day') // day | month | year
const filterPhoto = ref(false)
const filterText = ref(false)
const filterCategory = ref(null)
const categories = ref([])

// ---------- 数据 ----------
const records = ref([])
const page = ref(1)
const hasMore = ref(true)
const loading = ref(false)

async function fetchNext() {
  if (loading.value || !hasMore.value) return
  loading.value = true
  try {
    const params = { page: page.value, page_size: 30 }
    if (filterPhoto.value) params.has_photo = true
    if (filterText.value) params.has_text = true
    if (filterCategory.value) params.category_id = filterCategory.value
    const data = await recordApi.list(params)
    records.value.push(...data.list)
    hasMore.value = data.has_more
    page.value += 1
  } finally {
    loading.value = false
  }
}

function resetAndFetch() {
  records.value = []
  page.value = 1
  hasMore.value = true
  offset.value = 0
  expandedGroup.value = null
  fetchNext()
}

// ---------- 轨道布局 ----------
const groups = computed(() => groupRecords(records.value, granularity.value))
const track = computed(() => buildTrack(groups.value))
const totalWidth = computed(() => track.value.totalWidth)

const viewport = ref(null)
const viewportW = ref(1200)
const offset = ref(0) // 0 = 最新（此刻）
const tilt = ref(0) // 拖动时卡片倾斜角（-2~2°）
const dragging = ref(false)

const renderRange = computed(() =>
  visibleRange(track.value.nodes, offset.value, viewportW.value),
)
const visibleNodes = computed(() => {
  const [s, e] = renderRange.value
  return track.value.nodes.slice(s, e + 1)
})

// ---------- 拖拽与惯性 ----------
let rafId = null
let dragState = null

function maxOffset() {
  return Math.max(totalWidth.value - viewportW.value + 120, 0)
}

function setOffset(value) {
  offset.value = value
  maybePrefetch()
  updateCursor()
}

function onPointerDown(e) {
  if (expandedGroup.value) return
  cancelInertia()
  dragging.value = true
  dragState = {
    startX: e.clientX,
    lastX: e.clientX,
    lastT: performance.now(),
    velocity: 0,
    moved: false,
  }
}

function onPointerMove(e) {
  if (!dragState) return
  const now = performance.now()
  const dx = e.clientX - dragState.lastX
  const dt = Math.max(now - dragState.lastT, 1)
  // 速度方向与轨道位移一致（手指向左，轨道向右深入过去）
  dragState.velocity = (-dx / dt) * 16
  dragState.lastX = e.clientX
  dragState.lastT = now
  if (Math.abs(e.clientX - dragState.startX) > 4 && !dragState.moved) {
    dragState.moved = true
    // 确认为拖拽后才捕获指针，避免普通点击的 click 事件被重定向
    viewport.value.setPointerCapture(e.pointerId)
  }
  setOffset(rubberBand(offset.value - dx, -120, maxOffset() + 120))
  tilt.value = clamp(-dragState.velocity * 0.4, -2, 2)
}

function onPointerUp() {
  if (!dragState) return
  dragging.value = false
  const velocity = dragState.moved ? dragState.velocity : 0
  if (dragState.moved) {
    suppressClick = true
    setTimeout(() => (suppressClick = false), 50)
  }
  dragState = null
  startInertia(velocity)
}

function startInertia(velocity) {
  cancelInertia()
  const state = { velocity }
  const step = () => {
    state.velocity *= 0.95
    let next = offset.value + state.velocity
    // 出界后弹簧拉回
    const max = maxOffset()
    if (next < 0) next += (0 - next) * 0.18
    if (next > max) next += (max - next) * 0.18
    setOffset(next)
    tilt.value = clamp(-state.velocity * 0.4, -2, 2)
    const settled =
      Math.abs(state.velocity) < 0.5 && next >= -1 && next <= max + 1
    if (!settled) {
      rafId = requestAnimationFrame(step)
    } else {
      setOffset(clamp(offset.value, 0, max))
      tilt.value = 0
      rafId = null
    }
  }
  if (Math.abs(velocity) > 0.5 || offset.value < 0 || offset.value > maxOffset()) {
    rafId = requestAnimationFrame(step)
  } else {
    tilt.value = 0
  }
}

function cancelInertia() {
  if (rafId) cancelAnimationFrame(rafId)
  rafId = null
  tilt.value = 0
}

function onWheel(e) {
  if (e.ctrlKey) {
    e.preventDefault()
    cycleGranularity(e.deltaY < 0 ? -1 : 1)
    return
  }
  e.preventDefault()
  cancelInertia()
  const delta = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY
  setOffset(clamp(offset.value + delta, -120, maxOffset() + 120))
  startInertia(0)
}

const GRAINS = ['year', 'month', 'day']
function cycleGranularity(dir) {
  const i = GRAINS.indexOf(granularity.value)
  granularity.value = GRAINS[clamp(i + dir, 0, GRAINS.length - 1)]
}

// ---------- 预取 ----------
function maybePrefetch() {
  if (offset.value > totalWidth.value - viewportW.value * 2 && hasMore.value) {
    fetchNext()
  }
}

// ---------- 时间游标 ----------
const cursorLabel = ref('')
function updateCursor() {
  const center = offset.value + viewportW.value / 2
  const node = track.value.nodes.find((n) => n.type === 'card' && n.x + n.w >= center)
  if (node) cursorLabel.value = node.group.date.slice(0, 7).replace('-', ' · ')
}

// ---------- 展开卡片 ----------
const expandedGroup = ref(null)
const expandedPhotoIndex = ref(0)
let suppressClick = false

function onCardClick(group) {
  if (suppressClick) return
  if (granularity.value !== 'day') {
    // 年/月格点击 = 向下钻取
    granularity.value = granularity.value === 'year' ? 'month' : 'day'
    return
  }
  expandedGroup.value = group
  expandedPhotoIndex.value = 0
}

function collapse() {
  expandedGroup.value = null
}

async function goDetail(group) {
  router.push(`/records/${group.records[0].id}`)
}

// ---------- 键盘 ----------
function onKeydown(e) {
  if (view.value !== 'horizontal') return
  if (e.key === 'Escape') collapse()
  if (e.key === 'Home') {
    e.preventDefault()
    backToToday()
  }
  if (expandedGroup.value) {
    if (e.key === ' ') {
      e.preventDefault()
      collapse()
    }
    return
  }
  if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
    e.preventDefault()
    cancelInertia()
    setOffset(clamp(offset.value + (e.key === 'ArrowRight' ? 260 : -260), 0, maxOffset()))
  }
}

function backToToday() {
  cancelInertia()
  animateOffset(0)
}

function animateOffset(target) {
  const from = offset.value
  const start = performance.now()
  const duration = 600
  const tick = (now) => {
    const t = clamp((now - start) / duration, 0, 1)
    const eased = 1 - Math.pow(1 - t, 3)
    setOffset(from + (target - from) * eased)
    if (t < 1) requestAnimationFrame(tick)
  }
  requestAnimationFrame(tick)
}

// ---------- 密度条 ----------
const density = ref(null)
const densityYear = ref(new Date().getFullYear())

async function loadDensity(year) {
  densityYear.value = year
  density.value = await dashboardApi.density(year)
}

watch(cursorLabel, (label) => {
  const year = Number(label.slice(0, 4))
  if (year && year !== densityYear.value) loadDensity(year)
})

const LEVEL_COLORS = ['transparent', 'rgba(166,92,65,0.25)', 'rgba(166,92,65,0.45)', 'rgba(166,92,65,0.7)', '#A65C41']

function jumpMonth(month) {
  // 找到该月最新（时间倒序最前）一格，平滑跳过去
  const target = `${densityYear.value}-${String(month).padStart(2, '0')}`
  const node = track.value.nodes.find(
    (n) => n.type === 'card' && n.group.date.startsWith(target),
  )
  if (node) {
    animateOffset(Math.max(node.x - viewportW.value / 2, 0))
  } else if (hasMore.value) {
    fetchNext().then(() => jumpMonth(month))
  }
}

// ---------- 纵向视图 ----------
const verticalGroups = computed(() => {
  const byMonth = []
  let current = null
  for (const r of records.value) {
    const key = r.created_at.slice(0, 7)
    if (!current || current.key !== key) {
      current = { key, label: `${key.slice(0, 4)} 年 ${Number(key.slice(5))} 月`, items: [] }
      byMonth.push(current)
    }
    current.items.push(r)
  }
  return byMonth
})

function jumpMonthVertical(key) {
  document.getElementById(`vm-${key}`)?.scrollIntoView({ behavior: 'smooth' })
}

// ---------- 生命周期 ----------
let resizeObserver = null

onMounted(async () => {
  const cats = await metaApi.categories()
  categories.value = cats.list
  await fetchNext()
  await loadDensity(new Date().getFullYear())
  viewportW.value = viewport.value?.clientWidth || 1200
  resizeObserver = new ResizeObserver(() => {
    viewportW.value = viewport.value?.clientWidth || 1200
  })
  if (viewport.value) resizeObserver.observe(viewport.value)
  window.addEventListener('keydown', onKeydown)
  updateCursor()
  // 从时间索引跳转：?year=2025
  if (route.query.year) jumpYear(Number(route.query.year))
})

onBeforeUnmount(() => {
  resizeObserver?.disconnect()
  window.removeEventListener('keydown', onKeydown)
  cancelInertia()
})

function jumpYear(year) {
  const target = `${year}-`
  const node = track.value.nodes.find((n) => n.type === 'card' && n.group.date.startsWith(target))
  if (node) animateOffset(Math.max(node.x - viewportW.value / 2, 0))
  else if (hasMore.value) fetchNext().then(() => jumpYear(year))
}

watch([granularity], () => {
  cancelInertia()
  nextTick(() => {
    offset.value = clamp(offset.value, 0, maxOffset())
    updateCursor()
  })
})

const expandedRecord = computed(() => expandedGroup.value?.records[0])
const expandedPhotos = computed(() => {
  if (!expandedGroup.value) return []
  const all = []
  for (const r of expandedGroup.value.records) {
    if (r.cover) all.push(r.cover)
  }
  return all.slice(0, 4)
})
</script>

<template>
  <div class="timeline-page">
    <header class="page-head">
      <h1 class="page-title serif">记忆时间线</h1>
      <p class="page-sub">拖动胶片，查看不同时间的自己</p>
    </header>
    <!-- A 工具条 -->
    <div class="toolbar">
      <div class="seg">
        <button :class="{ active: view === 'horizontal' }" @click="view = 'horizontal'">横向</button>
        <button :class="{ active: view === 'vertical' }" @click="view = 'vertical'">纵向</button>
      </div>
      <div class="seg">
        <button
          v-for="g in [['day', '日'], ['month', '月'], ['year', '年']]"
          :key="g[0]"
          :class="{ active: granularity === g[0] }"
          @click="granularity = g[0]"
        >
          {{ g[1] }}
        </button>
      </div>
      <div class="filters">
        <button class="chip" :class="{ active: filterPhoto }" @click="filterPhoto = !filterPhoto; resetAndFetch()">有照片</button>
        <button class="chip" :class="{ active: filterText }" @click="filterText = !filterText; resetAndFetch()">有文字</button>
        <select class="cat-select" :value="filterCategory ?? ''" @change="filterCategory = $event.target.value ? Number($event.target.value) : null; resetAndFetch()">
          <option value="">全部分类</option>
          <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option>
        </select>
      </div>
      <div class="cursor mono">{{ cursorLabel }}</div>
    </div>

    <!-- B 横向胶片轨道 -->
    <div v-if="view === 'horizontal'" class="track-wrap">
      <div
        ref="viewport"
        class="track-viewport"
        :class="{ dragging, dimmed: expandedGroup }"
        @pointerdown="onPointerDown"
        @pointermove="onPointerMove"
        @pointerup="onPointerUp"
        @pointercancel="onPointerUp"
        @wheel="onWheel"
      >
        <div v-if="!records.length && !loading" class="empty-track">
          <div class="empty-film" />
          <p>这里还是空的。从今天开始，第一条会落在这里。</p>
          <button class="btn-primary" @click="router.push('/write')">写第一条</button>
        </div>

        <div
          v-else
          class="track-inner"
          :style="{ transform: `translate3d(${-offset}px, -50%, 0) rotateY(${tilt}deg)` }"
        >
          <!-- 胶片齿孔（上 / 下） -->
          <div class="sprocket top" :style="{ width: totalWidth + 'px' }" />
          <div class="sprocket bottom" :style="{ width: totalWidth + 'px' }" />

          <template v-for="node in visibleNodes" :key="node.type === 'sep' ? 'sep-' + node.yearLabel : node.group.key ?? node.group.records[0].id">
            <div
              v-if="node.type === 'sep'"
              class="year-sep"
              :style="{ left: node.x + 'px', width: node.w + 'px' }"
            >
              <span class="year-sep-label serif">{{ node.yearLabel }}</span>
            </div>
            <div
              v-else
              class="tl-card photo-frame"
              :class="[granularity, { expanded: expandedGroup === node.group }]"
              :style="{ left: node.x + 'px', width: node.w + 'px' }"
              @click="onCardClick(node.group)"
            >
              <div class="tl-cover">
                <img v-if="node.group.cover" :src="node.group.cover.thumbnail_path" loading="lazy" alt="" />
                <div v-else class="tl-cover-empty">{{ node.group.title?.slice(0, 12) || ' ' }}</div>
              </div>
              <div class="tl-body">
                <p class="tl-title">{{ node.group.title || '（无题）' }}</p>
                <p class="tl-date mono">{{ node.group.label }}</p>
              </div>
              <span
                v-if="node.group.category"
                class="tl-stamp"
                :style="{ '--cat-color': node.group.category.color }"
              >
                {{ node.group.category.name }}
              </span>
              <span v-if="node.group.count > 1" class="tl-count mono">{{ node.group.count }}</span>
            </div>
          </template>
        </div>
      </div>

      <!-- 回到今天 -->
      <button v-if="offset > 600" class="back-today" @click="backToToday">回到今天</button>

      <!-- 展开态 -->
      <transition name="expand">
        <div v-if="expandedGroup && expandedRecord" class="expand-layer" @click.self="collapse">
          <div class="expand-card">
            <div class="expand-photos">
              <img
                v-if="expandedPhotos.length"
                :src="expandedPhotos[expandedPhotoIndex]?.medium_path || expandedPhotos[expandedPhotoIndex]?.thumbnail_path"
                alt=""
              />
              <div v-else class="expand-noimg serif">{{ expandedRecord.title || expandedRecord.excerpt?.slice(0, 24) }}</div>
              <div v-if="expandedPhotos.length > 1" class="expand-photo-nav">
                <button v-for="(_, i) in expandedPhotos" :key="i" :class="{ active: i === expandedPhotoIndex }" @click.stop="expandedPhotoIndex = i" />
              </div>
            </div>
            <div class="expand-body">
              <p class="expand-meta mono">
                {{ formatDateLabel(expandedRecord.created_at) }}
                <template v-if="expandedRecord.mood"> · {{ expandedRecord.mood }}</template>
                <template v-if="expandedRecord.location"> · {{ expandedRecord.location }}</template>
              </p>
              <h3 class="expand-title serif">{{ expandedRecord.title || expandedRecord.excerpt?.slice(0, 24) }}</h3>
              <p class="expand-excerpt">{{ expandedRecord.excerpt }}</p>
              <div v-if="expandedRecord.tags?.length" class="expand-tags">
                <span v-for="t in expandedRecord.tags" :key="t.id" class="tag-chip">{{ t.name }}</span>
              </div>
              <button class="btn-primary" @click="goDetail(expandedGroup)">查看全文</button>
            </div>
          </div>
        </div>
      </transition>
    </div>

    <!-- 纵向视图 -->
    <div v-else class="vertical-view">
      <div class="month-capsules">
        <button v-for="g in verticalGroups" :key="g.key" class="chip" @click="jumpMonthVertical(g.key)">
          {{ Number(g.key.slice(5)) }}月
        </button>
      </div>
      <div v-for="g in verticalGroups" :id="`vm-${g.key}`" :key="g.key" class="v-group">
        <h3 class="v-month serif">{{ g.label }}</h3>
        <div
          v-for="r in g.items"
          :key="r.id"
          class="v-row"
          @click="router.push(`/records/${r.id}`)"
        >
          <span class="v-date mono">{{ r.created_at.slice(8, 10) }}</span>
          <div class="v-thumb photo-frame">
            <img v-if="r.cover" :src="r.cover.thumbnail_path" loading="lazy" alt="" />
          </div>
          <div class="v-main">
            <p class="v-title">{{ r.title || r.excerpt || '（无题）' }}</p>
            <p class="v-excerpt">{{ r.excerpt }}</p>
          </div>
          <span v-if="r.category" class="v-cat" :style="{ '--cat-color': r.category.color }">{{ r.category.name }}</span>
        </div>
      </div>
      <p v-if="loading" class="v-loading">正在加载…</p>
    </div>

    <!-- C 底部密度条 -->
    <div v-if="density" class="density-bar">
      <span class="density-year mono">{{ density.year }}</span>
      <div class="density-segs">
        <div
          v-for="m in density.months"
          :key="m.month"
          class="density-seg"
          :style="{ background: LEVEL_COLORS[m.level] }"
          :title="`${density.year}年${m.month}月 · ${m.count} 条记录`"
          @click="jumpMonth(m.month)"
        >
          <span
            v-if="m.month === new Date().getMonth() + 1 && density.year === new Date().getFullYear()"
            class="density-now"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.page-head {
  margin-bottom: 24px;
}
.page-title {
  font-size: 36px;
}
.page-sub {
  color: var(--color-text-2);
  font-size: 13px;
  margin-top: 8px;
}
.timeline-page {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 64px - 32px);
  margin: -24px -40px 0;
  padding: 0 40px;
}

/* A 工具条 */
.toolbar {
  display: flex;
  align-items: center;
  gap: 20px;
  height: 60px;
  flex-shrink: 0;
}
.seg {
  display: flex;
  border: 1px solid var(--color-line);
  border-radius: 2px;
  overflow: hidden;
}
.seg button {
  border: none;
  background: transparent;
  color: var(--color-text-2);
  padding: 6px 16px;
  font-size: 13px;
  font-family: var(--font-body);
  transition: all 0.16s ease;
}
.seg button.active {
  background: var(--color-accent);
  color: var(--color-photo-white);
}
.filters {
  display: flex;
  align-items: center;
  gap: 8px;
}
.chip {
  border: 1px solid var(--color-line);
  background: transparent;
  color: var(--color-text-2);
  padding: 5px 14px;
  font-size: 13px;
  border-radius: 2px;
  font-family: var(--font-body);
  transition: all 0.16s ease;
}
.chip.active {
  background: var(--color-accent);
  border-color: var(--color-accent);
  color: var(--color-photo-white);
}
.cat-select {
  border: 1px solid var(--color-line);
  background: transparent;
  color: var(--color-text);
  padding: 5px 10px;
  font-size: 13px;
  font-family: var(--font-body);
  border-radius: 2px;
  outline: none;
}
.cursor {
  margin-left: auto;
  font-size: 15px;
  color: var(--color-text-2);
  letter-spacing: 0.08em;
}

/* B 轨道 */
.track-wrap {
  position: relative;
  flex: 1;
  min-height: 0;
}
.track-viewport {
  position: absolute;
  inset: 0;
  overflow: hidden;
  cursor: grab;
  perspective: 1200px;
  transition: filter 0.24s ease;
}
.track-viewport.dragging {
  cursor: grabbing;
}
.track-viewport.dimmed .track-inner {
  filter: blur(1.5px) contrast(0.6) brightness(1.02);
}

.track-inner {
  position: absolute;
  top: 50%;
  left: 40px;
  height: 340px;
  transform-style: preserve-3d;
  will-change: transform;
}

.sprocket {
  position: absolute;
  left: 0;
  height: 14px;
  background-image: repeating-linear-gradient(
    90deg,
    var(--color-line) 0 10px,
    transparent 10px 26px
  );
  opacity: 0.8;
}
.sprocket.top {
  top: -22px;
}
.sprocket.bottom {
  bottom: -22px;
}

.tl-card {
  position: absolute;
  top: 20px;
  height: 300px;
  display: flex;
  flex-direction: column;
  background: var(--color-photo-white);
  cursor: pointer;
  transition: transform 0.2s ease;
}
.tl-card:hover {
  transform: translateY(-4px);
}
.tl-card.month {
  height: 190px;
  top: 75px;
}
.tl-card.year {
  height: 120px;
  top: 110px;
}
.tl-card.expanded {
  visibility: hidden;
}

.tl-cover {
  flex: 0 0 60%;
  overflow: hidden;
}
.tl-cover img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.tl-cover-empty {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--color-text-2);
  font-size: 13px;
  padding: 12px;
  text-align: center;
  background: var(--color-bg-deep);
}
.tl-body {
  flex: 1;
  padding: 10px 12px 8px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  overflow: hidden;
}
.tl-title {
  font-size: 14px;
  line-height: 1.5;
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}
.tl-card.year .tl-title,
.tl-card.month .tl-title {
  -webkit-line-clamp: 1;
  font-size: 12px;
}
.tl-date {
  font-size: 12px;
  color: var(--color-text-2);
}
.tl-stamp {
  position: absolute;
  right: 8px;
  bottom: 8px;
  border: 1px solid var(--cat-color);
  color: var(--cat-color);
  font-size: 10px;
  padding: 1px 6px;
  letter-spacing: 0.1em;
  transform: rotate(-2deg);
  border-radius: 2px;
}
.tl-count {
  position: absolute;
  top: -10px;
  right: -6px;
  background: var(--color-accent);
  color: var(--color-photo-white);
  font-size: 11px;
  border-radius: 8px;
  padding: 0 6px;
  line-height: 16px;
}

.year-sep {
  position: absolute;
  top: 0;
  height: 340px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-left: 1px dashed var(--color-line);
  border-right: 1px dashed var(--color-line);
}
.year-sep-label {
  font-size: 26px;
  color: var(--color-text-2);
  letter-spacing: 0.2em;
  transform: rotate(-90deg);
  white-space: nowrap;
}

.empty-track {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  color: var(--color-text-2);
}
.empty-film {
  width: 220px;
  height: 140px;
  border: 1px dashed var(--color-text-2);
  border-radius: 4px;
  background-image: repeating-linear-gradient(90deg, var(--color-line) 0 10px, transparent 10px 26px);
  background-size: 100% 14px;
  background-position: 0 0, 0 100%;
  background-repeat: repeat-x, repeat-x;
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

.back-today {
  position: absolute;
  bottom: 24px;
  left: 50%;
  transform: translateX(-50%);
  border: 1px solid var(--color-line);
  background: var(--color-card);
  color: var(--color-text);
  padding: 8px 20px;
  border-radius: 16px;
  font-size: 13px;
  box-shadow: 0 4px 12px rgba(58, 50, 41, 0.1);
  z-index: 30;
}

/* 展开态 */
.expand-layer {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 40;
}
.expand-card {
  width: 480px;
  max-height: 86%;
  background: var(--color-card);
  border: 1px solid var(--color-line);
  border-radius: var(--radius-card);
  overflow: hidden;
  display: flex;
  flex-direction: column;
  box-shadow: 0 16px 48px rgba(58, 50, 41, 0.18);
}
.expand-photos {
  position: relative;
  height: 300px;
  background: var(--color-bg-deep);
  flex-shrink: 0;
}
.expand-photos img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.expand-noimg {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--color-text-2);
  font-size: 18px;
  padding: 24px;
  text-align: center;
}
.expand-photo-nav {
  position: absolute;
  bottom: 12px;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  gap: 8px;
}
.expand-photo-nav button {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  border: none;
  background: rgba(255, 253, 248, 0.6);
}
.expand-photo-nav button.active {
  background: var(--color-photo-white);
}
.expand-body {
  padding: 24px;
  overflow-y: auto;
}
.expand-meta {
  font-size: 12px;
  color: var(--color-text-2);
  margin-bottom: 8px;
}
.expand-title {
  font-size: 22px;
  margin-bottom: 12px;
}
.expand-excerpt {
  font-size: 14px;
  color: var(--color-text);
  line-height: 1.9;
  margin-bottom: 16px;
}
.expand-tags {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}
.tag-chip {
  border: 1px solid var(--color-line);
  color: var(--color-text-2);
  padding: 2px 10px;
  font-size: 12px;
  border-radius: 2px;
}

.expand-enter-active,
.expand-leave-active {
  transition: opacity 0.24s ease, transform 0.24s cubic-bezier(0.2, 0.8, 0.2, 1);
}
.expand-enter-from,
.expand-leave-to {
  opacity: 0;
  transform: scale(0.94);
}

/* 纵向视图 */
.vertical-view {
  flex: 1;
  overflow-y: auto;
  padding-right: 240px;
}
.month-capsules {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  padding-bottom: 24px;
  position: sticky;
  top: 0;
  background: var(--color-bg);
  z-index: 10;
}
.v-group {
  margin-bottom: 40px;
}
.v-month {
  font-size: 20px;
  margin-bottom: 16px;
}
.v-row {
  display: flex;
  align-items: center;
  gap: 20px;
  height: 84px;
  border-bottom: 1px dashed var(--color-line);
  cursor: pointer;
  padding: 0 8px;
  transition: background 0.16s ease;
}
.v-row:hover {
  background: var(--color-bg-deep);
}
.v-date {
  width: 40px;
  font-size: 18px;
  color: var(--color-text-2);
  flex-shrink: 0;
}
.v-thumb {
  width: 80px;
  height: 60px;
  flex-shrink: 0;
  border-width: 4px;
}
.v-thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.v-main {
  flex: 1;
  min-width: 0;
}
.v-title {
  font-size: 15px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.v-excerpt {
  font-size: 13px;
  color: var(--color-text-2);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.v-cat {
  border: 1px solid var(--cat-color);
  color: var(--cat-color);
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 2px;
  flex-shrink: 0;
}
.v-loading {
  text-align: center;
  color: var(--color-text-2);
  font-size: 13px;
  padding: 24px;
}

/* C 密度条 */
.density-bar {
  display: flex;
  align-items: center;
  gap: 16px;
  height: 32px;
  flex-shrink: 0;
  padding: 0 8px;
}
.density-year {
  font-size: 13px;
  color: var(--color-text-2);
}
.density-segs {
  flex: 1;
  display: flex;
  gap: 3px;
  height: 12px;
}
.density-seg {
  flex: 1;
  border: 1px solid var(--color-line);
  border-radius: 1px;
  cursor: pointer;
  position: relative;
  transition: transform 0.16s ease;
}
.density-seg:hover {
  transform: scaleY(1.4);
}
.density-now {
  position: absolute;
  left: 50%;
  top: -4px;
  bottom: -4px;
  width: 2px;
  background: var(--color-accent);
}

.timeline-page,
.track-wrap {
  overflow-x: clip;
}

@media (max-width: 1280px) {
  .timeline-page {
    margin: -24px -20px 0;
    padding: 0 20px;
  }
  .vertical-view {
    padding-right: 0;
  }
}

@media (max-width: 1024px) {
  .toolbar {
    height: auto;
    flex-wrap: wrap;
    gap: 10px;
    padding: 12px 0;
  }
  .track-wrap {
    overflow: hidden;
  }
}
</style>
