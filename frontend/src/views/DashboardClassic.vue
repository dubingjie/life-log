<script setup>
// P1 工作台 · 册页版：严格照 docs/首页版本2.jpg —— 平面卡片布局
// 左侧灰绿抽屉柜（工作台统计卡 + 黄铜拉手 + 小照片/纸签）+ 中央大标题 + 胶片窗卡片带
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { dashboardApi, recordApi } from '../api'

const router = useRouter()

const summary = ref(null)
const records = ref([])

onMounted(async () => {
  summary.value = await dashboardApi.summary()
  const data = await recordApi.list({ page_size: 16 })
  records.value = data.list
})

// ---------- 胶片窗卡片带（拖拽轮播，一屏 4 张） ----------
const viewportRef = ref(null)
const viewportWidth = ref(0)
const GAP = 20
let resizeObserver = null

const cardWidth = computed(() =>
  viewportWidth.value ? (viewportWidth.value - GAP * 3) / 4 : 200,
)
const step = computed(() => cardWidth.value + GAP)
const trackWidth = computed(() =>
  records.value.length ? records.value.length * cardWidth.value + (records.value.length - 1) * GAP : 0,
)
const maxOffset = computed(() => Math.max(0, trackWidth.value - viewportWidth.value))
const offset = ref(0)

function clamp(v) {
  offset.value = Math.min(maxOffset.value, Math.max(0, v))
}

let drag = null
const dragging = ref(false)
let moved = false

function onPointerDown(e) {
  drag = { startX: e.clientX, startOffset: offset.value, lastX: e.clientX, lastT: performance.now(), v: 0 }
  moved = false
}
function onPointerMove(e) {
  if (!drag) return
  const dx = e.clientX - drag.startX
  if (!moved && Math.abs(dx) > 4) {
    moved = true
    dragging.value = true
    viewportRef.value.setPointerCapture(e.pointerId)
  }
  if (!moved) return
  const now = performance.now()
  drag.v = -(e.clientX - drag.lastX) / Math.max(now - drag.lastT, 1)
  drag.lastX = e.clientX
  drag.lastT = now
  clamp(drag.startOffset - dx)
}
function onPointerUp() {
  if (!drag) return
  let v = drag.v * 16
  drag = null
  dragging.value = false
  const stepFn = () => {
    if (Math.abs(v) < 0.5) return
    clamp(offset.value + v)
    v *= 0.94
    requestAnimationFrame(stepFn)
  }
  requestAnimationFrame(stepFn)
}
function onCardClick(id) {
  if (moved) return
  router.push(`/records/${id}`)
}
function page(dir) {
  clamp(offset.value + dir * step.value * 2)
}

onMounted(() => {
  resizeObserver = new ResizeObserver(() => {
    viewportWidth.value = viewportRef.value?.clientWidth ?? 0
    clamp(offset.value)
  })
  if (viewportRef.value) resizeObserver.observe(viewportRef.value)
})
onBeforeUnmount(() => resizeObserver?.disconnect())

const showPager = computed(() => maxOffset.value > 1)
// 原型图里第 3 张卡的编号徽章是赭石色，其余深褐
const badgeColor = (i) => (i % 4 === 2 ? '#c08a45' : '#4a443c')
</script>

<template>
  <div class="classic-page">
    <!-- 左：灰绿抽屉柜 -->
    <aside class="side-panel">
      <!-- 柜子上方悬浮的胶片照片 -->
      <div class="side-film">
        <i v-for="n in 3" :key="'t' + n" class="hole" :style="{ left: 6 + (n - 1) * 14 + 'px', top: '3px' }" />
        <i v-for="n in 3" :key="'b' + n" class="hole" :style="{ left: 6 + (n - 1) * 14 + 'px', bottom: '3px' }" />
        <img v-if="summary?.recent_photo" :src="summary.recent_photo.thumbnail_path" alt="" />
        <div v-else class="side-film-empty" />
      </div>

      <!-- 抽屉一：嵌着工作台统计卡 -->
      <div class="drawer drawer-stats">
        <div class="stats-card">
          <div class="stats-head">
            <span class="stats-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
                <rect x="4" y="3" width="16" height="18" rx="2" />
                <path d="M8 8h8M8 12h8M8 16h5" />
              </svg>
            </span>
            <span class="serif">工作台</span>
            <span class="stats-x">×</span>
          </div>
          <div class="stats-grid">
            <div class="cell" @click="router.push('/growth')">
              <span class="cell-label">连续</span>
              <span class="cell-num serif">{{ summary?.continuous_days ?? 0 }}<small> 天</small></span>
            </div>
            <div class="cell" @click="router.push('/timeline')">
              <span class="cell-label">记录</span>
              <span class="cell-num serif">{{ summary?.record_count ?? 0 }}<small> 篇</small></span>
            </div>
            <div class="cell" @click="router.push('/gallery')">
              <span class="cell-label">照片</span>
              <span class="cell-num serif">{{ summary?.photo_count ?? 0 }}<small> 张</small></span>
            </div>
            <div class="cell" @click="router.push('/works')">
              <span class="cell-label">作品</span>
              <span class="cell-num serif">{{ summary?.work_count ?? 0 }}<small> 个</small></span>
            </div>
          </div>
        </div>
      </div>

      <!-- 抽屉二：贴着小照片，黄铜拉手 -->
      <div class="drawer">
        <div class="decor-photo">
          <span class="decor-tape" />
          <img v-if="records[3]?.cover" :src="records[3].cover.thumbnail_path" alt="" />
          <div v-else class="decor-photo-empty" />
        </div>
        <span class="knob" />
      </div>

      <!-- 抽屉三：露出三张纸签，黄铜拉手 -->
      <div class="drawer">
        <div class="decor-slips">
          <i class="slip red" />
          <i class="slip white" />
          <i class="slip blue" />
        </div>
        <span class="knob" />
      </div>
    </aside>

    <!-- 中：标题 + 胶片窗 -->
    <section class="main-col">
      <header class="hero">
        <h1 class="hero-title serif">我的个人<br />记忆档案</h1>
        <p class="hero-sub serif">照片、文字、项目与热爱，都按时间归档</p>
      </header>

      <!-- 空状态 -->
      <div v-if="summary && summary.record_count === 0" class="empty-guide">
        <p class="guide-title serif">写给未来的自己：先记第一条</p>
        <p class="guide-desc">一段话、一张照片都算数。从今天开始，这里会慢慢长成你的档案馆。</p>
        <button class="btn-primary" @click="router.push('/write')">写第一条</button>
      </div>

      <!-- 胶片窗 -->
      <div v-else class="film-window">
        <span class="window-tape" />
        <div class="window-bar">
          <i class="dot red" />
          <i class="dot green" />
          <span class="window-x">×</span>
        </div>
        <div class="film-line" />
        <div
          ref="viewportRef"
          class="carousel"
          :class="{ dragging }"
          @pointerdown="onPointerDown"
          @pointermove="onPointerMove"
          @pointerup="onPointerUp"
          @pointercancel="onPointerUp"
        >
          <div
            class="carousel-track"
            :style="{ transform: `translateX(${-offset}px)`, width: trackWidth + 'px' }"
          >
            <div
              v-for="(r, i) in records"
              :key="r.id"
              class="col"
              :style="{ width: cardWidth + 'px', marginRight: i < records.length - 1 ? GAP + 'px' : '0' }"
            >
              <div class="card" @click="onCardClick(r.id)">
                <div class="card-photo">
                  <img v-if="r.cover" :src="r.cover.thumbnail_path" loading="lazy" alt="" />
                  <div v-else class="card-photo-empty serif">
                    {{ (r.title || r.excerpt || '').slice(0, 12) }}
                  </div>
                </div>
                <div class="card-title-row">
                  <span class="badge serif" :style="{ background: badgeColor(i) }">{{ i + 1 }}</span>
                  <span class="card-title serif">{{ r.title || '（无题）' }}</span>
                </div>
                <p class="card-excerpt">{{ r.excerpt || ' ' }}</p>
                <div class="card-foot">
                  <span class="foot-icon" />
                  <span
                    class="foot-cat"
                    :style="{ background: r.category?.color || 'var(--color-line)' }"
                  />
                </div>
              </div>
              <span class="card-ring" />
            </div>
          </div>
        </div>
        <div class="film-line" />
        <div v-if="showPager" class="window-pager">
          <button class="pager-btn" :disabled="offset <= 0" @click="page(-1)">‹</button>
          <button class="pager-btn" :disabled="offset >= maxOffset" @click="page(1)">›</button>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.classic-page {
  display: grid;
  grid-template-columns: 280px minmax(0, 1fr);
  gap: 72px;
  align-items: start;
}

/* ================= 左侧灰绿抽屉柜 ================= */
.side-panel {
  position: sticky;
  top: 88px;
  height: calc(100vh - 192px);
  min-height: 500px;
  margin-top: 72px; /* 上方留给悬浮的胶片照片 */
  background: linear-gradient(180deg, #75795a 0%, #6f7355 45%, #676b4d 100%);
  border-radius: 14px;
  padding: 18px 18px 22px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  box-shadow:
    0 16px 36px rgba(60, 55, 35, 0.32),
    inset 0 2px 0 rgba(255, 255, 255, 0.16),
    inset 0 -8px 14px rgba(35, 36, 24, 0.22),
    inset 2px 0 4px rgba(255, 255, 255, 0.05);
}

/* 柜子上方悬浮的胶片照片（原图：浮在柜顶上方，不压柜沿） */
.side-film {
  position: absolute;
  top: -100px;
  left: 48%;
  transform: translateX(-50%) rotate(-5deg);
  width: 96px;
  height: 68px;
  background: #3b3733;
  border-radius: 3px;
  padding: 11px 7px;
  box-shadow: 0 6px 14px rgba(58, 50, 41, 0.35);
}
.side-film .hole {
  position: absolute;
  width: 7px;
  height: 5px;
  background: #cfc8b8;
  border-radius: 1px;
}
.side-film img,
.side-film-empty {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
  background: #8a8478;
}

/* 抽屉：凹槽分隔 + 微凸的抽面 */
.drawer {
  position: relative;
  flex: 1;
  border-radius: 6px;
  background: linear-gradient(180deg, #7e8269 0%, #767a5c 60%, #6e7254 100%);
  box-shadow:
    inset 0 5px 7px -3px rgba(35, 36, 24, 0.6),
    inset 0 -2px 2px rgba(255, 255, 255, 0.1),
    inset 2px 0 3px rgba(35, 36, 24, 0.1),
    0 2px 4px rgba(35, 36, 24, 0.18);
}
.drawer-stats {
  flex: 2.6;
  background: #6b6f52;
  padding: 10px;
  box-shadow:
    inset 0 4px 8px rgba(35, 36, 24, 0.5),
    inset 0 -1px 0 rgba(255, 255, 255, 0.08);
}
.drawer:nth-child(4) {
  flex: 1.5;
}

/* 黄铜圆形拉手（居中， muted 黄铜） */
.knob {
  position: absolute;
  left: 50%;
  top: 50%;
  transform: translate(-50%, -50%);
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: radial-gradient(circle at 35% 30%, #b08a5f, #8f7554 55%, #6e5739);
  box-shadow:
    2px 3px 5px rgba(35, 36, 24, 0.5),
    inset 0 1px 2px rgba(255, 235, 200, 0.45),
    inset 0 -2px 3px rgba(35, 36, 24, 0.3);
}

/* 工作台统计卡 */
.stats-card {
  height: 100%;
  background: #faf7f0;
  border: 1px solid var(--color-line);
  border-radius: 8px;
  padding: 14px 20px 4px;
  box-shadow:
    0 4px 10px rgba(35, 36, 24, 0.35),
    inset 0 1px 0 rgba(255, 255, 255, 0.7);
}
.stats-head {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 17px;
  letter-spacing: 0.06em;
  color: var(--color-text);
  padding-bottom: 10px;
  border-bottom: 1px solid var(--color-line);
}
.stats-icon {
  width: 26px;
  height: 26px;
  border: 1px solid var(--color-line);
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--color-text-2);
}
.stats-icon svg {
  width: 15px;
  height: 15px;
}
.stats-x {
  margin-left: auto;
  color: var(--color-text-2);
  opacity: 0.6;
  cursor: default;
}
.stats-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  height: calc(100% - 52px);
}
.cell {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 6px;
  padding: 8px 4px;
  cursor: pointer;
}
.cell:nth-child(odd) {
  border-right: 1px solid var(--color-line);
  padding-right: 16px;
}
.cell:nth-child(even) {
  padding-left: 16px;
}
.cell:nth-child(-n + 2) {
  border-bottom: 1px solid var(--color-line);
}
.cell:hover .cell-num {
  color: var(--color-accent);
}
.cell-label {
  font-size: 12px;
  color: var(--color-text-2);
  letter-spacing: 0.1em;
}
.cell-num {
  font-size: 30px;
  color: var(--color-text);
  transition: color 0.15s ease;
}
.cell-num small {
  font-size: 13px;
  color: var(--color-text-2);
  margin-left: 2px;
}

/* 抽屉二的小照片 */
.decor-photo {
  position: absolute;
  left: 18px;
  top: 50%;
  transform: translateY(-50%) rotate(4deg);
  width: 88px;
  height: 62px;
  background: var(--color-photo-white);
  padding: 5px;
  border-radius: 3px;
  box-shadow: 0 5px 12px rgba(35, 36, 24, 0.4);
}
.decor-photo img,
.decor-photo-empty {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
  background: #9aa088;
}
.decor-tape {
  position: absolute;
  width: 44px;
  height: 14px;
  top: -7px;
  left: 50%;
  transform: translateX(-50%) rotate(-3deg);
  background: rgba(233, 226, 205, 0.75);
  box-shadow: 0 1px 2px rgba(35, 36, 24, 0.3);
}

/* 抽屉三的纸签 */
.decor-slips {
  position: absolute;
  left: 0;
  right: 0;
  top: -14px;
  display: flex;
  justify-content: center;
  gap: 8px;
  align-items: flex-end;
}
.slip {
  display: block;
  width: 46px;
  border-radius: 2px;
  box-shadow: 0 3px 6px rgba(35, 36, 24, 0.35);
}
.slip.red {
  height: 30px;
  background: #b5553f;
  transform: rotate(3deg);
}
.slip.white {
  height: 24px;
  background: #f4eee1;
  transform: rotate(-2deg);
}
.slip.blue {
  height: 19px;
  background: #93a9c4;
  transform: rotate(-5deg);
}

/* ================= 中央 ================= */
.main-col {
  min-width: 0;
  padding-top: 12px;
}
.hero {
  margin-bottom: 40px;
}
.hero-title {
  font-size: 62px;
  line-height: 1.28;
  letter-spacing: 0.08em;
  color: var(--color-text);
}
.hero-sub {
  margin-top: 22px;
  font-size: 16px;
  letter-spacing: 0.22em;
  color: var(--color-text-2);
}

/* ================= 胶片窗 ================= */
.film-window {
  position: relative;
  background: var(--color-card);
  border: 1px solid var(--color-line);
  border-radius: 12px;
  box-shadow: 0 12px 32px rgba(58, 50, 41, 0.14);
  overflow: hidden;
}
.window-tape {
  position: absolute;
  top: -10px;
  right: 12%;
  width: 54px;
  height: 20px;
  background: rgba(166, 90, 64, 0.92);
  transform: rotate(6deg);
  box-shadow: 0 2px 4px rgba(58, 50, 41, 0.2);
  z-index: 3;
}
.window-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 16px;
}
.dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
}
.dot.red {
  background: #c96a54;
}
.dot.green {
  background: #8a9a5b;
}
.window-x {
  margin-left: auto;
  color: var(--color-text-2);
  opacity: 0.55;
  cursor: default;
  font-size: 15px;
}

/* 胶片条：浅灰底 + 近白方孔（原图取色 #d4cbc4 / #f7f0e6） */
.film-line {
  height: 22px;
  margin: 0 14px;
  border-radius: 3px;
  background-color: #d4cbc4;
  background-image: repeating-linear-gradient(90deg, #f7f0e6 0 11px, transparent 11px 25px);
  background-size: auto 10px;
  background-position: center;
  background-repeat: repeat-x;
  box-shadow: inset 0 1px 1px rgba(58, 50, 41, 0.12);
}

/* 卡片带 */
.carousel {
  overflow: hidden;
  cursor: grab;
  padding: 20px 14px 8px;
}
.carousel.dragging {
  cursor: grabbing;
}
.carousel-track {
  display: flex;
  will-change: transform;
}
.col {
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
}
.card {
  flex: 1;
  background: var(--color-card);
  border: 1px solid var(--color-line);
  border-radius: 8px;
  padding: 10px 10px 12px;
  cursor: pointer;
  transition: transform 0.18s ease, box-shadow 0.18s ease;
}
.card:hover {
  transform: translateY(-4px);
  box-shadow: 0 10px 24px rgba(58, 50, 41, 0.16);
}
/* 每张卡下方的小圆环（胶片挂孔） */
.card-ring {
  align-self: center;
  width: 11px;
  height: 11px;
  margin-top: 12px;
  border: 2px solid #8b6b5c;
  border-radius: 50%;
  flex-shrink: 0;
}
.card-photo {
  aspect-ratio: 4 / 3;
  overflow: hidden;
  border-radius: 4px;
}
.card-photo img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
/* 纯文字记录：米灰底 + 深色字（原型图样式） */
.card-photo-empty {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #ece7da;
  color: var(--color-text-2);
  font-size: 15px;
  text-align: center;
  padding: 12px;
  line-height: 1.6;
}
.card-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 10px;
}
.badge {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  color: #f5f1e6;
  font-size: 11px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.card-title {
  font-size: 15px;
  color: var(--color-text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.card-excerpt {
  margin-top: 6px;
  font-size: 12px;
  color: var(--color-text-2);
  line-height: 1.7;
  height: 40px;
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}
.card-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 10px;
}
/* 底部左侧小方图标 */
.foot-icon {
  width: 12px;
  height: 12px;
  border: 1.5px solid #a29a8a;
  border-radius: 2px;
  position: relative;
}
.foot-icon::after {
  content: '';
  position: absolute;
  left: 2px;
  right: 2px;
  bottom: 2px;
  height: 3px;
  background: #a29a8a;
  border-radius: 1px;
}
.foot-cat {
  width: 26px;
  height: 6px;
  border-radius: 2px;
}

/* 翻页按钮 */
.window-pager {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  padding: 0 16px 14px;
}
.pager-btn {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  border: 1px solid var(--color-line);
  background: transparent;
  color: var(--color-text);
  font-size: 15px;
  cursor: pointer;
  transition: all 0.15s ease;
}
.pager-btn:hover:not(:disabled) {
  background: var(--color-accent);
  border-color: var(--color-accent);
  color: var(--color-photo-white);
}
.pager-btn:disabled {
  opacity: 0.35;
  cursor: default;
}

/* 空状态 */
.empty-guide {
  max-width: 460px;
  margin: 60px auto 0;
  background: var(--color-card);
  border: 1px solid var(--color-line);
  border-radius: 12px;
  padding: 48px 44px;
  text-align: center;
  box-shadow: 0 12px 32px rgba(58, 50, 41, 0.12);
}
.guide-title {
  font-size: 24px;
  margin-bottom: 16px;
}
.guide-desc {
  color: var(--color-text-2);
  margin-bottom: 32px;
  line-height: 1.9;
}
.btn-primary {
  border: none;
  border-radius: 8px;
  background: var(--color-accent);
  color: var(--color-photo-white);
  padding: 12px 40px;
  font-size: 16px;
  font-family: var(--font-serif);
  cursor: pointer;
}
.btn-primary:hover {
  filter: brightness(1.06);
}

/* ================= 响应式 ================= */
@media (max-width: 1280px) {
  .classic-page {
    grid-template-columns: 240px minmax(0, 1fr);
    gap: 48px;
  }
}
@media (max-width: 1024px) {
  .classic-page {
    grid-template-columns: 1fr;
  }
  .side-panel {
    position: static;
    height: auto;
    min-height: 460px;
    margin-top: 96px;
  }
  .hero-title {
    font-size: 44px;
  }
}
@media (max-height: 820px) {
  .hero {
    margin-bottom: 24px;
  }
  .hero-title {
    font-size: 50px;
  }
  .hero-sub {
    margin-top: 12px;
  }
  .card-photo {
    aspect-ratio: auto;
    height: 120px;
  }
}
@media (max-height: 640px) {
  .hero-title {
    font-size: 40px;
  }
  .card-photo {
    height: 88px;
  }
  .card-excerpt {
    height: 20px;
    -webkit-line-clamp: 1;
  }
}
</style>
