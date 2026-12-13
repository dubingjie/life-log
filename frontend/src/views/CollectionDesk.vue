<script setup>
// P8 收藏馆（案头布景）：木书架 + 胶片海报墙 + 黑胶唱片墙 + 便签摘抄 —— 原型图 6
// 逻辑与册页版一致，视觉重做
import { computed, onMounted, ref, watch } from 'vue'

import { mediaApi, photoApi, quoteApi } from '../api'

const TYPES = [
  { key: 'book', label: '书', statusLabels: ['想读', '在读', '读完', '弃了'] },
  { key: 'movie', label: '影视', statusLabels: ['想看', '在看', '看过', '弃了'] },
  { key: 'music', label: '音乐', statusLabels: ['想听', '在听', '听过', '弃了'] },
]
const activeType = ref('movie')
const filterStatus = ref(null)
const items = ref([])
const counts = ref({})
const quotes = ref([])

// 详情抽屉
const detail = ref(null)
const detailQuotes = ref([])
const newQuote = ref('')

// 新增/编辑抽屉
const drawer = ref(false)
const editing = ref(null)
const form = ref({})

const statusLabels = computed(() => TYPES.find((t) => t.key === activeType.value).statusLabels)

async function load() {
  const params = { page_size: 100 }
  if (activeType.value) params.type = activeType.value
  if (filterStatus.value !== null) params.status = filterStatus.value
  const data = await mediaApi.list(params)
  items.value = data.list
  // 三个类型的计数
  const all = await mediaApi.list({ page_size: 100 })
  const c = {}
  for (const m of all.list) c[m.type] = (c[m.type] || 0) + 1
  counts.value = c
  loadQuotes()
}

async function loadQuotes() {
  const data = await quoteApi.list({ page_size: 20 })
  quotes.value = data.list
}

onMounted(load)
watch([activeType, filterStatus], load)

// ---------- 详情 ----------
async function openDetail(item) {
  detail.value = item
  const data = await quoteApi.list({ media_id: item.id, page_size: 50 })
  detailQuotes.value = data.list
}

async function addQuote() {
  if (!newQuote.value.trim()) return
  await quoteApi.create({ media_id: detail.value.id, content: newQuote.value.trim() })
  newQuote.value = ''
  openDetail(detail.value)
  loadQuotes()
}

// ---------- 新增 / 编辑 ----------
function openCreate() {
  editing.value = null
  form.value = { type: activeType.value, title: '', creator: '', status: 0, rating: null, remark: '' }
  drawer.value = true
}

function openEdit(item) {
  editing.value = item
  form.value = { ...item }
  detail.value = null
  drawer.value = true
}

async function save() {
  if (editing.value) await mediaApi.update(editing.value.id, form.value)
  else await mediaApi.create(form.value)
  drawer.value = false
  load()
}

async function remove() {
  if (!window.confirm(`删除「${editing.value.title}」？`)) return
  await mediaApi.remove(editing.value.id)
  drawer.value = false
  detail.value = null
  load()
}

async function setRating(n) {
  form.value.rating = form.value.rating === n ? null : n
}

async function uploadCover(e) {
  const file = e.target.files[0]
  if (!file) return
  const res = await photoApi.upload(file)
  form.value.cover_path = res.thumbnail_path
  e.target.value = ''
}

const typeLabel = (t) => TYPES.find((x) => x.key === t)?.label ?? t

// 书脊高度与布料色（确定性伪随机）
const SPINE_COLORS = ['#7d6b52', '#5d6b54', '#6e5a63', '#54637a', '#8a6248', '#63705a', '#74584e', '#5c5a72']
function spineStyle(m, i) {
  const h = 190 + ((m.id * 37 + i * 11) % 56)
  const color = SPINE_COLORS[(m.id * 7 + i * 3) % SPINE_COLORS.length]
  return { height: h + 'px', background: `linear-gradient(90deg, ${color} 0%, ${color}dd 18%, ${color} 50%, ${color}cc 100%)` }
}
// 黑胶标签色
function vinylColor(m) {
  return `hsl(${(m.id * 47) % 360}, 28%, 42%)`
}
</script>

<template>
  <div class="desk-collection">
    <!-- A 顶部：类型木牌 + 状态签 + 新增 -->
    <div class="top-bar">
      <div class="type-tabs">
        <button
          v-for="t in TYPES"
          :key="t.key"
          class="type-plate serif"
          :class="{ active: activeType === t.key }"
          @click="activeType = t.key; filterStatus = null"
        >
          {{ t.label }} <span class="plate-count mono">{{ counts[t.key] || 0 }}</span>
        </button>
      </div>
      <div class="status-filter">
        <button
          class="status-chip"
          :class="{ active: filterStatus === null }"
          @click="filterStatus = null"
        >全部</button>
        <button
          v-for="(label, i) in statusLabels"
          :key="i"
          class="status-chip"
          :class="{ active: filterStatus === i }"
          @click="filterStatus = i"
        >{{ label }}</button>
      </div>
      <button class="add-btn" @click="openCreate">＋ 收录</button>
    </div>

    <!-- B 陈列区 -->
    <div v-if="items.length" class="display">
      <!-- 书：木书架 -->
      <div v-if="activeType === 'book'" class="bookshelf">
        <div class="shelf-row">
          <div
            v-for="(m, i) in items"
            :key="m.id"
            class="book-spine"
            :style="spineStyle(m, i)"
            @click="openDetail(m)"
          >
            <span class="spine-title serif">{{ m.title }}</span>
            <span class="spine-band" />
            <div class="spine-pop">
              <p class="pop-title serif">{{ m.title }}</p>
              <p class="pop-creator">{{ m.creator }}</p>
              <p class="pop-rating">{{ '◆'.repeat(m.rating || 0) || '未评分' }}</p>
              <p class="pop-remark">{{ m.remark }}</p>
            </div>
          </div>
        </div>
        <div class="shelf-board" />
      </div>

      <!-- 影视：胶片海报墙 -->
      <div v-else-if="activeType === 'movie'" class="poster-wall">
        <div
          v-for="m in items"
          :key="m.id"
          class="poster"
          @click="openDetail(m)"
        >
          <div class="poster-frame">
            <img v-if="m.cover_path" :src="m.cover_path" loading="lazy" alt="" />
            <div v-else class="poster-empty">
              <span class="pe-seal serif">映</span>
              <p class="pe-title serif">{{ m.title.slice(0, 6) }}</p>
            </div>
          </div>
          <div class="poster-info">
            <p class="poster-title">{{ m.title }}</p>
            <p class="poster-meta mono">
              {{ m.rating ? '◆'.repeat(m.rating) : '' }}
              {{ m.finish_at || '' }}
            </p>
          </div>
        </div>
      </div>

      <!-- 音乐：黑胶唱片墙 -->
      <div v-else class="vinyl-wall">
        <div
          v-for="m in items"
          :key="m.id"
          class="vinyl"
          @click="openDetail(m)"
        >
          <div class="vinyl-disc">
            <div class="vinyl-label" :style="{ background: vinylColor(m) }">
              <span class="vinyl-title">{{ m.title.slice(0, 4) }}</span>
            </div>
            <span class="vinyl-hole" />
          </div>
          <p class="vinyl-name">{{ m.title }}</p>
          <p class="vinyl-creator">{{ m.creator }}</p>
        </div>
      </div>
    </div>

    <div v-else class="empty-state">
      <div class="empty-icon">▤</div>
      <p>架子还是空的。把最近喜欢的那一本（部 / 首）放上来。</p>
      <button class="btn-primary" @click="openCreate">收录第一个</button>
    </div>

    <!-- C 摘抄便签 -->
    <div v-if="quotes.length" class="quote-wall">
      <p class="section-title serif">摘抄</p>
      <div class="quote-strip">
        <div v-for="(q, i) in quotes" :key="q.id" class="quote-note" :class="{ alt: i % 2 }" @click="openDetail({ id: q.media_id, title: q.media_title, type: q.media_type })">
          <span class="note-tape" />
          <p class="quote-content">{{ q.content }}</p>
          <p class="quote-from">——《{{ q.media_title }}》{{ q.position }}</p>
        </div>
      </div>
    </div>

    <!-- 详情抽屉 -->
    <transition name="slide">
      <div v-if="detail" class="detail-drawer" @mouseleave="detail = null">
        <div class="drawer-head">
          <p class="drawer-title serif">{{ detail.title }}</p>
          <span class="drawer-type">{{ typeLabel(detail.type) }}</span>
          <button class="close-btn" @click="detail = null">×</button>
        </div>
        <p class="drawer-creator">{{ detail.creator }}</p>
        <div v-if="detail.rating" class="drawer-rating">{{ '◆'.repeat(detail.rating) }}</div>
        <p v-if="detail.remark" class="drawer-remark">{{ detail.remark }}</p>
        <p v-if="detail.finish_at" class="drawer-date mono">{{ statusLabels[2] }}于 {{ detail.finish_at }}</p>

        <div class="drawer-quotes">
          <p class="side-label">摘抄</p>
          <p v-for="q in detailQuotes" :key="q.id" class="quote-line">
            「{{ q.content }}」<span v-if="q.position" class="quote-pos">{{ q.position }}</span>
          </p>
          <div class="quote-add">
            <input v-model="newQuote" class="text-input" placeholder="记一句被打动的话…" @keydown.enter="addQuote" />
          </div>
        </div>

        <div class="drawer-actions">
          <button class="btn-secondary" @click="openEdit(detail)">编辑</button>
        </div>
      </div>
    </transition>

    <!-- 新增/编辑抽屉 -->
    <transition name="fade">
      <div v-if="drawer" class="drawer-mask" @click.self="drawer = false">
        <div class="drawer-form">
          <p class="drawer-title serif">{{ editing ? '编辑' : '收录新条目' }}</p>
          <label class="field">
            <span>类型</span>
            <select v-model="form.type" class="select">
              <option v-for="t in TYPES" :key="t.key" :value="t.key">{{ t.label }}</option>
            </select>
          </label>
          <label class="field">
            <span>名称</span>
            <input v-model="form.title" class="text-input" maxlength="200" />
          </label>
          <label class="field">
            <span>作者 / 导演 / 歌手</span>
            <input v-model="form.creator" class="text-input" maxlength="100" />
          </label>
          <label class="field">
            <span>封面</span>
            <input type="file" accept=".jpg,.jpeg,.png,.webp" @change="uploadCover" />
            <img v-if="form.cover_path" :src="form.cover_path" class="cover-preview" alt="" />
          </label>
          <label class="field">
            <span>状态</span>
            <select v-model.number="form.status" class="select">
              <option v-for="(l, i) in statusLabels" :key="i" :value="i">{{ l }}</option>
            </select>
          </label>
          <div class="field">
            <span>评分</span>
            <div class="rating-row">
              <button
                v-for="n in 5"
                :key="n"
                class="rating-stamp"
                :class="{ active: (form.rating || 0) >= n }"
                @click="setRating(n)"
              >{{ n }}</button>
            </div>
          </div>
          <label class="field">
            <span>感想</span>
            <textarea v-model="form.remark" class="textarea" rows="3" placeholder="看完 / 听完想留下的那句话" />
          </label>
          <div class="drawer-actions">
            <button v-if="editing" class="btn-danger" @click="remove">删除</button>
            <button class="btn-secondary" @click="drawer = false">取消</button>
            <button class="btn-primary" :disabled="!form.title" @click="save">保存</button>
          </div>
        </div>
      </div>
    </transition>
  </div>
</template>

<style scoped>
/* ============ 案头场景：光源左上，投影统一朝右下 ============ */
.desk-collection {
  margin: -88px -280px -64px -40px;
  padding: 108px 280px 48px 40px;
  min-height: 100vh;
}

/* ============ 顶部：类型木牌 ============ */
.top-bar {
  display: flex;
  align-items: center;
  gap: 24px;
  margin-bottom: 40px;
}
.type-tabs {
  display: flex;
  gap: 14px;
}
.type-plate {
  border: none;
  background: linear-gradient(160deg, #d8c9a8, #c4b28c);
  color: #4a3f30;
  padding: 10px 22px;
  font-size: 17px;
  letter-spacing: 0.14em;
  border-radius: 4px;
  box-shadow:
    4px 6px 12px rgba(12, 8, 4, 0.32),
    inset 0 1px 0 rgba(255, 245, 220, 0.5),
    inset 0 -2px 3px rgba(0, 0, 0, 0.15);
  transition: transform 0.16s ease, filter 0.16s ease;
}
.type-plate:hover {
  filter: brightness(1.05);
}
.type-plate.active {
  background: linear-gradient(160deg, #b06a4d, #96573a);
  color: #fdf6e6;
  transform: translateY(2px);
  box-shadow:
    2px 3px 6px rgba(12, 8, 4, 0.3),
    inset 0 1px 0 rgba(255, 230, 200, 0.3);
}
.plate-count {
  font-size: 12px;
  opacity: 0.75;
  margin-left: 2px;
}
.status-filter {
  display: flex;
  gap: 6px;
}
.status-chip {
  border: 1px solid rgba(122, 107, 92, 0.5);
  background: rgba(244, 238, 225, 0.7);
  color: var(--color-text-2);
  font-size: 12px;
  padding: 4px 12px;
  border-radius: 3px;
  box-shadow: 1px 2px 4px rgba(12, 8, 4, 0.12);
}
.status-chip.active {
  border-color: #a65c41;
  color: #a65c41;
  background: rgba(166, 92, 65, 0.1);
}
.add-btn {
  margin-left: auto;
  border: none;
  border-radius: 4px;
  background: #a65c41;
  color: #fdf6e6;
  padding: 9px 22px;
  font-size: 14px;
  font-family: var(--font-serif);
  letter-spacing: 0.06em;
  box-shadow:
    3px 5px 10px rgba(30, 15, 8, 0.35),
    inset 0 1px 0 rgba(255, 220, 190, 0.3);
}
.add-btn:hover {
  filter: brightness(1.08);
}

/* ============ 书：木书架 ============ */
.bookshelf {
  background:
    repeating-linear-gradient(90deg, rgba(0, 0, 0, 0.04) 0 3px, transparent 3px 7px),
    linear-gradient(180deg, #5a4630, #4a3826);
  border-radius: 8px;
  padding: 28px 28px 0;
  box-shadow:
    12px 18px 32px rgba(12, 8, 4, 0.45),
    inset 0 3px 6px rgba(255, 235, 200, 0.12),
    inset 0 -4px 8px rgba(0, 0, 0, 0.35);
}
.shelf-row {
  display: flex;
  align-items: flex-end;
  gap: 5px;
  min-height: 260px;
  flex-wrap: wrap;
}
.book-spine {
  position: relative;
  width: 54px;
  border-radius: 3px 6px 6px 3px;
  cursor: pointer;
  display: flex;
  align-items: flex-start;
  justify-content: center;
  padding-top: 18px;
  transition: transform 0.24s ease, box-shadow 0.24s ease;
  box-shadow:
    inset 4px 0 8px rgba(0, 0, 0, 0.25),
    inset -2px 0 4px rgba(255, 255, 255, 0.12),
    3px 0 6px rgba(0, 0, 0, 0.3);
}
.book-spine:hover {
  transform: translateY(-18px);
  z-index: 10;
  box-shadow:
    inset 4px 0 8px rgba(0, 0, 0, 0.25),
    6px 10px 16px rgba(0, 0, 0, 0.45);
}
.spine-title {
  writing-mode: vertical-rl;
  font-size: 13px;
  color: rgba(250, 242, 224, 0.92);
  letter-spacing: 0.12em;
  max-height: 78%;
  overflow: hidden;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.4);
}
.spine-band {
  position: absolute;
  top: 8px;
  left: 6px;
  right: 6px;
  height: 3px;
  background: rgba(220, 200, 160, 0.4);
  border-radius: 1px;
}
.shelf-board {
  height: 14px;
  margin: 0 -28px;
  background: linear-gradient(180deg, #6b543a, #4a3826);
  border-radius: 0 0 8px 8px;
  box-shadow:
    0 6px 12px rgba(10, 6, 3, 0.5),
    inset 0 2px 0 rgba(255, 235, 200, 0.15);
}

/* 书脊浮出小卡 */
.spine-pop {
  position: absolute;
  left: 64px;
  bottom: 0;
  width: 220px;
  padding: 16px;
  background: url(/textures/card-paper.jpg) center / cover;
  border-radius: 4px;
  box-shadow: 8px 12px 22px rgba(12, 8, 4, 0.4);
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.2s ease;
  z-index: 20;
}
.book-spine:hover .spine-pop {
  opacity: 1;
}
.pop-title {
  font-size: 16px;
}
.pop-creator {
  font-size: 12px;
  color: var(--color-text-2);
  margin: 4px 0;
}
.pop-rating {
  color: #b8913c;
  font-size: 12px;
  margin: 4px 0;
}
.pop-remark {
  font-size: 12px;
  color: var(--color-text-2);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

/* ============ 影视：胶片海报墙 ============ */
.poster-wall {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 26px;
}
.poster {
  cursor: pointer;
  transition: transform 0.2s ease;
}
.poster:hover {
  transform: translateY(-5px);
}
.poster-frame {
  aspect-ratio: 3 / 4;
  overflow: hidden;
  position: relative;
  border-top: 12px solid #3b3733;
  border-bottom: 12px solid #3b3733;
  box-shadow:
    8px 12px 22px rgba(12, 8, 4, 0.4),
    inset 0 0 0 1px rgba(60, 45, 30, 0.2);
}
.poster-frame::before,
.poster-frame::after {
  content: '';
  position: absolute;
  left: 0;
  right: 0;
  height: 12px;
  background-image: repeating-linear-gradient(90deg, #cfc8b8 0 8px, transparent 8px 20px);
  z-index: 1;
}
.poster-frame::before { top: -12px; }
.poster-frame::after { bottom: -12px; }
.poster-frame img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.poster-empty {
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  padding: 20px;
  text-align: center;
  background:
    linear-gradient(rgba(70, 52, 36, 0.05), rgba(70, 52, 36, 0.13)),
    url(/textures/card-paper.jpg) center / cover;
  box-shadow:
    inset 0 0 0 5px rgba(250, 246, 236, 0.5),
    inset 0 0 0 6px rgba(96, 74, 52, 0.3),
    inset 0 2px 12px rgba(40, 28, 16, 0.18);
}
.poster-empty .pe-seal {
  width: 28px;
  height: 28px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #a65c41;
  color: #f6efe2;
  font-size: 14px;
  transform: rotate(-5deg);
  box-shadow: 1px 2px 5px rgba(40, 24, 14, 0.35);
}
.poster-empty .pe-title {
  writing-mode: vertical-rl;
  font-size: 21px;
  letter-spacing: 0.22em;
  line-height: 1;
  color: #463a2b;
  max-height: 100%;
}
.poster-info {
  padding-top: 12px;
}
.poster-title {
  font-size: 15px;
  color: #4a3f30;
}
.poster-meta {
  font-size: 11px;
  color: #b8913c;
  margin-top: 2px;
}

/* ============ 音乐：黑胶唱片墙 ============ */
.vinyl-wall {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 26px;
}
.vinyl {
  text-align: center;
  cursor: pointer;
}
.vinyl-disc {
  position: relative;
  aspect-ratio: 1;
  border-radius: 50%;
  background:
    radial-gradient(circle at 32% 28%, rgba(255, 255, 255, 0.12), transparent 42%),
    repeating-radial-gradient(circle, #2a2520 0 2px, #221e19 2px 4px);
  display: flex;
  align-items: center;
  justify-content: center;
  transition: transform 0.3s ease;
  box-shadow:
    8px 12px 20px rgba(12, 8, 4, 0.45),
    inset 0 0 0 2px rgba(0, 0, 0, 0.5);
}
.vinyl:hover .vinyl-disc {
  transform: rotate(10deg);
}
.vinyl-label {
  width: 38%;
  height: 38%;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: inset 0 0 0 2px rgba(0, 0, 0, 0.25);
}
.vinyl-title {
  font-size: 11px;
  color: #fdf6e6;
  text-align: center;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.4);
}
.vinyl-hole {
  position: absolute;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #d8d0bc;
  box-shadow: inset 0 1px 2px rgba(0, 0, 0, 0.5);
}
.vinyl-name {
  font-size: 13px;
  margin-top: 12px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: #4a3f30;
}
.vinyl-creator {
  font-size: 11px;
  color: var(--color-text-2);
}

/* ============ 摘抄便签 ============ */
.quote-wall {
  margin-top: 52px;
}
.section-title {
  font-size: 20px;
  margin-bottom: 20px;
  color: #4a3f30;
  letter-spacing: 0.08em;
}
.quote-strip {
  display: flex;
  gap: 22px;
  overflow-x: auto;
  padding: 12px 4px 20px;
}
.quote-note {
  position: relative;
  flex-shrink: 0;
  width: 300px;
  min-height: 150px;
  background: linear-gradient(160deg, #f6eece, #efe4b8);
  padding: 30px 22px 20px;
  cursor: pointer;
  transform: rotate(-0.8deg);
  border-radius: 2px;
  box-shadow:
    6px 10px 18px rgba(12, 8, 4, 0.32),
    inset 0 0 0 1px rgba(120, 100, 70, 0.08);
  transition: transform 0.2s ease;
}
.quote-note.alt {
  background: linear-gradient(160deg, #eef0e0, #e2e6cd);
  transform: rotate(0.6deg);
}
.quote-note:hover {
  transform: rotate(0) translateY(-4px);
}
.note-tape {
  position: absolute;
  width: 64px;
  height: 20px;
  top: -9px;
  left: 50%;
  transform: translateX(-50%) rotate(-2deg);
  background: url(/textures/tape.png) center / 100% 100%;
  filter: drop-shadow(2px 3px 2px rgba(10, 6, 3, 0.3));
}
.quote-content {
  font-size: 15px;
  line-height: 1.9;
  font-style: italic;
  color: var(--color-text);
}
.quote-from {
  margin-top: 14px;
  font-size: 12px;
  color: var(--color-text-2);
  text-align: right;
}

/* ============ 详情抽屉（纸质） ============ */
.detail-drawer {
  position: fixed;
  top: 64px;
  right: 0;
  bottom: 32px;
  width: 400px;
  background: url(/textures/card-paper.jpg) center / cover;
  padding: 32px;
  overflow-y: auto;
  z-index: 150;
  box-shadow: -12px 0 32px rgba(12, 8, 4, 0.4);
}
.slide-enter-active,
.slide-leave-active {
  transition: transform 0.24s ease, opacity 0.24s ease;
}
.slide-enter-from,
.slide-leave-to {
  transform: translateX(40px);
  opacity: 0;
}
.drawer-head {
  display: flex;
  align-items: baseline;
  gap: 12px;
}
.drawer-title {
  font-size: 24px;
  flex: 1;
  color: #4a3f30;
}
.drawer-type {
  font-size: 12px;
  color: var(--color-text-2);
}
.close-btn {
  border: none;
  background: transparent;
  font-size: 22px;
  color: var(--color-text-2);
}
.drawer-creator {
  color: var(--color-text-2);
  margin: 8px 0;
}
.drawer-rating {
  color: #b8913c;
  margin: 12px 0;
}
.drawer-remark {
  font-size: 14px;
  line-height: 1.9;
  margin: 16px 0;
}
.drawer-date {
  font-size: 12px;
  color: var(--color-text-2);
}
.drawer-quotes {
  margin-top: 24px;
  border-top: 1px dashed rgba(122, 107, 92, 0.45);
  padding-top: 16px;
}
.side-label {
  font-size: 12px;
  color: var(--color-text-2);
  letter-spacing: 0.1em;
  margin-bottom: 10px;
}
.quote-line {
  font-size: 14px;
  margin-bottom: 12px;
  font-style: italic;
}
.quote-pos {
  font-size: 11px;
  color: var(--color-text-2);
  font-style: normal;
  margin-left: 8px;
}
.quote-add {
  margin-top: 16px;
}
.text-input {
  width: 100%;
  border: none;
  border-bottom: 1px solid rgba(122, 107, 92, 0.45);
  background: transparent;
  padding: 8px 2px;
  font-size: 14px;
  color: var(--color-text);
  outline: none;
  font-family: var(--font-body);
}
.text-input:focus {
  border-bottom-color: #a65c41;
}
.drawer-actions {
  margin-top: 32px;
  display: flex;
  justify-content: flex-end;
}

/* ============ 表单抽屉 ============ */
.drawer-mask {
  position: fixed;
  inset: 0;
  background: rgba(30, 22, 14, 0.45);
  z-index: 200;
  display: flex;
  justify-content: flex-end;
}
.drawer-form {
  width: 440px;
  height: 100%;
  background: url(/textures/card-paper.jpg) center / cover;
  padding: 32px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 18px;
  box-shadow: -12px 0 32px rgba(12, 8, 4, 0.4);
}
.field {
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 13px;
  color: var(--color-text-2);
}
.select {
  border: 1px solid rgba(122, 107, 92, 0.5);
  background: rgba(253, 250, 243, 0.6);
  color: var(--color-text);
  padding: 8px;
  font-family: var(--font-body);
  border-radius: 3px;
  outline: none;
}
.cover-preview {
  width: 120px;
  margin-top: 8px;
  background: #fdfaf3;
  padding: 4px;
  box-shadow: 2px 3px 6px rgba(12, 8, 4, 0.3);
}
.rating-row {
  display: flex;
  gap: 8px;
}
.rating-stamp {
  width: 36px;
  height: 36px;
  border: 1px solid rgba(122, 107, 92, 0.5);
  background: rgba(253, 250, 243, 0.6);
  color: var(--color-text-2);
  font-size: 14px;
  border-radius: 3px;
  font-family: var(--font-mono);
}
.rating-stamp.active {
  border-color: #a65c41;
  color: #a65c41;
  background: rgba(166, 92, 65, 0.1);
}
.textarea {
  border: 1px solid rgba(122, 107, 92, 0.5);
  background: rgba(253, 250, 243, 0.5);
  padding: 10px;
  font-size: 14px;
  color: var(--color-text);
  outline: none;
  font-family: var(--font-body);
  resize: vertical;
  border-radius: 4px;
  appearance: none;
}
.drawer-form .drawer-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: auto;
  padding-top: 16px;
}
.btn-primary {
  border: none;
  border-radius: 4px;
  background: #a65c41;
  color: #fdf6e6;
  padding: 10px 28px;
  font-size: 14px;
  font-family: var(--font-serif);
  box-shadow:
    3px 5px 10px rgba(30, 15, 8, 0.35),
    inset 0 1px 0 rgba(255, 220, 190, 0.3);
}
.btn-primary:disabled {
  opacity: 0.5;
}
.btn-secondary {
  border: 1px solid rgba(122, 107, 92, 0.55);
  border-radius: 4px;
  background: transparent;
  color: var(--color-text-2);
  padding: 10px 20px;
  font-size: 14px;
}
.btn-danger {
  margin-right: auto;
  border: 1px solid #a65c41;
  background: transparent;
  color: #a65c41;
  border-radius: 4px;
  padding: 10px 20px;
  font-size: 14px;
}

.empty-state {
  text-align: center;
  padding: 96px 0;
  color: var(--color-text-2);
}
.empty-icon {
  font-size: 56px;
  color: rgba(122, 107, 92, 0.5);
  margin-bottom: 16px;
}
.empty-state p {
  margin-bottom: 24px;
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
  .desk-collection {
    margin: -88px -64px -64px -40px;
    padding: 108px 64px 48px 40px;
  }
  .poster-wall {
    grid-template-columns: repeat(3, 1fr);
  }
  .vinyl-wall {
    grid-template-columns: repeat(4, 1fr);
  }
}
@media (max-width: 1024px) {
  .desk-collection {
    margin: -88px -20px -64px;
    padding: 108px 20px 48px;
  }
  .top-bar {
    flex-wrap: wrap;
    gap: 14px;
    margin-bottom: 26px;
  }
  .type-tabs,
  .status-filter {
    width: 100%;
    overflow-x: auto;
    flex-wrap: nowrap;
    padding-bottom: 4px;
  }
  .type-plate,
  .status-chip {
    flex-shrink: 0;
  }
  .add-btn {
    margin-left: 0;
  }
  .poster-wall {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 16px;
  }
  .vinyl-wall {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@media (max-width: 480px) {
  .type-plate {
    padding: 8px 14px;
    font-size: 14px;
  }
}
</style>
