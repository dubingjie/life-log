<script setup>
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
</script>

<template>
  <div class="collection-page">
    <!-- A 顶部 -->
    <div class="top-bar">
      <div class="type-tabs">
        <button
          v-for="t in TYPES"
          :key="t.key"
          class="type-tab"
          :class="{ active: activeType === t.key }"
          @click="activeType = t.key; filterStatus = null"
        >
          {{ t.label }} · {{ counts[t.key] || 0 }}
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
      <button class="add-btn" @click="openCreate">＋ 新增</button>
    </div>

    <!-- B 陈列区 -->
    <div v-if="items.length" class="display" :class="`display-${activeType}`">
      <!-- 书：书脊 -->
      <template v-if="activeType === 'book'">
        <div
          v-for="m in items"
          :key="m.id"
          class="book-spine"
          :style="{ height: 180 + ((m.id * 37) % 60) + 'px' }"
          @click="openDetail(m)"
        >
          <span class="spine-title">{{ m.title }}</span>
          <div class="spine-pop paper-card">
            <p class="pop-title serif">{{ m.title }}</p>
            <p class="pop-creator">{{ m.creator }}</p>
            <p class="pop-rating">{{ '◆'.repeat(m.rating || 0) || '未评分' }}</p>
            <p class="pop-remark">{{ m.remark }}</p>
          </div>
        </div>
      </template>

      <!-- 影视：胶片海报墙 -->
      <template v-else-if="activeType === 'movie'">
        <div
          v-for="m in items"
          :key="m.id"
          class="poster"
          @click="openDetail(m)"
        >
          <div class="poster-frame">
            <img v-if="m.cover_path" :src="m.cover_path" loading="lazy" alt="" />
            <div v-else class="poster-empty serif">{{ m.title.slice(0, 6) }}</div>
          </div>
          <div class="poster-info">
            <p class="poster-title">{{ m.title }}</p>
            <p class="poster-meta mono">
              {{ m.rating ? '◆'.repeat(m.rating) : '' }}
              {{ m.finish_at || '' }}
            </p>
          </div>
        </div>
      </template>

      <!-- 音乐：黑胶唱片墙 -->
      <template v-else>
        <div
          v-for="m in items"
          :key="m.id"
          class="vinyl"
          @click="openDetail(m)"
        >
          <div class="vinyl-disc">
            <div class="vinyl-label" :style="{ background: `hsl(${(m.id * 47) % 360}, 25%, 45%)` }">
              <span class="vinyl-title">{{ m.title.slice(0, 4) }}</span>
            </div>
          </div>
          <p class="vinyl-name">{{ m.title }}</p>
          <p class="vinyl-creator">{{ m.creator }}</p>
        </div>
      </template>
    </div>

    <div v-else class="empty-state">
      <div class="empty-icon">▤</div>
      <p>架子还是空的。把最近喜欢的那一本（部 / 首）放上来。</p>
      <button class="btn-primary" @click="openCreate">收录第一个</button>
    </div>

    <!-- C 摘抄墙 -->
    <div v-if="quotes.length" class="quote-wall">
      <p class="section-title serif">摘抄墙</p>
      <div class="quote-strip">
        <div v-for="q in quotes" :key="q.id" class="quote-card" @click="openDetail({ id: q.media_id, title: q.media_title, type: q.media_type })">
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
.top-bar {
  display: flex;
  align-items: center;
  gap: 24px;
  margin-bottom: 40px;
}
.type-tabs {
  display: flex;
  gap: 8px;
}
.type-tab {
  border: 1px solid var(--color-line);
  background: transparent;
  color: var(--color-text-2);
  padding: 8px 20px;
  font-size: 14px;
  font-family: var(--font-body);
  border-radius: 2px;
}
.type-tab.active {
  background: var(--color-accent);
  border-color: var(--color-accent);
  color: var(--color-photo-white);
}
.status-filter {
  display: flex;
  gap: 6px;
}
.status-chip {
  border: 1px solid var(--color-line);
  background: transparent;
  color: var(--color-text-2);
  font-size: 12px;
  padding: 4px 12px;
  border-radius: 2px;
}
.status-chip.active {
  border-color: var(--color-accent);
  color: var(--color-accent);
  background: var(--color-accent-soft);
}
.add-btn {
  margin-left: auto;
  border: 1px solid var(--color-text-2);
  background: transparent;
  color: var(--color-text);
  padding: 8px 20px;
  font-size: 14px;
  border-radius: 8px;
}
.add-btn:hover {
  background: var(--color-bg-deep);
}

/* 书脊 */
.display-book {
  display: flex;
  align-items: flex-end;
  gap: 6px;
  min-height: 280px;
  padding-bottom: 24px;
  border-bottom: 8px solid var(--color-bg-deep);
  flex-wrap: wrap;
}
.book-spine {
  position: relative;
  width: 56px;
  background: var(--color-bg-deep);
  border: 1px solid var(--color-line);
  border-radius: 2px 6px 6px 2px;
  cursor: pointer;
  display: flex;
  align-items: flex-start;
  justify-content: center;
  padding-top: 16px;
  transition: transform 0.24s ease;
  box-shadow: inset 3px 0 6px rgba(58, 50, 41, 0.12);
}
.book-spine:nth-child(3n) { background: #DCD2BE; }
.book-spine:nth-child(3n + 1) { background: #CBD3C4; }
.book-spine:nth-child(3n + 2) { background: #D8C4BC; }
.book-spine:hover {
  transform: translateY(-20px);
  z-index: 10;
}
.spine-title {
  writing-mode: vertical-rl;
  font-size: 13px;
  color: var(--color-text);
  letter-spacing: 0.1em;
  max-height: 85%;
  overflow: hidden;
}
.spine-pop {
  position: absolute;
  left: 64px;
  bottom: 0;
  width: 220px;
  padding: 16px;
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
  color: var(--cat-growth);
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

/* 海报墙 */
.display-movie {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 24px;
}
@media (max-width: 1280px) {
  .display-movie {
    grid-template-columns: repeat(3, 1fr);
  }
}
.poster {
  cursor: pointer;
  transition: transform 0.2s ease;
}
.poster:hover {
  transform: translateY(-4px);
}
.poster-frame {
  aspect-ratio: 3 / 4;
  overflow: hidden;
  border-top: 10px solid var(--color-text);
  border-bottom: 10px solid var(--color-text);
  position: relative;
}
.poster-frame::before,
.poster-frame::after {
  content: '';
  position: absolute;
  left: 0;
  right: 0;
  height: 10px;
  background-image: repeating-linear-gradient(90deg, var(--color-bg) 0 8px, transparent 8px 20px);
  z-index: 1;
}
.poster-frame::before { top: -10px; }
.poster-frame::after { bottom: -10px; }
.poster-frame img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.poster-empty {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--color-bg-deep);
  color: var(--color-text-2);
  font-size: 22px;
  text-align: center;
  padding: 16px;
}
.poster-info {
  padding-top: 10px;
}
.poster-title {
  font-size: 15px;
}
.poster-meta {
  font-size: 11px;
  color: var(--cat-growth);
}

/* 黑胶 */
.display-music {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 24px;
}
@media (max-width: 1280px) {
  .display-music {
    grid-template-columns: repeat(4, 1fr);
  }
}
.vinyl {
  text-align: center;
  cursor: pointer;
}
.vinyl-disc {
  aspect-ratio: 1;
  border-radius: 50%;
  background: repeating-radial-gradient(circle, #2A2520 0 2px, #221E19 2px 4px);
  display: flex;
  align-items: center;
  justify-content: center;
  transition: transform 0.3s ease;
  box-shadow: 0 4px 12px rgba(58, 50, 41, 0.2);
}
.vinyl:hover .vinyl-disc {
  transform: rotate(8deg);
}
.vinyl-label {
  width: 38%;
  height: 38%;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}
.vinyl-title {
  font-size: 11px;
  color: #FFFDF8;
  text-align: center;
}
.vinyl-name {
  font-size: 13px;
  margin-top: 10px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.vinyl-creator {
  font-size: 11px;
  color: var(--color-text-2);
}

/* 摘抄墙 */
.quote-wall {
  margin-top: 56px;
}
.section-title {
  font-size: 20px;
  margin-bottom: 20px;
}
.quote-strip {
  display: flex;
  gap: 20px;
  overflow-x: auto;
  padding-bottom: 16px;
}
.quote-card {
  flex-shrink: 0;
  width: 320px;
  min-height: 180px;
  background: var(--color-card);
  border: 1px solid var(--color-line);
  border-radius: var(--radius-card);
  padding: 24px;
  cursor: pointer;
  transform: rotate(-0.5deg);
  transition: transform 0.2s ease;
}
.quote-card:nth-child(2n) {
  transform: rotate(0.8deg);
}
.quote-card:hover {
  transform: rotate(0) translateY(-4px);
}
.quote-content {
  font-family: var(--font-body);
  font-size: 16px;
  line-height: 1.9;
  font-style: italic;
}
.quote-from {
  margin-top: 16px;
  font-size: 12px;
  color: var(--color-text-2);
  text-align: right;
}

/* 详情抽屉 */
.detail-drawer {
  position: fixed;
  top: 64px;
  right: 0;
  bottom: 32px;
  width: 400px;
  background: var(--color-card);
  border-left: 1px solid var(--color-line);
  padding: 32px;
  overflow-y: auto;
  z-index: 150;
  box-shadow: -8px 0 24px rgba(58, 50, 41, 0.08);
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
  color: var(--cat-growth);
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
  border-top: 1px dashed var(--color-line);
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
  border-bottom: 1px solid var(--color-line);
  background: transparent;
  padding: 8px 2px;
  font-size: 14px;
  color: var(--color-text);
  outline: none;
  font-family: var(--font-body);
}
.text-input:focus {
  border-bottom-color: var(--color-accent);
}
.drawer-actions {
  margin-top: 32px;
  display: flex;
  justify-content: flex-end;
}

/* 表单抽屉 */
.drawer-mask {
  position: fixed;
  inset: 0;
  background: var(--color-mask);
  z-index: 200;
  display: flex;
  justify-content: flex-end;
}
.drawer-form {
  width: 440px;
  height: 100%;
  background: var(--color-card);
  border-left: 1px solid var(--color-line);
  padding: 32px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.field {
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 13px;
  color: var(--color-text-2);
}
.select {
  border: 1px solid var(--color-line);
  background: transparent;
  color: var(--color-text);
  padding: 8px;
  font-family: var(--font-body);
  border-radius: 2px;
  outline: none;
}
.cover-preview {
  width: 120px;
  margin-top: 8px;
  border: 3px solid var(--color-photo-white);
}
.rating-row {
  display: flex;
  gap: 8px;
}
.rating-stamp {
  width: 36px;
  height: 36px;
  border: 1px solid var(--color-line);
  background: transparent;
  color: var(--color-text-2);
  font-size: 14px;
  border-radius: 2px;
  font-family: var(--font-mono);
}
.rating-stamp.active {
  border-color: var(--color-accent);
  color: var(--color-accent);
  background: var(--color-accent-soft);
}
.textarea {
  border: 1px solid var(--color-line);
  background: transparent;
  padding: 10px;
  font-size: 14px;
  color: var(--color-text);
  outline: none;
  font-family: var(--font-body);
  resize: vertical;
  border-radius: 4px;
}
.drawer-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: auto;
  padding-top: 16px;
}
.btn-primary {
  border: none;
  border-radius: 8px;
  background: var(--color-accent);
  color: var(--color-photo-white);
  padding: 10px 28px;
  font-size: 14px;
  font-family: var(--font-serif);
}
.btn-primary:disabled {
  opacity: 0.5;
}
.btn-secondary {
  border: 1px solid var(--color-text-2);
  border-radius: 8px;
  background: transparent;
  color: var(--color-text-2);
  padding: 10px 20px;
  font-size: 14px;
}
.btn-danger {
  margin-right: auto;
  border: 1px solid var(--color-accent);
  background: transparent;
  color: var(--color-accent);
  border-radius: 8px;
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
  color: var(--color-line);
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

@media (max-width: 1024px) {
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
  .type-tab,
  .status-chip {
    flex-shrink: 0;
  }
  .add-btn {
    margin-left: 0;
  }
  .display-movie,
  .display-music {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
