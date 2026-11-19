<script setup>
// P1 工作台：复古档案桌面 —— 木桌 + 绿漆档案柜 + 散落的手账卡片
// 光源统一在左上，所有投影朝右下
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { dashboardApi, recordApi } from '../api'

const router = useRouter()

const summary = ref(null)
const records = ref([])

onMounted(async () => {
  document.body.classList.add('desk-mode')
  summary.value = await dashboardApi.summary()
  const data = await recordApi.list({ page_size: 12 })
  records.value = data.list
})
onBeforeUnmount(() => document.body.classList.remove('desk-mode'))

// ---------- 桌面卡片带（拖拽轮播） ----------
const viewportRef = ref(null)
const viewportWidth = ref(0)
const OVERLAP = 14 // 卡片互相压住的宽度
let resizeObserver = null

const cardWidth = computed(() =>
  viewportWidth.value ? (viewportWidth.value + OVERLAP * 3) / 4 : 210,
)
const step = computed(() => cardWidth.value - OVERLAP)
const trackWidth = computed(() =>
  records.value.length ? cardWidth.value + (records.value.length - 1) * step.value : 0,
)
const maxOffset = computed(() => Math.max(0, trackWidth.value - viewportWidth.value))
const offset = ref(0)
const ratio = computed(() => (maxOffset.value ? offset.value / maxOffset.value : 0))

function clamp(v) {
  offset.value = Math.min(maxOffset.value, Math.max(0, v))
}

// 拖拽（确认拖拽后才 capture，保住卡片点击）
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
  clamp(offset.value + dir * step.value)
}

// 底部木尺滑块
const sliderRef = ref(null)
let sliderDrag = false
function sliderSeek(e) {
  const rect = sliderRef.value.getBoundingClientRect()
  const r = Math.min(1, Math.max(0, (e.clientX - rect.left) / rect.width))
  clamp(r * maxOffset.value)
}
function onSliderDown(e) {
  sliderDrag = true
  sliderRef.value.setPointerCapture(e.pointerId)
  sliderSeek(e)
}
function onSliderMove(e) {
  if (sliderDrag) sliderSeek(e)
}
function onSliderUp() {
  sliderDrag = false
}

onMounted(() => {
  resizeObserver = new ResizeObserver(() => {
    viewportWidth.value = viewportRef.value?.clientWidth ?? 0
    clamp(offset.value)
  })
  if (viewportRef.value) resizeObserver.observe(viewportRef.value)
})
onBeforeUnmount(() => resizeObserver?.disconnect())

// 每张卡的摆放角度（确定性伪随机，-2.4° ~ 2.4°）
function rotOf(i) {
  return (((i * 53) % 48) - 24) / 10
}
// 胶带角度与左右偏移
function tapeStyle(i) {
  const r = (((i * 37) % 14) - 7)
  const x = ((i * 29) % 24) - 12
  return { transform: `translateX(calc(-50% + ${x}px)) rotate(${r}deg)` }
}
</script>

<template>
  <div class="desk-page">
    <!-- 左：绿漆档案柜 -->
    <aside class="cabinet">
      <!-- 柜顶：贴着的胶片小照片 -->
      <div class="cab-top-film">
        <div class="film-frame">
          <i v-for="n in 3" :key="'t' + n" class="hole" :style="{ left: 6 + (n - 1) * 14 + 'px', top: '3px' }" />
          <i v-for="n in 3" :key="'b' + n" class="hole" :style="{ left: 6 + (n - 1) * 14 + 'px', bottom: '3px' }" />
          <img v-if="summary?.recent_photo" :src="summary.recent_photo.thumbnail_path" alt="" />
          <div v-else class="film-empty" />
        </div>
        <span class="tape-img" />
      </div>

      <div class="cab-body">
        <!-- 抽屉一：拉开，统计纸卡探出来 -->
        <div class="cab-drawer open">
          <div class="cab-cavity">
            <div class="cab-panel">
              <div class="panel-head">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
                  <rect x="4" y="3" width="16" height="18" rx="2" />
                  <path d="M8 8h8M8 12h8M8 16h5" />
                </svg>
                <span class="serif">工作台</span>
                <span class="panel-x">×</span>
              </div>
              <div class="panel-grid">
                <div class="cell" @click="router.push('/growth')">
                  <span class="cell-label">连续</span>
                  <span class="cell-num mono">{{ summary?.continuous_days ?? 0 }}<small> 天</small></span>
                </div>
                <div class="cell" @click="router.push('/timeline')">
                  <span class="cell-label">记录</span>
                  <span class="cell-num mono">{{ summary?.record_count ?? 0 }}<small> 篇</small></span>
                </div>
                <div class="cell" @click="router.push('/gallery')">
                  <span class="cell-label">照片</span>
                  <span class="cell-num mono">{{ summary?.photo_count ?? 0 }}<small> 张</small></span>
                </div>
                <div class="cell" @click="router.push('/works')">
                  <span class="cell-label">作品</span>
                  <span class="cell-num mono">{{ summary?.work_count ?? 0 }}<small> 个</small></span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- 抽屉二：贴着一张小胶片 -->
        <div class="cab-drawer">
          <div class="cab-mini-film">
            <div class="film-frame small">
              <img v-if="records[3]?.cover" :src="records[3].cover.thumbnail_path" alt="" />
              <div v-else class="film-empty" />
            </div>
            <span class="tape-img small" />
          </div>
          <span class="cab-knob" />
        </div>

        <!-- 抽屉三：半开，露出文件 -->
        <div class="cab-drawer ajar">
          <div class="cab-papers">
            <i class="paper-red" />
            <i class="paper-white" />
            <i class="paper-blue" />
          </div>
          <span class="cab-knob" />
        </div>

        <!-- 抽屉四：火漆印 -->
        <div class="cab-drawer">
          <span class="cab-knob" />
          <span class="cab-seal serif">札</span>
        </div>
      </div>
    </aside>

    <!-- 中：标题 + 桌面卡片带 -->
    <section class="hero-col">
      <header class="hero">
        <h1 class="hero-title serif">我的个人记忆档案</h1>
        <p class="hero-sub serif">照片、文字、项目与热爱，都按时间归档</p>
      </header>

      <!-- 空状态：桌上一张引导纸卡 -->
      <div v-if="summary && summary.record_count === 0" class="empty-guide paper-card-real">
        <span class="tape-img guide-tape" />
        <p class="guide-title serif">写给未来的自己：先记第一条</p>
        <p class="guide-desc">一段话、一张照片都算数。从今天开始，这里会慢慢长成你的档案馆。</p>
        <button class="btn-primary" @click="router.push('/write')">写第一条</button>
      </div>

      <div v-else class="desk-stage">
        <div class="film-strip top" />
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
              :style="{
                width: cardWidth + 'px',
                marginRight: i < records.length - 1 ? -OVERLAP + 'px' : '0',
                zIndex: i,
              }"
            >
              <div class="card" :style="{ '--rot': rotOf(i) + 'deg' }" @click="onCardClick(r.id)">
                <span class="card-tape" :style="tapeStyle(i)" />
                <div class="card-photo">
                  <img v-if="r.cover" :src="r.cover.thumbnail_path" loading="lazy" alt="" />
                  <div v-else class="card-photo-empty serif">
                    {{ (r.title || r.excerpt || '').slice(0, 10) }}
                  </div>
                </div>
                <div class="card-title-row">
                  <span
                    class="badge"
                    :style="{ background: r.category?.color || 'var(--color-line)' }"
                  >{{ i + 1 }}</span>
                  <span class="card-title serif">{{ r.title || '（无题）' }}</span>
                </div>
                <p class="card-excerpt">{{ r.excerpt || ' ' }}</p>
                <div class="card-foot">
                  <span class="foot-date mono">{{ r.created_at.slice(0, 10) }}</span>
                  <span class="foot-dash" />
                  <span
                    class="foot-cat"
                    :style="{ background: r.category?.color || 'transparent' }"
                  />
                </div>
              </div>
            </div>
          </div>
        </div>
        <div class="desk-controls">
          <button class="nav-btn" @click="page(-1)">‹</button>
          <div
            ref="sliderRef"
            class="slider"
            @pointerdown="onSliderDown"
            @pointermove="onSliderMove"
            @pointerup="onSliderUp"
            @pointercancel="onSliderUp"
          >
            <div class="slider-knob" :style="{ left: `calc(${(ratio * 100).toFixed(2)}% )` }" />
          </div>
          <button class="nav-btn" @click="page(1)">›</button>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
/* ============ 桌面场景：光源左上，投影统一朝右下 ============ */
.desk-page {
  display: grid;
  grid-template-columns: 300px 1fr;
  gap: 56px;
  margin: -88px -280px -64px -40px;
  padding: 64px 280px 48px 40px;
  min-height: 100vh;
  box-shadow: inset 0 0 160px rgba(90, 70, 45, 0.22);
  overflow: hidden;
}

/* ================= 档案柜 ================= */
.cabinet {
  position: relative;
  padding-top: 76px;
  filter: drop-shadow(18px 26px 32px rgba(10, 6, 3, 0.55));
}
.cab-body {
  height: 100%;
  background: url(/textures/cabinet-green.jpg) center / cover;
  border-radius: 14px;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  box-shadow:
    inset 0 2px 0 rgba(255, 255, 255, 0.22),
    inset 0 -4px 8px rgba(0, 0, 0, 0.3),
    inset 3px 0 6px rgba(255, 255, 255, 0.06);
}

/* 柜顶胶片照片 */
.cab-top-film {
  position: absolute;
  top: -22px;
  left: 50%;
  transform: translateX(-50%) rotate(-5deg);
  z-index: 3;
}
.film-frame {
  position: relative;
  width: 108px;
  height: 76px;
  background: #3b3733;
  border-radius: 3px;
  padding: 12px 8px;
  box-shadow:
    6px 9px 14px rgba(10, 6, 3, 0.5),
    inset 0 1px 0 rgba(255, 255, 255, 0.12);
}
.film-frame.small {
  width: 84px;
  height: 60px;
  padding: 10px 6px;
}
.film-frame img,
.film-empty {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
  background: #8a8478;
}
.film-frame .hole {
  position: absolute;
  width: 7px;
  height: 5px;
  background: #cfc8b8;
  border-radius: 1px;
}

/* 胶带（程序纹理，两端压痕） */
.tape-img {
  position: absolute;
  width: 64px;
  height: 20px;
  top: -9px;
  left: 50%;
  transform: translateX(-50%) rotate(3deg);
  background: url(/textures/tape.png) center / 100% 100%;
  filter: drop-shadow(2px 3px 2px rgba(10, 6, 3, 0.35));
}
.tape-img.small {
  width: 44px;
  height: 14px;
  top: -6px;
}

/* 抽屉 */
.cab-drawer {
  position: relative;
  flex: 1;
  background: url(/textures/cabinet-green.jpg) center / cover;
  border-radius: 6px;
  box-shadow:
    inset 0 -4px 6px rgba(0, 0, 0, 0.28),
    inset 0 2px 2px rgba(255, 255, 255, 0.14),
    0 3px 5px rgba(0, 0, 0, 0.3);
}
.cab-drawer.open {
  flex: 3.1;
  background: #3f4230;
  box-shadow:
    inset 0 6px 14px rgba(0, 0, 0, 0.6),
    inset 0 -2px 3px rgba(255, 255, 255, 0.05);
}
.cab-cavity {
  position: absolute;
  inset: 10px 8px;
  overflow: visible;
}
.cab-panel {
  position: relative;
  margin-top: -16px;
  background: url(/textures/card-paper.jpg) center / cover;
  border-radius: 4px;
  padding: 14px 18px 22px;
  box-shadow:
    8px 12px 20px rgba(10, 6, 3, 0.5),
    2px 3px 6px rgba(10, 6, 3, 0.4),
    inset 0 0 0 1px rgba(120, 100, 70, 0.12);
  transform: rotate(-0.6deg);
  height: calc(100% + 8px);
}
.panel-head {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 19px;
  letter-spacing: 0.06em;
  color: var(--color-text);
  padding-bottom: 10px;
  border-bottom: 1px solid rgba(122, 107, 92, 0.35);
}
.panel-head svg {
  width: 18px;
  height: 18px;
  color: var(--color-text-2);
}
.panel-x {
  margin-left: auto;
  color: var(--color-text-2);
  opacity: 0.6;
  cursor: default;
}
.panel-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  grid-template-rows: 1fr 1fr;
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
  border-right: 1px solid rgba(122, 107, 92, 0.3);
  padding-right: 14px;
}
.cell:nth-child(even) {
  padding-left: 14px;
}
.cell:nth-child(-n + 2) {
  border-bottom: 1px solid rgba(122, 107, 92, 0.3);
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
  font-size: 26px;
  color: var(--color-text);
  transition: color 0.15s ease;
}
.cell-num small {
  font-size: 13px;
  color: var(--color-text-2);
  margin-left: 2px;
}

.cab-knob {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  width: 26px;
  height: 26px;
  border-radius: 50%;
  background: radial-gradient(circle at 35% 28%, #d4ad74, #8a6a42 52%, #543e22);
  box-shadow:
    3px 5px 8px rgba(0, 0, 0, 0.5),
    inset 0 -2px 3px rgba(0, 0, 0, 0.35),
    inset 0 2px 2px rgba(255, 235, 200, 0.4);
}
.cab-mini-film {
  position: absolute;
  left: 20px;
  top: 50%;
  transform: translateY(-50%) rotate(6deg);
}
.cab-drawer.ajar {
  overflow: visible;
  background:
    linear-gradient(180deg, #33362a 0 14px, transparent 14px),
    url(/textures/cabinet-green.jpg) center / cover;
}
.cab-papers {
  position: absolute;
  left: 0;
  right: 0;
  top: -24px;
  height: 40px;
  display: flex;
  align-items: flex-end;
  justify-content: center;
  gap: 6px;
  z-index: 2;
}
.cab-papers i {
  display: block;
  width: 52px;
  border-radius: 2px 2px 0 0;
  box-shadow:
    3px -2px 5px rgba(10, 6, 3, 0.3),
    inset 0 1px 0 rgba(255, 255, 255, 0.3);
}
.paper-red {
  height: 36px;
  background: linear-gradient(160deg, #b5553f, #9c4636);
  transform: rotate(4deg);
}
.paper-white {
  height: 29px;
  background: linear-gradient(160deg, #f4eee1, #e2dac6);
  transform: rotate(-2deg);
}
.paper-blue {
  height: 23px;
  background: linear-gradient(160deg, #93a9c4, #7d93b0);
  transform: rotate(-6deg);
}
.cab-seal {
  position: absolute;
  right: 26px;
  bottom: 16px;
  width: 54px;
  height: 54px;
  border-radius: 50%;
  background: radial-gradient(circle at 38% 30%, #c08460, #96573a 58%, #6e3d24);
  color: rgba(255, 238, 214, 0.9);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 26px;
  text-shadow: 0 -1px 2px rgba(0, 0, 0, 0.4);
  box-shadow:
    4px 6px 10px rgba(10, 6, 3, 0.45),
    inset 0 0 0 4px rgba(0, 0, 0, 0.14),
    inset 0 3px 4px rgba(255, 220, 190, 0.35);
  transform: rotate(-8deg);
}

/* ================= 中央 ================= */
.hero-col {
  display: flex;
  flex-direction: column;
  min-width: 0;
  padding-top: 44px;
}
.hero {
  margin-bottom: 20px;
}
.hero-title {
  font-size: 50px;
  letter-spacing: 0.06em;
  line-height: 1.3;
  color: #4a3f30;
  text-shadow:
    0 1px 0 rgba(255, 250, 235, 0.5),
    0 2px 6px rgba(120, 95, 60, 0.25);
}
.hero-sub {
  margin-top: 10px;
  font-size: 16px;
  letter-spacing: 0.2em;
  color: rgba(90, 74, 56, 0.85);
  text-shadow: 0 1px 0 rgba(255, 250, 235, 0.4);
}

/* 桌面卡片带 */
.desk-stage {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  position: relative;
}

/* 两条散落的胶片（装饰） */
.film-strip {
  height: 34px;
  background: url(/textures/film-strip.png) left center / auto 100% repeat-x;
  border-radius: 3px;
  filter: drop-shadow(5px 7px 8px rgba(10, 6, 3, 0.45));
  opacity: 0.95;
  flex-shrink: 0;
}
.film-strip.top {
  transform: rotate(-0.7deg);
  margin-bottom: 12px;
  margin-right: 8%;
}



.carousel {
  flex: 1;
  min-height: 0;
  overflow: visible;
  cursor: grab;
  position: relative;
}
.carousel.dragging {
  cursor: grabbing;
}
.carousel-track {
  height: 100%;
  display: flex;
  align-items: center;
  will-change: transform;
}
.col {
  flex-shrink: 0;
  position: relative;
  padding-top: 14px; /* 给胶带留位 */
}

/* 纸质卡片：厚度 + 翘角 + 层叠 */
.card {
  position: relative;
  background: url(/textures/card-paper.jpg) center / cover;
  border-radius: 4px;
  padding: 12px 12px 14px;
  cursor: pointer;
  transform: rotate(var(--rot));
  box-shadow:
    10px 16px 28px rgba(12, 8, 4, 0.42),
    3px 5px 10px rgba(12, 8, 4, 0.32),
    inset 0 0 0 1px rgba(120, 100, 70, 0.1);
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}
/* 纸张厚度：右侧与底部的纸边 */
.card::before {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: 4px;
  box-shadow:
    inset -3px -4px 0 rgba(150, 130, 96, 0.28),
    inset 2px 2px 0 rgba(255, 255, 255, 0.55);
  pointer-events: none;
}
/* 右下角翘边 */
.card::after {
  content: '';
  position: absolute;
  right: 0;
  bottom: 0;
  width: 26px;
  height: 26px;
  background: linear-gradient(
    315deg,
    rgba(0, 0, 0, 0) 44%,
    rgba(50, 38, 24, 0.28) 50%,
    #e6ddc8 56%,
    #faf5e9 100%
  );
  border-radius: 0 0 4px 0;
  pointer-events: none;
}
.card:hover {
  transform: rotate(0deg) translateY(-8px) scale(1.03);
  z-index: 60;
  box-shadow:
    14px 24px 40px rgba(12, 8, 4, 0.5),
    4px 8px 14px rgba(12, 8, 4, 0.36),
    inset 0 0 0 1px rgba(120, 100, 70, 0.1);
}

.card-tape {
  position: absolute;
  width: 76px;
  height: 24px;
  top: -11px;
  left: 50%;
  background: url(/textures/tape.png) center / 100% 100%;
  filter: drop-shadow(2px 3px 2px rgba(10, 6, 3, 0.3));
  z-index: 2;
  pointer-events: none;
}

.card-photo {
  aspect-ratio: 4 / 3;
  overflow: hidden;
  border-radius: 2px;
  box-shadow:
    inset 0 0 0 1px rgba(60, 45, 30, 0.18),
    inset 0 2px 6px rgba(60, 45, 30, 0.18);
}
.card-photo img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
.card-photo-empty {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(214, 205, 191, 0.5);
  color: var(--color-text-2);
  font-size: 15px;
  text-align: center;
  padding: 12px;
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
  color: #fffdf8;
  font-size: 11px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: 1px 2px 3px rgba(30, 20, 10, 0.35);
}
.card-title {
  font-size: 16px;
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
  gap: 8px;
  margin-top: 8px;
}
.foot-date {
  font-size: 11px;
  color: var(--color-text-2);
}
.foot-dash {
  flex: 1;
  border-bottom: 1px dashed rgba(122, 107, 92, 0.45);
}
.foot-cat {
  width: 12px;
  height: 12px;
  border-radius: 2px;
  flex-shrink: 0;
  box-shadow: 1px 1px 2px rgba(30, 20, 10, 0.3);
}

/* 控制区：黄铜圆钮 + 木尺 */
.desk-controls {
  display: flex;
  align-items: center;
  gap: 20px;
  padding-top: 12px;
  flex-shrink: 0;
}
.nav-btn {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  border: none;
  background: radial-gradient(circle at 35% 28%, #d4ad74, #8a6a42 55%, #5f4628);
  color: #fdf6e6;
  font-size: 17px;
  cursor: pointer;
  flex-shrink: 0;
  box-shadow:
    3px 5px 10px rgba(10, 6, 3, 0.5),
    inset 0 2px 2px rgba(255, 235, 200, 0.35),
    inset 0 -2px 3px rgba(0, 0, 0, 0.3);
  transition: filter 0.15s ease;
}
.nav-btn:hover {
  filter: brightness(1.12);
}
.slider {
  position: relative;
  flex: 1;
  height: 24px;
  border-radius: 3px;
  cursor: pointer;
  background:
    repeating-linear-gradient(90deg, rgba(30, 20, 10, 0.5) 0 1px, transparent 1px 12px),
    repeating-linear-gradient(90deg, rgba(30, 20, 10, 0.6) 0 1px, transparent 1px 60px),
    linear-gradient(180deg, #8a6c48, #6e543a 55%, #5a422c);
  background-size: 100% 7px, 100% 12px, 100% 100%;
  background-position: bottom, bottom, center;
  background-repeat: no-repeat;
  box-shadow:
    4px 6px 12px rgba(10, 6, 3, 0.45),
    inset 0 1px 0 rgba(255, 235, 200, 0.25),
    inset 0 -2px 3px rgba(0, 0, 0, 0.3);
}
.slider-knob {
  position: absolute;
  top: 50%;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: radial-gradient(circle at 35% 28%, #e0ba80, #96703f 55%, #634723);
  transform: translate(-50%, -50%);
  box-shadow:
    2px 3px 6px rgba(10, 6, 3, 0.55),
    inset 0 1px 2px rgba(255, 240, 210, 0.5);
}

/* 空状态纸卡 */
.paper-card-real {
  position: relative;
  align-self: center;
  margin-top: 60px;
  width: 460px;
  background: url(/textures/card-paper.jpg) center / cover;
  border-radius: 4px;
  padding: 48px 44px;
  text-align: center;
  transform: rotate(-1deg);
  box-shadow:
    10px 16px 28px rgba(12, 8, 4, 0.42),
    3px 5px 10px rgba(12, 8, 4, 0.32);
}
.guide-tape {
  width: 80px;
  height: 24px;
  top: -11px;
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
  border-radius: 4px;
  background: #a65c41;
  color: #fdf6e6;
  padding: 12px 40px;
  font-size: 16px;
  font-family: var(--font-serif);
  box-shadow:
    3px 5px 10px rgba(30, 15, 8, 0.4),
    inset 0 1px 0 rgba(255, 220, 190, 0.3);
  cursor: pointer;
}
.btn-primary:hover {
  filter: brightness(1.08);
}

@media (max-width: 1280px) {
  .desk-page {
    grid-template-columns: 1fr;
    margin-right: -64px;
    padding-right: 64px;
  }
  .cabinet {
    display: none;
  }
}
@media (max-width: 1024px) {
  .desk-page {
    margin: -88px -20px -64px;
    padding: 64px 20px 48px;
    min-height: 100vh;
  }
  .hero-title {
    font-size: 36px;
  }
}

/* ============ 矮视口适配：内容随高度收缩，避免底部被挡 ============ */
@media (max-height: 820px) {
  .hero-col {
    padding-top: 24px;
  }
  .hero {
    margin-bottom: 12px;
  }
  .hero-title {
    font-size: 44px;
  }
  .hero-sub {
    margin-top: 6px;
    font-size: 15px;
  }
  .film-strip.top {
    margin-bottom: 8px;
  }
  .desk-controls {
    padding-top: 8px;
  }
  .card-photo {
    aspect-ratio: auto;
    height: 128px;
  }
  .cabinet {
    padding-top: 56px;
  }
  .cab-top-film {
    top: -12px;
    transform: translateX(-50%) rotate(-5deg) scale(0.85);
  }
  .cab-panel {
    padding: 10px 14px 16px;
  }
  .cell-num {
    font-size: 22px;
  }
  .panel-head {
    font-size: 16px;
    padding-bottom: 6px;
  }
  .panel-grid {
    height: calc(100% - 40px);
  }
}

@media (max-height: 700px) {
  .hero-col {
    padding-top: 14px;
  }
  .hero-title {
    font-size: 36px;
  }
  .hero-sub {
    font-size: 14px;
  }
  .card-photo {
    height: 96px;
  }
  .card-excerpt {
    height: 20px;
    -webkit-line-clamp: 1;
  }
  .card {
    padding: 10px 10px 12px;
  }
  .cab-top-film {
    display: none;
  }
  .cabinet {
    padding-top: 24px;
  }
  .cell-num {
    font-size: 19px;
  }
  .cell-label {
    font-size: 11px;
  }
}

@media (max-height: 580px) {
  .hero-title {
    font-size: 30px;
  }
  .hero-sub {
    display: none;
  }
  .film-strip.top {
    display: none;
  }
  .card-photo {
    height: 72px;
  }
  .card-excerpt {
    display: none;
  }
}
</style>
