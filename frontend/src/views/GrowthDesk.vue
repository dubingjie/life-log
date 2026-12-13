<script setup>
// P9 目标与成长（案头布景）：纸质愿望卡 + 荣誉奖状墙 + 情绪纸带 + 年度拼贴 —— 原型图 7
// 逻辑与册页版一致，视觉重做
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { goalApi, recordApi } from '../api'

const router = useRouter()

const SECTIONS = [
  { key: 'wishes', label: '愿望' },
  { key: 'achievements', label: '成就' },
  { key: 'emotions', label: '情绪' },
  { key: 'annual', label: '年度回顾' },
]

const wishes = ref([])
const achievements = ref([])
const emotionData = ref(null)
const year = new Date().getFullYear()

// 新增愿望
const newWishTitle = ref('')
async function addWish() {
  if (!newWishTitle.value.trim()) return
  await goalApi.createWish({ title: newWishTitle.value.trim(), status: 0, progress: 0 })
  newWishTitle.value = ''
  loadWishes()
}

async function loadWishes() {
  const data = await goalApi.wishes()
  wishes.value = data.list
}

const doingWishes = computed(() => wishes.value.filter((w) => w.status === 1))
const todoWishes = computed(() => wishes.value.filter((w) => w.status === 0))
const doneWishes = computed(() => wishes.value.filter((w) => w.status === 2))
const shelvedWishes = computed(() => wishes.value.filter((w) => w.status === 3))

async function startWish(wish) {
  await goalApi.updateWish(wish.id, { status: 1 })
  loadWishes()
}

async function finishWish(wish) {
  await goalApi.updateWish(wish.id, { status: 2, progress: 100 })
  loadWishes()
}

async function shelveWish(wish) {
  const reason = window.prompt('为什么放下它？（这句话也会留在档案里）')
  if (!reason?.trim()) return
  await goalApi.updateWish(wish.id, { status: 3, shelve_reason: reason.trim() })
  loadWishes()
}

async function updateProgress(wish, value) {
  wish.progress = value
  await goalApi.updateWish(wish.id, { progress: value })
}

async function removeWish(wish) {
  if (!window.confirm(`删除愿望「${wish.title}」？`)) return
  await goalApi.removeWish(wish.id)
  loadWishes()
}

// 成就
const newAchievementTitle = ref('')
async function loadAchievements() {
  const data = await goalApi.achievements()
  achievements.value = data.list
}

async function addAchievement() {
  if (!newAchievementTitle.value.trim()) return
  await goalApi.createAchievement({ title: newAchievementTitle.value.trim(), is_pinned: false })
  newAchievementTitle.value = ''
  loadAchievements()
}

async function togglePin(a) {
  await goalApi.updateAchievement(a.id, {
    title: a.title, remark: a.remark, wish_id: a.wish_id,
    finish_at: a.finish_at, is_pinned: !a.is_pinned,
  })
  loadAchievements()
}

async function removeAchievement(a) {
  if (!window.confirm(`删除成就「${a.title}」？`)) return
  await goalApi.removeAchievement(a.id)
  loadAchievements()
}

// 情绪
const EMOTION_COLORS = {
  很好: '#C98A4B',
  愉快: '#B8913C',
  开心: '#B8913C',
  平静: '#94A8BE',
  疲惫: '#8B7355',
  低落: '#5C5148',
  复杂: '#7A6B5C',
}
const emotionMap = computed(() => {
  const map = {}
  for (const d of emotionData.value?.days ?? []) map[d.date] = d.emotion
  return map
})

function dayEmotion(month, day) {
  const key = `${year}-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`
  return emotionMap.value[key]
}

async function checkToday(emotion) {
  const today = new Date()
  const dateStr = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`
  await goalApi.checkEmotion({ emotion, record_date: dateStr })
  loadEmotions()
}

const todayStr = (() => {
  const t = new Date()
  return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, '0')}-${String(t.getDate()).padStart(2, '0')}`
})()

async function loadEmotions() {
  emotionData.value = await goalApi.emotionSummary(year)
}

// 年度回顾
const yearCovers = ref([])
const pinnedRecords = ref([])
const generating = ref(false)

async function loadAnnual() {
  // 每月封面：取当月第一张有图记录的封面
  const data = await recordApi.list({ page: 1, page_size: 100, has_photo: true })
  const byMonth = {}
  for (const r of data.list) {
    const m = r.created_at.slice(0, 7)
    if (!byMonth[m] && r.cover) byMonth[m] = { month: Number(m.slice(5)), cover: r.cover, title: r.title || r.excerpt }
  }
  yearCovers.value = Object.values(byMonth)
  const pinned = await recordApi.list({ page: 1, page_size: 5 })
  pinnedRecords.value = pinned.list.filter((r) => r.is_pinned)
}

async function generatePoster() {
  generating.value = true
  try {
    const canvas = document.createElement('canvas')
    canvas.width = 1080
    const ctx = canvas.getContext('2d')
    const covers = yearCovers.value
    const rows = Math.ceil(covers.length / 3)
    const H = 480 + rows * 300 + pinnedRecords.value.length * 90 + 240
    canvas.height = H

    // 纸底
    ctx.fillStyle = '#F2EDE4'
    ctx.fillRect(0, 0, 1080, H)
    ctx.fillStyle = '#3A3229'
    ctx.font = '64px "Noto Serif SC", serif'
    ctx.textAlign = 'center'
    ctx.fillText(`${year} · 年度回顾`, 540, 140)
    ctx.font = '28px "Noto Serif SC", serif'
    ctx.fillStyle = '#7A6B5C'
    ctx.fillText('照片、文字、项目与热爱，都按时间归档', 540, 200)

    // 数据
    ctx.font = '32px "JetBrains Mono", monospace'
    ctx.fillStyle = '#3A3229'
    const s = summaryCache
    ctx.fillText(`记录 ${s?.record_count ?? 0} · 照片 ${s?.photo_count ?? 0} · 作品 ${s?.work_count ?? 0}`, 540, 280)

    // 月份拼贴
    let y = 360
    const cellW = 300
    const gap = 30
    const startX = (1080 - (cellW * 3 + gap * 2)) / 2
    for (let i = 0; i < covers.length; i++) {
      const col = i % 3
      const row = Math.floor(i / 3)
      const x = startX + col * (cellW + gap)
      const cy = y + row * 300
      try {
        const img = await loadImg(covers[i].cover.thumbnail_path)
        // 白边
        ctx.fillStyle = '#FFFDF8'
        ctx.fillRect(x - 8, cy - 8, cellW + 16, 236)
        ctx.drawImage(img, x, cy, cellW, 200)
      } catch {
        ctx.fillStyle = '#E8E1D5'
        ctx.fillRect(x, cy, cellW, 200)
      }
      ctx.fillStyle = '#7A6B5C'
      ctx.font = '22px "JetBrains Mono", monospace'
      ctx.textAlign = 'left'
      ctx.fillText(`${covers[i].month} 月`, x, cy + 240)
    }
    y += rows * 300 + 40

    // 高光
    ctx.textAlign = 'left'
    ctx.fillStyle = '#3A3229'
    ctx.font = '36px "Noto Serif SC", serif'
    ctx.fillText('高光时刻', 80, y)
    y += 50
    ctx.font = '26px "Noto Serif SC", serif'
    ctx.fillStyle = '#7A6B5C'
    for (const r of pinnedRecords.value) {
      ctx.fillText(`· ${r.title || r.excerpt}`, 100, y)
      y += 70
    }

    const a = document.createElement('a')
    a.href = canvas.toDataURL('image/png')
    a.download = `${year}-年度回顾.png`
    a.click()
  } finally {
    generating.value = false
  }
}

function loadImg(src) {
  return new Promise((resolve, reject) => {
    const img = new Image()
    img.crossOrigin = 'anonymous'
    img.onload = () => resolve(img)
    img.onerror = reject
    img.src = src
  })
}

let summaryCache = null

function scrollTo(key) {
  document.getElementById(`growth-${key}`)?.scrollIntoView({ behavior: 'smooth' })
}

onMounted(async () => {
  loadWishes()
  loadAchievements()
  loadEmotions()
  loadAnnual()
  const { dashboardApi } = await import('../api')
  summaryCache = await dashboardApi.summary()
})
</script>
<template>
  <div class="desk-growth">
    <!-- A 入口纸签 -->
    <div class="section-tabs">
      <button v-for="s in SECTIONS" :key="s.key" class="section-tab serif" @click="scrollTo(s.key)">
        {{ s.label }}
      </button>
    </div>

    <!-- B 愿望区 -->
    <section id="growth-wishes" class="block">
      <h2 class="block-title serif"><span class="dot" />愿望</h2>
      <div class="wish-input-row">
        <input v-model="newWishTitle" class="text-input" placeholder="写一个愿望，给它一个开始…" @keydown.enter="addWish" />
        <button class="btn-primary" @click="addWish">记下来</button>
      </div>
      <div class="wish-columns">
        <div class="wish-col paper-note">
          <span class="note-pin red" />
          <p class="col-title">正在做</p>
          <div v-for="w in doingWishes" :key="w.id" class="wish-card">
            <p class="wish-title">{{ w.title }}</p>
            <div class="wish-progress">
              <input
                type="range"
                min="0"
                max="100"
                :value="w.progress"
                @change="updateProgress(w, Number($event.target.value))"
              />
              <span class="mono">{{ w.progress }}%</span>
            </div>
            <p class="wish-meta">
              <span v-if="w.expect_finish_at" class="mono">目标 {{ w.expect_finish_at }}</span>
              <span v-if="w.related_record_count">{{ w.related_record_count }} 条相关记录</span>
            </p>
            <div class="wish-actions">
              <button class="text-btn" @click="finishWish(w)">完成 ✓</button>
              <button class="text-btn" @click="shelveWish(w)">搁置</button>
              <button class="text-btn danger" @click="removeWish(w)">删除</button>
            </div>
          </div>
          <p v-if="!doingWishes.length" class="empty-hint">还没有正在推进的。</p>
        </div>

        <div class="wish-col paper-note green">
          <span class="note-pin green" />
          <p class="col-title">想去做</p>
          <div v-for="w in todoWishes" :key="w.id" class="todo-row">
            <span class="todo-box" @click="startWish(w)">□</span>
            <span class="todo-title">{{ w.title }}</span>
            <span class="todo-actions">
              <button class="text-btn" @click="startWish(w)">开始</button>
              <button class="text-btn danger" @click="removeWish(w)">×</button>
            </span>
          </div>
          <p v-if="!todoWishes.length" class="empty-hint">想做的事会排在这里。</p>
        </div>

        <div class="wish-col paper-note yellow">
          <span class="note-pin" />
          <p class="col-title">已完成 / 放下了</p>
          <div v-for="w in doneWishes" :key="w.id" class="done-stamp">
            {{ w.title }} ✓
            <span v-if="w.finish_at" class="done-date mono">{{ w.finish_at }}</span>
          </div>
          <div v-for="w in shelvedWishes" :key="w.id" class="shelved-row">
            <p class="shelved-title">{{ w.title }}</p>
            <p class="shelved-reason">放下了：{{ w.shelve_reason }}</p>
          </div>
          <p v-if="!doneWishes.length && !shelvedWishes.length" class="empty-hint">
            完成和放下都会被记住。
          </p>
        </div>
      </div>
    </section>

    <!-- C 成就墙：荣誉奖状 -->
    <section id="growth-achievements" class="block">
      <h2 class="block-title serif"><span class="dot" />成就墙</h2>
      <div class="wish-input-row">
        <input v-model="newAchievementTitle" class="text-input" placeholder="今天有什么值得盖章的事？" @keydown.enter="addAchievement" />
        <button class="btn-primary" @click="addAchievement">盖章</button>
      </div>
      <div class="achievement-wall">
        <div
          v-for="(a, i) in achievements"
          :key="a.id"
          class="certificate"
          :style="{ transform: `rotate(${((i * 41) % 12 - 6) / 6}deg)` }"
        >
          <span class="cert-ribbon" />
          <p class="cert-head serif">荣誉证书</p>
          <p class="cert-title serif">{{ a.title }}</p>
          <p v-if="a.remark" class="cert-remark">{{ a.remark }}</p>
          <span class="cert-stamp">{{ (a.finish_at || a.created_at.slice(0, 10)).slice(5).replace('-', '.') }}</span>
          <div class="cert-actions">
            <button class="text-btn" :class="{ active: a.is_pinned }" @click="togglePin(a)">
              {{ a.is_pinned ? '已展示在首页' : '展示在首页' }}
            </button>
            <button class="text-btn danger" @click="removeAchievement(a)">×</button>
          </div>
        </div>
      </div>
      <p v-if="!achievements.length" class="empty-hint">每一张奖状都值得贴上来。</p>
    </section>

    <!-- D 情绪区 -->
    <section id="growth-emotions" class="block">
      <h2 class="block-title serif"><span class="dot" />情绪</h2>
      <div class="today-check paper-note flat">
        <span class="today-label">今天感觉：</span>
        <button
          v-for="(color, name) in EMOTION_COLORS"
          :key="name"
          class="emotion-btn"
          :style="{ '--e-color': color }"
          :class="{ active: emotionMap[todayStr] === name }"
          @click="checkToday(name)"
        >
          {{ name }}
        </button>
      </div>
      <div class="year-band paper-note flat">
        <div class="year-band-inner">
          <div v-for="m in 12" :key="m" class="month-group">
            <div class="month-cells">
              <span
                v-for="d in 31"
                :key="d"
                v-show="d <= new Date(year, m, 0).getDate()"
                class="day-cell"
                :style="{ background: dayEmotion(m, d) ? EMOTION_COLORS[dayEmotion(m, d)] : 'transparent' }"
                :title="`${m}月${d}日${dayEmotion(m, d) ? ' · ' + dayEmotion(m, d) : ''}`"
              />
            </div>
            <span class="month-label mono">{{ m }}</span>
          </div>
        </div>
        <div v-if="emotionData?.monthly.length" class="monthly-dist">
          <div v-for="m in emotionData.monthly" :key="m.month" class="dist-item">
            <span class="dist-emotion" :style="{ color: EMOTION_COLORS[m.dominant_emotion] }">{{ m.dominant_emotion }}</span>
            <span class="dist-month mono">{{ m.month }}月</span>
          </div>
        </div>
        <p v-if="emotionData" class="summary-text">{{ emotionData.summary_text }}</p>
      </div>
    </section>

    <!-- E 年度回顾 -->
    <section id="growth-annual" class="block">
      <h2 class="block-title serif"><span class="dot" />年度回顾 · {{ year }}</h2>
      <div v-if="yearCovers.length" class="year-collage">
        <div v-for="(c, i) in yearCovers" :key="c.month" class="collage-item" :style="{ transform: `rotate(${((i * 29) % 10 - 5) / 3}deg)` }">
          <img :src="c.cover.thumbnail_path" loading="lazy" alt="" />
          <span class="collage-label serif">{{ c.month }}月</span>
        </div>
      </div>
      <div v-if="pinnedRecords.length" class="highlights paper-note flat">
        <p class="col-title">高光时刻</p>
        <div v-for="r in pinnedRecords" :key="r.id" class="highlight-row" @click="router.push(`/records/${r.id}`)">
          <span class="highlight-title">{{ r.title || r.excerpt }}</span>
          <span class="highlight-date mono">{{ r.created_at.slice(0, 10) }}</span>
        </div>
      </div>
      <button class="btn-primary poster-btn" :disabled="generating" @click="generatePoster">
        {{ generating ? '正在生成…' : '生成长图' }}
      </button>
    </section>
  </div>
</template>

<style scoped>
/* ============ 案头场景：光源左上，投影统一朝右下 ============ */
.desk-growth {
  margin: -88px -280px -64px -40px;
  padding: 108px 280px 48px 40px;
  min-height: 100vh;
}

/* 入口纸签 */
.section-tabs {
  display: flex;
  gap: 12px;
  margin-bottom: 44px;
  position: sticky;
  top: 64px;
  padding: 12px 0;
  z-index: 50;
}
.section-tab {
  border: none;
  background: linear-gradient(160deg, #f1e8d2, #e3d8bd);
  color: var(--color-text-2);
  padding: 9px 28px;
  font-size: 15px;
  letter-spacing: 0.1em;
  border-radius: 3px 8px 8px 3px;
  box-shadow:
    4px 6px 10px rgba(12, 8, 4, 0.28),
    inset 0 0 0 1px rgba(120, 100, 70, 0.14);
  transition: transform 0.16s ease, color 0.16s ease;
}
.section-tab:hover {
  transform: translateX(4px);
  color: #a65c41;
}

.block {
  margin-bottom: 72px;
  scroll-margin-top: 120px;
}
.block-title {
  font-size: 26px;
  margin-bottom: 22px;
  color: #4a3f30;
  display: flex;
  align-items: center;
  gap: 12px;
  text-shadow: 0 1px 0 rgba(255, 250, 235, 0.5);
}
.dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: radial-gradient(circle at 35% 28%, #d4755c, #a34c38 55%, #6e2f20);
  box-shadow: 2px 3px 4px rgba(10, 6, 3, 0.4);
}
.col-title {
  font-size: 14px;
  color: var(--color-text-2);
  letter-spacing: 0.08em;
  margin-bottom: 16px;
}

/* 通用纸质便签容器 */
.paper-note {
  position: relative;
  background: url(/textures/card-paper.jpg) center / cover;
  border-radius: 5px;
  padding: 26px 24px 22px;
  box-shadow:
    8px 12px 22px rgba(12, 8, 4, 0.3),
    inset 0 0 0 1px rgba(120, 100, 70, 0.12);
}
.paper-note.green {
  background: linear-gradient(160deg, #eef0e0, #e2e6cd);
}
.paper-note.yellow {
  background: linear-gradient(160deg, #f6eece, #efe4b8);
}
.paper-note.flat {
  padding: 20px 24px;
}
.note-pin {
  position: absolute;
  top: -8px;
  left: 50%;
  transform: translateX(-50%);
  width: 15px;
  height: 15px;
  border-radius: 50%;
  background: radial-gradient(circle at 35% 28%, #d4ad74, #96703f 55%, #634723);
  box-shadow: 2px 4px 5px rgba(10, 6, 3, 0.45), inset 0 1px 2px rgba(255, 240, 210, 0.5);
  z-index: 2;
}
.note-pin.red {
  background: radial-gradient(circle at 35% 28%, #d4755c, #a34c38 55%, #6e2f20);
}
.note-pin.green {
  background: radial-gradient(circle at 35% 28%, #8a9a6b, #6b7a4d 55%, #47522f);
}

.wish-input-row {
  display: flex;
  gap: 12px;
  max-width: 560px;
  margin-bottom: 30px;
}
.text-input {
  flex: 1;
  border: none;
  border-bottom: 1px solid rgba(122, 107, 92, 0.5);
  background: transparent;
  padding: 8px 2px;
  font-size: 15px;
  color: var(--color-text);
  outline: none;
  font-family: var(--font-body);
}
.text-input:focus {
  border-bottom-color: #a65c41;
}
.btn-primary {
  border: none;
  border-radius: 4px;
  background: #a65c41;
  color: #fdf6e6;
  padding: 9px 24px;
  font-size: 14px;
  font-family: var(--font-serif);
  letter-spacing: 0.06em;
  box-shadow:
    3px 5px 10px rgba(30, 15, 8, 0.35),
    inset 0 1px 0 rgba(255, 220, 190, 0.3);
}
.btn-primary:hover:not(:disabled) {
  filter: brightness(1.08);
}
.btn-primary:disabled {
  opacity: 0.5;
}

.wish-columns {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  gap: 28px;
  align-items: start;
}
.wish-card {
  margin-bottom: 16px;
  border-bottom: 1px dashed rgba(122, 107, 92, 0.45);
  padding-bottom: 14px;
}
.wish-card:last-of-type {
  border-bottom: none;
}
.wish-title {
  font-size: 15px;
  margin-bottom: 12px;
  color: var(--color-text);
}
.wish-progress {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}
.wish-progress input {
  flex: 1;
  accent-color: #6b7a4d;
}
.wish-progress .mono {
  font-size: 12px;
  color: var(--color-text-2);
}
.wish-meta {
  display: flex;
  gap: 16px;
  font-size: 11px;
  color: var(--color-text-2);
  margin-bottom: 10px;
}
.wish-actions {
  display: flex;
  gap: 12px;
}
.text-btn {
  border: none;
  background: transparent;
  color: var(--color-text-2);
  font-size: 12px;
  padding: 0;
}
.text-btn:hover,
.text-btn.danger:hover {
  color: #a65c41;
}
.text-btn.active {
  color: #6b7a4d;
}
.empty-hint {
  font-size: 13px;
  color: var(--color-text-2);
  opacity: 0.75;
}

.todo-row {
  display: flex;
  align-items: center;
  gap: 12px;
  height: 52px;
  border-bottom: 1px dashed rgba(122, 107, 92, 0.45);
}
.todo-box {
  cursor: pointer;
  color: var(--color-text-2);
  font-size: 18px;
}
.todo-box:hover {
  color: #6b7a4d;
}
.todo-title {
  flex: 1;
  font-size: 14px;
  color: var(--color-text);
}
.todo-actions {
  display: flex;
  gap: 8px;
}

.done-stamp {
  display: inline-block;
  border: 1.5px solid #6b7a4d;
  color: #6b7a4d;
  padding: 6px 14px;
  margin: 0 12px 12px 0;
  font-size: 13px;
  transform: rotate(-1.5deg);
  border-radius: 2px;
  background: rgba(253, 250, 243, 0.5);
}
.done-date {
  font-size: 11px;
  margin-left: 8px;
  opacity: 0.8;
}
.shelved-row {
  border-left: 2px solid rgba(122, 107, 92, 0.4);
  padding: 8px 12px;
  margin-bottom: 12px;
}
.shelved-title {
  font-size: 14px;
  color: var(--color-text-2);
  text-decoration: line-through;
}
.shelved-reason {
  font-size: 12px;
  color: var(--color-text-2);
  opacity: 0.8;
}

/* ============ 成就墙：荣誉奖状 ============ */
.achievement-wall {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(270px, 1fr));
  gap: 26px;
}
.certificate {
  position: relative;
  height: 190px;
  background: url(/textures/card-paper.jpg) center / cover;
  border: 2px solid #8a7c66;
  outline: 1px solid #8a7c66;
  outline-offset: 4px;
  padding: 20px 24px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  box-shadow:
    8px 12px 22px rgba(12, 8, 4, 0.35),
    inset 0 0 0 1px rgba(120, 100, 70, 0.1);
}
.cert-ribbon {
  position: absolute;
  top: -8px;
  left: 50%;
  transform: translateX(-50%);
  width: 44px;
  height: 16px;
  background: radial-gradient(circle at 35% 30%, #d4ad74, #96703f 60%, #634723);
  border-radius: 50% / 40%;
  box-shadow: 2px 3px 5px rgba(10, 6, 3, 0.4);
}
.cert-head {
  font-size: 13px;
  letter-spacing: 0.3em;
  color: var(--color-text-2);
  margin-bottom: 10px;
}
.cert-title {
  font-size: 19px;
  color: #4a3f30;
}
.cert-remark {
  font-size: 12px;
  color: var(--color-text-2);
  margin-top: 8px;
}
.cert-stamp {
  position: absolute;
  right: 16px;
  bottom: 14px;
  border: 2px solid #a65c41;
  color: #a65c41;
  font-size: 11px;
  padding: 4px 9px;
  border-radius: 50%;
  transform: rotate(-12deg);
  font-family: var(--font-mono);
  opacity: 0.9;
}
.cert-actions {
  position: absolute;
  top: 8px;
  right: 8px;
  display: flex;
  gap: 8px;
  opacity: 0;
  transition: opacity 0.16s ease;
}
.certificate:hover .cert-actions {
  opacity: 1;
}

/* ============ 情绪 ============ */
.today-check {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 28px;
  flex-wrap: wrap;
  transform: rotate(-0.3deg);
}
.today-label {
  font-size: 14px;
  color: var(--color-text);
}
.emotion-btn {
  border: 1.5px solid var(--e-color);
  background: rgba(253, 250, 243, 0.5);
  color: var(--e-color);
  padding: 6px 18px;
  font-size: 13px;
  border-radius: 3px;
  font-family: var(--font-body);
  box-shadow: 1px 2px 4px rgba(12, 8, 4, 0.12);
}
.emotion-btn.active {
  background: var(--e-color);
  color: #fdf6e6;
}
.year-band {
  transform: rotate(0.2deg);
}
.year-band-inner {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 22px;
}
.month-group {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.month-cells {
  display: flex;
  gap: 1px;
  height: 40px;
}
.day-cell {
  width: 8px;
  border: 1px solid rgba(122, 107, 92, 0.4);
  border-radius: 1px;
  background: rgba(253, 250, 243, 0.5);
}
.month-label {
  font-size: 11px;
  color: var(--color-text-2);
  text-align: center;
}
.monthly-dist {
  display: flex;
  gap: 24px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}
.dist-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}
.dist-emotion {
  font-size: 14px;
}
.dist-month {
  font-size: 11px;
  color: var(--color-text-2);
}
.summary-text {
  font-size: 15px;
  color: var(--color-text);
}

/* ============ 年度回顾 ============ */
.year-collage {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
  gap: 24px;
  margin-bottom: 40px;
}
.collage-item {
  position: relative;
  aspect-ratio: 3 / 2;
  overflow: hidden;
  background: #fdfaf3;
  padding: 8px 8px 26px;
  box-shadow:
    6px 10px 18px rgba(12, 8, 4, 0.32),
    inset 0 0 0 1px rgba(120, 100, 70, 0.1);
}
.collage-item img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
.collage-label {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 4px;
  text-align: center;
  font-size: 13px;
  color: #6b5d49;
  letter-spacing: 0.1em;
}
.highlights {
  margin-bottom: 36px;
  transform: rotate(-0.2deg);
}
.highlight-row {
  display: flex;
  justify-content: space-between;
  padding: 12px 8px;
  border-bottom: 1px dashed rgba(122, 107, 92, 0.45);
  cursor: pointer;
  border-radius: 3px;
}
.highlight-row:hover {
  background: rgba(122, 107, 92, 0.1);
}
.highlight-title {
  font-size: 15px;
}
.highlight-date {
  font-size: 12px;
  color: var(--color-text-2);
}
.poster-btn {
  padding: 12px 40px;
  font-size: 16px;
}

@media (max-width: 1280px) {
  .desk-growth {
    margin: -88px -64px -64px -40px;
    padding: 108px 64px 48px 40px;
  }
}
@media (max-width: 1024px) {
  .desk-growth {
    margin: -88px -20px -64px;
    padding: 108px 20px 48px;
  }
  .wish-columns {
    grid-template-columns: 1fr;
  }
}
</style>
