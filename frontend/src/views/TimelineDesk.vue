<script setup>
// P2 记忆时间线 · 案头版：节点线（默认，一条线 + 图钉节点 + 上下展开）/ 卡片带 / 纵向台账
// 三种视图的拖拽惯性、滑块、密度跳转共用同一套轨道物理
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { dashboardApi, metaApi, recordApi } from '../api'
import { buildTrack, clamp, groupRecords, rubberBand, visibleRange } from '../utils/timeline'
import { formatDateLabel } from '../utils/format'

const route = useRoute()
const router = useRouter()

// ---------- 工具条状态 ----------
const view = ref('line') // line | ribbon | vertical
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

// 卡片带：固定宽度平铺
const ribbonTrack = computed(() => buildTrack(groups.value))

// 节点线：节点间距与真实时间间隔成正比（有上下限）
const LINE_PX = { day: 26, month: 10, year: 90 }
function buildLineTrack(list) {
  const nodes = []
  let x = 60
  let prevDate = null
  let prevYear = null
  let cardIndex = 0
  for (const g of list) {
    if (prevDate) {
      const days = Math.max((Date.parse(prevDate) - Date.parse(g.date)) / 86400000, 0)
      const span = granularity.value === 'day' ? days : granularity.value === 'month' ? days / 7 : days / 30
      x += clamp(span * LINE_PX[granularity.value], 120, 340)
    }
    const year = g.date.slice(0, 4)
    if (prevYear !== null && year !== prevYear) {
      nodes.push({ x, w: 120, type: 'sep', yearLabel: year })
      x += 200
    }
    // 卡片上下侧按顺序严格交替，保证同侧相邻卡不会撞车
    nodes.push({ x, w: 0, type: 'card', group: g, side: cardIndex % 2 === 0 ? 'up' : 'down' })
    cardIndex += 1
    prevDate = g.date
    prevYear = year
  }
  return { nodes, totalWidth: x + 160 }
}
const lineTrack = computed(() => buildLineTrack(groups.value))

const activeNodes = computed(() =>
  view.value === 'line' ? lineTrack.value.nodes : ribbonTrack.value.nodes,
)
const totalWidth = computed(() =>
  view.value === 'line' ? lineTrack.value.totalWidth : ribbonTrack.value.totalWidth,
)

const viewport = ref(null)
const viewportW = ref(1200)
const offset = ref(0) // 0 = 最新（此刻）
const tilt = ref(0) // 卡片带拖动时的倾斜角（-2~2°）
const dragging = ref(false)

const renderRange = computed(() =>
  visibleRange(activeNodes.value, offset.value, viewportW.value),
)
const visibleNodes = computed(() => {
  const [s, e] = renderRange.value
  return activeNodes.value.slice(s, e + 1)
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
  dragState.velocity = (-dx / dt) * 16
  dragState.lastX = e.clientX
  dragState.lastT = now
  if (Math.abs(e.clientX - dragState.startX) > 4 && !dragState.moved) {
    dragState.moved = true
    dragging.value = true
    viewport.value.setPointerCapture(e.pointerId)
  }
  // 未确认拖拽前（如点击时的抖动）不更新位移和摆动
  if (!dragState.moved) return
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
  const node = activeNodes.value.find((n) => n.type === 'card' && n.x + n.w >= center)
  if (node) cursorLabel.value = node.group.date.slice(0, 7).replace('-', ' · ')
}

// ---------- 节点线 ----------
// 注意：对象存进 ref 会被包成响应式代理，=== 比较会失败，展开态一律用稳定 key 比较
const gkey = (g) => g.key ?? g.records[0].id

// ---------- 展开卡片（详情浮层） ----------
const expandedGroup = ref(null)
const expandedKey = ref(null)
const expandedPhotoIndex = ref(0)
let suppressClick = false

function onCardClick(group) {
  if (suppressClick) return
  if (view.value === 'ribbon' && granularity.value !== 'day') {
    // 卡片带的年/月格点击 = 向下钻取
    granularity.value = granularity.value === 'year' ? 'month' : 'day'
    return
  }
  expandedGroup.value = group
  expandedKey.value = gkey(group)
  expandedPhotoIndex.value = 0
}

function collapse() {
  expandedGroup.value = null
  expandedKey.value = null
}

async function goDetail(group) {
  router.push(`/records/${group.records[0].id}`)
}

// ---------- 键盘 ----------
function onKeydown(e) {
  if (view.value === 'vertical') return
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

// ---------- 底部滑块 + 月度密度 ----------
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

// 月度密度小柱：记录越多越高越实
const LEVEL_H = [2, 5, 8, 11, 14]
const LEVEL_A = [0.25, 0.45, 0.65, 0.85, 1]

function jumpMonth(month) {
  const target = `${densityYear.value}-${String(month).padStart(2, '0')}`
  const node = activeNodes.value.find(
    (n) => n.type === 'card' && n.group.date.startsWith(target),
  )
  if (node) {
    animateOffset(Math.max(node.x - viewportW.value / 2, 0))
  } else if (hasMore.value) {
    fetchNext().then(() => jumpMonth(month))
  }
}

// 细滑块：拖动 / 点按定位，与轨道联动
const seekRef = ref(null)
const seeking = ref(false)
const seekRatio = computed(() => {
  const max = maxOffset()
  return max ? clamp(offset.value / max, 0, 1) : 0
})

function seekTo(e) {
  const rect = seekRef.value.getBoundingClientRect()
  const r = clamp((e.clientX - rect.left) / rect.width, 0, 1)
  cancelInertia()
  setOffset(clamp(r * maxOffset(), 0, maxOffset()))
}
function onSeekDown(e) {
  seeking.value = true
  seekRef.value.setPointerCapture(e.pointerId)
  seekTo(e)
}
function onSeekMove(e) {
  if (seeking.value) seekTo(e)
}
function onSeekUp() {
  seeking.value = false
}
function pageBy(dir) {
  cancelInertia()
  animateOffset(clamp(offset.value + dir * viewportW.value * 0.6, 0, maxOffset()))
}

// 卡片带卡片的摆放角度（按位置确定性伪随机，-1.2° ~ 1.2°）
function rotOf(x) {
  return (((Math.round(x / 7) % 24) + 24) % 24 - 12) / 10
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
  if (route.query.year) jumpYear(Number(route.query.year))
})

onBeforeUnmount(() => {
  resizeObserver?.disconnect()
  window.removeEventListener('keydown', onKeydown)
  cancelInertia()
})

function jumpYear(year) {
  const target = `${year}-`
  const node = activeNodes.value.find((n) => n.type === 'card' && n.group.date.startsWith(target))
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
  <div class="desk-timeline">
    <header class="hero">
      <h1 class="hero-title serif">记忆时间线</h1>
      <p class="hero-sub serif">拖动胶片，查看不同时间的自己</p>
    </header>

    <!-- 工具条：牛皮纸标签 -->
    <div class="toolbar">
      <div class="seg">
        <button :class="{ active: view === 'line' }" @click="view = 'line'">节点</button>
        <button :class="{ active: view === 'ribbon' }" @click="view = 'ribbon'">卡片</button>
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

    <!-- 横向视图（节点线 / 卡片带共用轨道物理） -->
    <div v-if="view !== 'vertical'" class="track-wrap">
      <div
        ref="viewport"
        class="track-viewport"
        :class="{ dragging }"
        @pointerdown="onPointerDown"
        @pointermove="onPointerMove"
        @pointerup="onPointerUp"
        @pointercancel="onPointerUp"
        @wheel="onWheel"
      >
        <div v-if="!records.length && !loading" class="empty-track">
          <div class="empty-strips">
            <i /><i />
          </div>
          <p class="empty-text serif">这里还是空的。从今天开始，第一条会落在这里。</p>
          <button class="btn-brass" @click="router.push('/write')">写第一条</button>
        </div>

        <!-- 卡片带 -->
        <div
          v-else-if="view === 'ribbon'"
          class="track-inner"
          :style="{ transform: `translate3d(${-offset}px, -50%, 0) rotateY(${tilt}deg)` }"
        >
          <div class="film-strip top" :style="{ width: totalWidth + 'px' }" />
          <div class="film-strip bottom" :style="{ width: totalWidth + 'px' }" />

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
              class="tl-card"
              :class="[granularity, { expanded: expandedKey === gkey(node.group) }]"
              :style="{ left: node.x + 'px', width: node.w + 'px', '--rot': rotOf(node.x) + 'deg' }"
              @click="onCardClick(node.group)"
            >
              <span
                v-if="node.group.category"
                class="tl-tab"
                :style="{ background: node.group.category.color }"
              >{{ node.group.category.name }}</span>
              <div class="tl-cover">
                <img v-if="node.group.cover" :src="node.group.cover.thumbnail_path" loading="lazy" alt="" />
                <div v-else class="tl-cover-empty serif">{{ node.group.title?.slice(0, 12) || ' ' }}</div>
              </div>
              <div class="tl-body">
                <p class="tl-title">{{ node.group.title || '（无题）' }}</p>
                <p class="tl-date mono">{{ node.group.label }}</p>
              </div>
              <span v-if="node.group.count > 1" class="tl-count mono">{{ node.group.count }}</span>
            </div>
          </template>
        </div>

        <!-- 节点线：人生轨迹式，卡片上下交替常驻，钉在线上 -->
        <div
          v-else
          class="track-inner line-mode"
          :style="{ transform: `translate3d(${-offset}px, -50%, 0)`, '--swing': (tilt * 1.2).toFixed(2) + 'deg' }"
        >
          <div class="tl-line" :style="{ width: totalWidth + 'px' }" />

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
              class="tl-node"
              :class="[node.side, granularity]"
              :style="{ left: node.x + 'px', '--nrot': rotOf(node.x) * 0.7 + 'deg' }"
              @click="onCardClick(node.group)"
            >
              <span class="node-pin" :class="{ multi: node.group.count > 1 }" />
              <span class="node-thread" />
              <span class="node-date mono">{{ node.group.label }}</span>
              <div class="node-card">
                <div class="mini-cover">
                  <img v-if="node.group.cover" :src="node.group.cover.thumbnail_path" loading="lazy" alt="" />
                  <div v-else class="mini-empty serif">{{ node.group.title?.slice(0, 10) || ' ' }}</div>
                </div>
                <p class="mini-title">{{ node.group.title || '（无题）' }}</p>
                <span v-if="node.group.count > 1" class="node-count mono">{{ node.group.count }}</span>
              </div>
            </div>
          </template>
        </div>
      </div>

      <!-- 回到今天 -->
      <button v-if="offset > 600" class="back-today" @click="backToToday">回到今天</button>

      <!-- 月度密度：右下角小纸签 -->
      <div v-if="density" class="density-tag">
        <span class="density-tag-year mono">{{ density.year }}</span>
        <div class="density-bars">
          <span
            v-for="m in density.months"
            :key="m.month"
            class="density-bar"
            :title="`${density.year}年${m.month}月 · ${m.count} 条记录`"
            @click="jumpMonth(m.month)"
          >
            <i :style="{ height: LEVEL_H[m.level] + 'px', opacity: LEVEL_A[m.level] }" />
            <em
              v-if="m.month === new Date().getMonth() + 1 && density.year === new Date().getFullYear()"
              class="density-now"
            />
          </span>
        </div>
      </div>

      <!-- 展开态：拾起的纸卡 -->
      <transition name="expand">
        <div v-if="expandedGroup && expandedRecord" class="expand-layer" @click.self="collapse">
          <div class="expand-card">
            <span class="expand-tape" />
            <button class="expand-back" title="放回" @click="collapse">←</button>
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
              <button class="btn-brass" @click="goDetail(expandedGroup)">查看全文</button>
            </div>
          </div>
        </div>
      </transition>
    </div>

    <!-- 纵向：摊开的活页台账 -->
    <div v-else class="vertical-view">
      <div class="ledger">
        <span class="ledger-hole" v-for="n in 3" :key="n" :style="{ top: 40 + (n - 1) * 200 + 'px' }" />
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
            <div class="v-thumb">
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
    </div>

    <!-- 底部：细滑块 -->
    <div v-if="view !== 'vertical'" class="seek-row">
      <button class="seek-btn" @click="pageBy(-1)">‹</button>
      <div
        ref="seekRef"
        class="seek-track"
        :class="{ seeking }"
        @pointerdown="onSeekDown"
        @pointermove="onSeekMove"
        @pointerup="onSeekUp"
        @pointercancel="onSeekUp"
      >
        <div class="seek-line" />
        <div
          class="seek-knob"
          :style="{ left: `calc(${(seekRatio * 100).toFixed(2)}% + ${(9 - seekRatio * 18).toFixed(2)}px)` }"
        />
      </div>
      <button class="seek-btn" @click="pageBy(1)">›</button>
    </div>
  </div>
</template>

<style scoped>
/* ============ 案头时间线：光源左上，投影朝右下 ============ */
.desk-timeline {
  display: flex;
  flex-direction: column;
  height: 100vh;
  margin: -88px -280px -64px -40px;
  padding: 72px 280px 20px 40px;
  overflow: hidden;
}

.hero {
  flex-shrink: 0;
  margin-bottom: 14px;
}
.hero-title {
  font-size: 38px;
  letter-spacing: 0.06em;
  color: #4a3f30;
  text-shadow:
    0 1px 0 rgba(255, 250, 235, 0.5),
    0 2px 6px rgba(120, 95, 60, 0.25);
}
.hero-sub {
  margin-top: 6px;
  font-size: 14px;
  letter-spacing: 0.18em;
  color: rgba(90, 74, 56, 0.85);
}

/* ================= 工具条：牛皮纸标签 ================= */
.toolbar {
  display: flex;
  align-items: center;
  gap: 18px;
  height: 54px;
  flex-shrink: 0;
}
.seg {
  display: flex;
  background: #efe7d3;
  border: 1px solid rgba(150, 130, 96, 0.5);
  border-radius: 4px;
  overflow: hidden;
  box-shadow:
    3px 4px 8px rgba(90, 70, 45, 0.25),
    inset 0 1px 0 rgba(255, 255, 255, 0.5);
}
.seg button {
  border: none;
  background: transparent;
  color: #6e5f4a;
  padding: 7px 16px;
  font-size: 13px;
  font-family: var(--font-body);
  transition: all 0.16s ease;
  cursor: pointer;
}
.seg button:hover:not(.active) {
  background: rgba(166, 92, 65, 0.12);
  color: #4a3f30;
}
.seg button:active:not(.active) {
  transform: translateY(1px);
}
.seg button.active {
  background: #a65c41;
  color: #fdf6e6;
  box-shadow: inset 0 1px 3px rgba(60, 25, 12, 0.35);
}
.filters {
  display: flex;
  align-items: center;
  gap: 8px;
}
.chip {
  border: 1px solid rgba(150, 130, 96, 0.5);
  background: #efe7d3;
  color: #6e5f4a;
  padding: 6px 14px;
  font-size: 13px;
  border-radius: 4px;
  font-family: var(--font-body);
  transition: all 0.16s ease;
  box-shadow:
    2px 3px 6px rgba(90, 70, 45, 0.2),
    inset 0 1px 0 rgba(255, 255, 255, 0.5);
  cursor: pointer;
}
.chip:hover:not(.active) {
  background: rgba(166, 92, 65, 0.1);
  color: #4a3f30;
  transform: translateY(-1px);
}
.chip.active {
  background: #a65c41;
  border-color: #a65c41;
  color: #fdf6e6;
}
.cat-select {
  border: 1px solid rgba(150, 130, 96, 0.5);
  background: #efe7d3;
  color: #5a4c3a;
  padding: 6px 10px;
  font-size: 13px;
  font-family: var(--font-body);
  border-radius: 4px;
  outline: none;
  cursor: pointer;
  box-shadow:
    2px 3px 6px rgba(90, 70, 45, 0.2),
    inset 0 1px 0 rgba(255, 255, 255, 0.5);
}
.cat-select:hover {
  background: #f4ecda;
}
.cursor {
  margin-left: auto;
  font-size: 14px;
  letter-spacing: 0.12em;
  color: #5a4c3a;
  background: #efe7d3;
  border: 1px solid rgba(150, 130, 96, 0.5);
  border-radius: 4px;
  padding: 5px 14px;
  box-shadow:
    2px 3px 6px rgba(90, 70, 45, 0.2),
    inset 0 1px 0 rgba(255, 255, 255, 0.5);
}

/* ================= 轨道 ================= */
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

.track-inner {
  position: absolute;
  top: 50%;
  left: 40px;
  height: 410px;
  transform-style: preserve-3d;
  will-change: transform;
}

/* 灰绿胶片条（卡片带视图） */
.film-strip {
  position: absolute;
  left: 0;
  height: 24px;
  border-radius: 3px;
  background-color: #98a086;
  background-image: repeating-linear-gradient(90deg, #e8e2cf 0 11px, transparent 11px 26px);
  background-size: auto 10px;
  background-position: center;
  background-repeat: repeat-x;
  box-shadow:
    4px 6px 12px rgba(60, 50, 30, 0.3),
    inset 0 1px 0 rgba(255, 255, 255, 0.28),
    inset 0 -2px 3px rgba(60, 66, 48, 0.35);
}
.film-strip.top {
  top: 16px;
  transform: rotate(-0.15deg);
}
.film-strip.bottom {
  top: 370px;
  transform: rotate(0.12deg);
}

/* 卡片带纸卡 */
.tl-card {
  position: absolute;
  top: 40px;
  height: 330px;
  display: flex;
  flex-direction: column;
  background: #f7f2e4;
  border-radius: 3px;
  cursor: pointer;
  transform: rotate(var(--rot));
  box-shadow:
    8px 12px 22px rgba(50, 38, 22, 0.32),
    2px 3px 6px rgba(50, 38, 22, 0.24),
    inset 0 0 0 1px rgba(120, 100, 70, 0.12);
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}
.tl-card:hover {
  transform: rotate(0deg) translateY(-6px);
  z-index: 30;
  box-shadow:
    12px 20px 34px rgba(50, 38, 22, 0.42),
    3px 5px 10px rgba(50, 38, 22, 0.3),
    inset 0 0 0 1px rgba(120, 100, 70, 0.12);
}
.tl-card.month {
  height: 240px;
  top: 85px;
}
.tl-card.year {
  height: 150px;
  top: 130px;
}
.tl-card.expanded {
  /* 渐隐而非瞬间消失，避免点击时卡片闪没再出现的跳变 */
  opacity: 0;
  transition: opacity 0.18s ease;
  pointer-events: none;
}

/* 分类标签：探出卡片顶部的彩色小签 */
.tl-tab {
  position: absolute;
  top: -13px;
  left: 14px;
  color: rgba(255, 253, 248, 0.95);
  font-size: 11px;
  letter-spacing: 0.08em;
  padding: 3px 10px 4px;
  border-radius: 3px 3px 0 0;
  transform: rotate(-1.5deg);
  box-shadow: 2px 2px 4px rgba(50, 38, 22, 0.25);
  z-index: 2;
}

.tl-cover {
  flex: 0 0 58%;
  overflow: hidden;
  border-radius: 3px 3px 0 0;
  margin: 8px 8px 0;
  box-shadow: inset 0 0 0 1px rgba(60, 45, 30, 0.14);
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
  color: #8a7c66;
  font-size: 13px;
  padding: 12px;
  text-align: center;
  background: #e7dfca;
}
.tl-body {
  flex: 1;
  padding: 10px 12px 10px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  overflow: hidden;
}
.tl-title {
  font-size: 14px;
  color: #4a3f30;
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
  color: #8a7c66;
}
.tl-count {
  position: absolute;
  top: -10px;
  right: -6px;
  background: #a65c41;
  color: #fdf6e6;
  font-size: 11px;
  border-radius: 8px;
  padding: 0 6px;
  line-height: 16px;
  box-shadow: 2px 2px 4px rgba(50, 38, 22, 0.3);
  z-index: 2;
}

/* 年份分隔：一条竖贴的和纸胶带 */
.year-sep {
  position: absolute;
  top: 10px;
  height: 388px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.year-sep::before {
  content: '';
  position: absolute;
  top: 0;
  bottom: 0;
  left: 50%;
  width: 30px;
  transform: translateX(-50%);
  background: rgba(239, 231, 211, 0.75);
  box-shadow:
    2px 3px 6px rgba(50, 38, 22, 0.18),
    inset 0 0 0 1px rgba(150, 130, 96, 0.25);
}
.year-sep-label {
  position: relative;
  font-size: 20px;
  color: #6e5f4a;
  letter-spacing: 0.25em;
  transform: rotate(-90deg);
  white-space: nowrap;
}

/* ================= 节点线视图（人生轨迹式） ================= */
.tl-line {
  position: absolute;
  left: 0;
  top: 50%;
  height: 3px;
  transform: translateY(-50%);
  border-radius: 2px;
  background: linear-gradient(180deg, #9c8259, #7a6240);
  box-shadow:
    2px 3px 5px rgba(50, 38, 22, 0.35),
    0 1px 0 rgba(255, 250, 235, 0.3);
}

/* 节点：锚点在线上，卡片上下交替挂在线两侧 */
.tl-node {
  position: absolute;
  top: 50%;
  width: 150px;
  height: 0;
  transform: translateX(-50%);
  cursor: pointer;
  z-index: 2;
}
/* 黄铜图钉 */
.node-pin {
  position: absolute;
  left: 50%;
  top: 0;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  transform: translate(-50%, -50%);
  background: radial-gradient(circle at 35% 28%, #dcae72, #8f6a3a 55%, #5f4628);
  box-shadow:
    2px 3px 5px rgba(10, 6, 3, 0.5),
    inset 0 1px 2px rgba(255, 235, 200, 0.5);
  z-index: 3;
}
.node-pin.multi {
  width: 18px;
  height: 18px;
  background: radial-gradient(circle at 35% 28%, #c07b5e, #96543a 58%, #6e3d24);
}
/* 连接图钉和卡片的细线 */
.node-thread {
  position: absolute;
  left: 50%;
  width: 1px;
  background: rgba(122, 98, 64, 0.65);
}
.tl-node.up .node-thread {
  bottom: 7px;
  height: 15px;
}
.tl-node.down .node-thread {
  top: 7px;
  height: 15px;
}
/* 日期：写在与卡片相对的一侧 */
.node-date {
  position: absolute;
  left: 50%;
  transform: translateX(-50%);
  font-size: 11px;
  color: #6e5f4a;
  letter-spacing: 0.06em;
  white-space: nowrap;
}
.tl-node.up .node-date {
  top: 12px;
}
.tl-node.down .node-date {
  bottom: 12px;
}

/* 常驻小卡 */
.node-card {
  position: absolute;
  left: 50%;
  width: 150px;
  background: #f7f2e4;
  border-radius: 3px;
  padding: 6px 6px 8px;
  box-shadow:
    6px 9px 16px rgba(50, 38, 22, 0.32),
    2px 3px 5px rgba(50, 38, 22, 0.22),
    inset 0 0 0 1px rgba(120, 100, 70, 0.1);
  /* 摆放角 + 拖动时的摆动角（挂饰感） */
  transform: translateX(-50%) rotate(calc(var(--nrot, 0deg) + var(--swing, 0deg)));
  transition: transform 0.24s ease-out, box-shadow 0.18s ease, filter 0.18s ease;
}
.tl-node.up .node-card {
  bottom: 22px;
}
.tl-node.down .node-card {
  top: 22px;
}
.tl-node:hover {
  z-index: 30;
}
.tl-node:hover .node-card {
  /*  hover 只加深投影、不提位移/缩放：点击时卡片不会因 hover 丢失而回弹晃动 */
  box-shadow:
    9px 14px 26px rgba(50, 38, 22, 0.42),
    3px 5px 8px rgba(50, 38, 22, 0.28);
  filter: brightness(1.03);
}
/* 拖动时卡片不响应悬停，摆动交给速度驱动 */
.track-viewport.dragging .tl-node,
.track-viewport.dragging .tl-card {
  pointer-events: none;
}
.tl-node.month {
  width: 112px;
}
.tl-node.month .node-card {
  width: 112px;
}
.tl-node.year {
  width: 84px;
}
.tl-node.year .node-card {
  width: 84px;
}

.mini-cover {
  height: 96px;
  overflow: hidden;
  border-radius: 2px;
  box-shadow: inset 0 0 0 1px rgba(60, 45, 30, 0.14);
}
.tl-node.month .mini-cover {
  height: 68px;
}
.tl-node.year .mini-cover {
  height: 46px;
}
.mini-cover img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.mini-empty {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #e7dfca;
  color: #8a7c66;
  font-size: 12px;
  text-align: center;
  padding: 6px;
}
.mini-title {
  margin-top: 6px;
  font-size: 12px;
  color: #4a3f30;
  line-height: 1.4;
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}
.tl-node.month .mini-title,
.tl-node.year .mini-title {
  font-size: 11px;
  -webkit-line-clamp: 1;
}
.node-count {
  position: absolute;
  top: -8px;
  right: -6px;
  background: #a65c41;
  color: #fdf6e6;
  font-size: 10px;
  border-radius: 8px;
  padding: 0 5px;
  line-height: 15px;
  box-shadow: 2px 2px 4px rgba(50, 38, 22, 0.3);
  z-index: 2;
}

/* 空状态 */
.empty-track {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 18px;
}
.empty-strips {
  width: 260px;
  display: flex;
  flex-direction: column;
  gap: 60px;
}
.empty-strips i {
  height: 22px;
  border-radius: 3px;
  background-color: #98a086;
  background-image: repeating-linear-gradient(90deg, #e8e2cf 0 10px, transparent 10px 24px);
  background-size: auto 9px;
  background-position: center;
  background-repeat: repeat-x;
  box-shadow: 3px 5px 10px rgba(60, 50, 30, 0.28);
}
.empty-strips i:first-child {
  transform: rotate(-0.6deg);
}
.empty-strips i:last-child {
  transform: rotate(0.5deg);
}
.empty-text {
  color: rgba(90, 74, 56, 0.9);
  font-size: 15px;
  letter-spacing: 0.08em;
}

/* 黄铜按钮 */
.btn-brass {
  border: none;
  border-radius: 5px;
  background: linear-gradient(180deg, #c09a62, #96703f 60%, #7a5a30);
  color: #fdf6e6;
  padding: 10px 32px;
  font-size: 15px;
  font-family: var(--font-serif);
  cursor: pointer;
  box-shadow:
    3px 5px 10px rgba(30, 15, 8, 0.4),
    inset 0 1px 0 rgba(255, 235, 200, 0.4);
  transition: filter 0.15s ease;
}
.btn-brass:hover {
  filter: brightness(1.1);
}

/* 回到今天 */
.back-today {
  position: absolute;
  bottom: 24px;
  left: 50%;
  transform: translateX(-50%);
  border: 1px solid rgba(150, 130, 96, 0.55);
  background: #efe7d3;
  color: #5a4c3a;
  padding: 8px 22px;
  border-radius: 16px;
  font-size: 13px;
  box-shadow:
    3px 5px 12px rgba(60, 45, 25, 0.3),
    inset 0 1px 0 rgba(255, 255, 255, 0.5);
  z-index: 30;
  cursor: pointer;
}

/* ================= 展开态：拾起的纸卡 ================= */
.expand-layer {
  position: fixed;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 140;
  /* 柔和的纸色罩层，不用 blur，避免全屏涂抹感 */
  background: rgba(238, 231, 216, 0.55);
}
.expand-card {
  position: relative;
  width: 480px;
  max-height: 88vh;
  background: url(/textures/card-paper.jpg) center / cover;
  border-radius: 4px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  box-shadow:
    14px 22px 44px rgba(50, 38, 22, 0.45),
    4px 6px 12px rgba(50, 38, 22, 0.3);
}
.expand-tape {
  position: absolute;
  top: -2px;
  left: 50%;
  transform: translateX(-50%) rotate(-2deg);
  width: 84px;
  height: 24px;
  background: url(/textures/tape.png) center / 100% 100%;
  filter: drop-shadow(2px 3px 2px rgba(10, 6, 3, 0.3));
  z-index: 2;
}
.expand-back {
  position: absolute;
  top: 12px;
  right: 12px;
  width: 30px;
  height: 30px;
  border-radius: 50%;
  border: 1px solid rgba(150, 130, 96, 0.55);
  background: rgba(239, 231, 211, 0.9);
  color: #5a4c3a;
  font-size: 15px;
  cursor: pointer;
  z-index: 3;
  box-shadow: 2px 3px 6px rgba(50, 38, 22, 0.25);
  transition: filter 0.15s ease;
}
.expand-back:hover {
  filter: brightness(1.06);
}
.expand-photos {
  position: relative;
  height: 240px;
  background: #e4dcc8;
  flex-shrink: 0;
  margin: 14px 14px 0;
  box-shadow: inset 0 0 0 1px rgba(60, 45, 30, 0.18);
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
  color: #8a7c66;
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
  cursor: pointer;
}
.expand-photo-nav button.active {
  background: #fffdf8;
}
.expand-body {
  padding: 20px 24px 24px;
  overflow-y: auto;
}
.expand-meta {
  font-size: 12px;
  color: #8a7c66;
  margin-bottom: 8px;
}
.expand-title {
  font-size: 22px;
  color: #4a3f30;
  margin-bottom: 12px;
}
.expand-excerpt {
  font-size: 14px;
  color: #5a4c3a;
  line-height: 1.9;
  margin-bottom: 16px;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.expand-tags {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}
.tag-chip {
  border: 1px solid rgba(150, 130, 96, 0.55);
  color: #6e5f4a;
  padding: 2px 10px;
  font-size: 12px;
  border-radius: 2px;
  background: rgba(255, 250, 238, 0.5);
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

/* ================= 纵向：活页台账 ================= */
.vertical-view {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 4px 240px 24px 0;
}
.ledger {
  position: relative;
  max-width: 860px;
  background: url(/textures/card-paper.jpg) center / cover;
  border-radius: 4px;
  padding: 32px 40px 32px 72px;
  box-shadow:
    10px 16px 30px rgba(50, 38, 22, 0.35),
    3px 4px 8px rgba(50, 38, 22, 0.26);
}
.ledger-hole {
  position: absolute;
  left: 26px;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: radial-gradient(circle at 40% 35%, #4a4238, #2a2620 70%);
  box-shadow:
    inset 0 2px 3px rgba(0, 0, 0, 0.6),
    0 1px 0 rgba(255, 255, 255, 0.4);
}
.month-capsules {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  padding-bottom: 24px;
  position: sticky;
  top: -32px;
  background: transparent;
  z-index: 10;
}
.v-group {
  margin-bottom: 36px;
}
.v-month {
  font-size: 20px;
  color: #4a3f30;
  margin-bottom: 12px;
}
.v-row {
  display: flex;
  align-items: center;
  gap: 20px;
  height: 84px;
  border-bottom: 1px dashed rgba(122, 107, 92, 0.4);
  cursor: pointer;
  padding: 0 8px;
  transition: background 0.16s ease;
}
.v-row:hover {
  background: rgba(255, 250, 238, 0.55);
}
.v-date {
  width: 40px;
  font-size: 18px;
  color: #8a7c66;
  flex-shrink: 0;
}
.v-thumb {
  width: 80px;
  height: 60px;
  flex-shrink: 0;
  background: #fffdf8;
  padding: 4px;
  border-radius: 2px;
  box-shadow: 2px 3px 6px rgba(60, 45, 30, 0.25);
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
  color: #4a3f30;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.v-excerpt {
  font-size: 13px;
  color: #8a7c66;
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
  background: rgba(255, 250, 238, 0.6);
}
.v-loading {
  text-align: center;
  color: #8a7c66;
  font-size: 13px;
  padding: 24px;
}

/* ================= 底部：细滑块 ================= */
.seek-row {
  display: flex;
  align-items: center;
  gap: 20px;
  height: 48px;
  flex-shrink: 0;
  padding: 0 12px;
}
.seek-btn {
  border: none;
  background: transparent;
  color: #5a4c3a;
  font-size: 26px;
  font-family: var(--font-serif);
  cursor: pointer;
  flex-shrink: 0;
  padding: 0 6px;
  line-height: 1;
  transition: color 0.15s ease, transform 0.15s ease;
}
.seek-btn:hover {
  color: #a65c41;
  transform: scale(1.15);
}
.seek-track {
  position: relative;
  flex: 1;
  height: 36px;
  cursor: pointer;
  touch-action: none;
}
.seek-line {
  position: absolute;
  left: 9px;
  right: 9px;
  top: 50%;
  height: 4px;
  transform: translateY(-50%);
  border-radius: 2px;
  background: linear-gradient(180deg, #9c8259, #7a6240);
  box-shadow:
    2px 3px 5px rgba(50, 38, 22, 0.3),
    0 1px 0 rgba(255, 250, 235, 0.35);
}
.seek-knob {
  position: absolute;
  top: 50%;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: radial-gradient(circle at 35% 28%, #e0ba80, #96703f 55%, #634723);
  transform: translate(-50%, -50%);
  box-shadow:
    3px 4px 8px rgba(10, 6, 3, 0.6),
    inset 0 1px 2px rgba(255, 240, 210, 0.5);
  pointer-events: none;
  transition: transform 0.12s ease;
}
.seek-track.seeking .seek-knob {
  transform: translate(-50%, -50%) scale(1.25);
}

/* 右下角逐月密度纸签 */
.density-tag {
  position: absolute;
  right: 4px;
  bottom: 10px;
  display: flex;
  align-items: flex-end;
  gap: 10px;
  background: #efe7d3;
  border: 1px solid rgba(150, 130, 96, 0.5);
  border-radius: 4px;
  padding: 8px 14px 10px;
  box-shadow:
    3px 4px 10px rgba(60, 45, 25, 0.28),
    inset 0 1px 0 rgba(255, 255, 255, 0.5);
  transform: rotate(0.4deg);
  z-index: 20;
}
.density-tag-year {
  font-size: 12px;
  color: #6e5f4a;
  letter-spacing: 0.1em;
  padding-bottom: 2px;
}
.density-bars {
  display: flex;
  align-items: flex-end;
  gap: 5px;
  height: 16px;
}
.density-bar {
  position: relative;
  width: 8px;
  height: 100%;
  display: flex;
  align-items: flex-end;
  cursor: pointer;
}
.density-bar i {
  width: 100%;
  background: #a65c41;
  border-radius: 1px 1px 0 0;
  transition: transform 0.15s ease;
  transform-origin: bottom;
}
.density-bar:hover i {
  transform: scaleY(1.25);
}
.density-now {
  position: absolute;
  bottom: -4px;
  left: 50%;
  width: 4px;
  height: 4px;
  transform: translateX(-50%) rotate(45deg);
  background: #a65c41;
}

/* ================= 响应式 ================= */
@media (max-width: 1280px) {
  .desk-timeline {
    margin-right: -64px;
    padding-right: 64px;
  }
  .vertical-view {
    padding-right: 0;
  }
}
@media (max-width: 1024px) {
  .desk-timeline {
    margin: -88px -20px -64px;
    padding: 72px 20px 20px;
  }
  .toolbar {
    flex-wrap: wrap;
    height: auto;
    gap: 10px;
    padding-bottom: 8px;
  }
  .cursor {
    margin-left: 0;
  }
}
@media (max-height: 760px) {
  .hero {
    margin-bottom: 8px;
  }
  .hero-title {
    font-size: 30px;
  }
  .hero-sub {
    display: none;
  }
  .toolbar {
    height: 46px;
  }
  .track-inner {
    height: 340px;
  }
  .tl-card {
    height: 270px;
    top: 36px;
  }
  .tl-card.month {
    height: 176px;
    top: 82px;
  }
  .tl-card.year {
    height: 120px;
    top: 110px;
  }
  .film-strip.top {
    top: 12px;
  }
  .film-strip.bottom {
    top: 306px;
  }
  .year-sep {
    top: 6px;
    height: 318px;
  }
  .node-card {
    width: 124px;
  }
  .mini-cover {
    height: 76px;
  }
  .density-tag {
    bottom: 6px;
  }
}
</style>
