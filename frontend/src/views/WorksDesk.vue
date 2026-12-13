<script setup>
// P6 作品集（案头布景）：桌面上的浏览器窗口卡片墙 —— 原型图 5
// 逻辑与册页版一致，视觉重做
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { workApi } from '../api'

const router = useRouter()

const STATUS_TABS = [
  { key: null, label: '全部' },
  { key: 0, label: '进行中' },
  { key: 1, label: '已完成' },
  { key: 2, label: '已归档' },
]
const STATUS_STYLE = {
  0: { label: '进行中', color: '#B8913C' },
  1: { label: '已完成', color: '#626C59' },
  2: { label: '已归档', color: '#A89A89' },
}

const works = ref([])
const filterStatus = ref(null)
const total = ref(0)

// 新建 / 编辑抽屉
const drawer = ref(false)
const editing = ref(null)
const form = ref({})

async function load() {
  const params = { page_size: 100 }
  if (filterStatus.value !== null) params.status = filterStatus.value
  const data = await workApi.list(params)
  works.value = data.list
  total.value = data.total
}

onMounted(load)

function switchStatus(key) {
  filterStatus.value = key
  load()
}

function openCreate() {
  editing.value = null
  form.value = {
    name: '', intro: '', description: '', tech_stack: [],
    status: 0, preview_url: '', repo_url: '', start_at: '',
  }
  drawer.value = true
}

function openEdit(work, e) {
  e.stopPropagation()
  editing.value = work
  form.value = {
    name: work.name,
    intro: work.intro,
    description: work.description || '',
    tech_stack: [...work.tech_stack],
    status: work.status,
    preview_url: work.preview_url,
    repo_url: work.repo_url,
    start_at: work.start_at || '',
  }
  drawer.value = true
}

const techInput = ref('')

async function save() {
  const payload = {
    ...form.value,
    tech_stack: techInput.value
      ? techInput.value.split(/[,，]/).map((s) => s.trim()).filter(Boolean)
      : form.value.tech_stack,
    start_at: form.value.start_at || null,
  }
  if (editing.value) await workApi.update(editing.value.id, payload)
  else await workApi.create(payload)
  drawer.value = false
  techInput.value = ''
  load()
}

async function remove() {
  if (!window.confirm(`删除作品「${editing.value.name}」？`)) return
  await workApi.remove(editing.value.id)
  drawer.value = false
  load()
}

// 拖拽排序
let dragIndex = null
function onDragStart(i) {
  dragIndex = i
}
function onDragOver(e, i) {
  e.preventDefault()
  if (dragIndex === null || dragIndex === i) return
  const moved = works.value.splice(dragIndex, 1)[0]
  works.value.splice(i, 0, moved)
  dragIndex = i
}
async function onDragEnd() {
  dragIndex = null
  await workApi.sort(works.value.map((w, i) => ({ id: w.id, sort: i + 1 })))
}

// 每张卡片微小倾角（确定性伪随机，-0.8° ~ 0.8°）
function cardRot(i) {
  return (((i * 47) % 16) - 8) / 10
}
</script>

<template>
  <div class="desk-works">
    <!-- 头部：印章 + 标题 + 状态印章筛选 -->
    <div class="page-head">
      <div class="head-left">
        <span class="seal serif">作</span>
        <div>
          <h1 class="page-title serif">作品</h1>
          <p class="page-sub">{{ total }} 个项目，还有更多在路上</p>
        </div>
      </div>
      <div class="status-tabs">
        <button
          v-for="t in STATUS_TABS"
          :key="t.label"
          class="status-stamp"
          :class="{ active: filterStatus === t.key }"
          @click="switchStatus(t.key)"
        >
          {{ t.label }}
        </button>
      </div>
    </div>

    <div class="works-grid">
      <!-- 浏览器窗口卡片 -->
      <div
        v-for="(w, i) in works"
        :key="w.id"
        class="work-card"
        :style="{ transform: `rotate(${cardRot(i)}deg)` }"
        draggable="true"
        @dragstart="onDragStart(i)"
        @dragover="onDragOver($event, i)"
        @dragend="onDragEnd"
        @click="router.push(`/works/${w.id}`)"
      >
        <div class="win-bar">
          <span class="win-dot red" />
          <span class="win-dot yellow" />
          <span class="win-dot green" />
          <span class="win-url mono">{{ w.preview_url ? w.preview_url.replace(/^https?:\/\//, '') : 'local/works/' + w.id }}</span>
        </div>
        <div class="work-cover">
          <img v-if="w.cover" :src="w.cover.thumbnail_path" loading="lazy" alt="" />
          <div v-else class="cover-empty serif">{{ w.name.slice(0, 4) }}</div>
          <span class="cover-hint">查看详情</span>
        </div>
        <div class="work-body">
          <div class="work-name-row">
            <h3 class="work-name serif">{{ w.name }}</h3>
            <span class="status-tag" :style="{ background: STATUS_STYLE[w.status].color }">
              {{ STATUS_STYLE[w.status].label }}
            </span>
          </div>
          <p class="work-intro">{{ w.intro || '（还没有一句话简介）' }}</p>
          <div class="work-foot">
            <div class="tech-row">
              <span v-for="t in w.tech_stack.slice(0, 4)" :key="t" class="tech-chip mono">{{ t }}</span>
              <span v-if="w.tech_stack.length > 4" class="tech-more mono">+{{ w.tech_stack.length - 4 }}</span>
            </div>
            <button class="edit-btn" @click="openEdit(w, $event)">编辑</button>
            <span class="status-dot" :style="{ background: STATUS_STYLE[w.status].color }" :title="STATUS_STYLE[w.status].label" />
          </div>
        </div>
      </div>

      <!-- 新建作品：虚线相框 -->
      <div class="work-card new-card" @click="openCreate">
        <span class="new-plus">＋</span>
        <span class="new-text serif">新建作品</span>
      </div>
    </div>

    <!-- 新建 / 编辑抽屉（纸质面板） -->
    <transition name="fade">
      <div v-if="drawer" class="drawer-mask" @click.self="drawer = false">
        <div class="drawer">
          <p class="drawer-title serif">{{ editing ? '编辑作品' : '新建作品' }}</p>
          <label class="field">
            <span>名称</span>
            <input v-model="form.name" class="text-input" maxlength="200" />
          </label>
          <label class="field">
            <span>一句话简介</span>
            <input v-model="form.intro" class="text-input" maxlength="500" />
          </label>
          <label class="field">
            <span>技术栈（逗号分隔）</span>
            <input v-model="techInput" class="text-input mono" :placeholder="form.tech_stack.join(', ') || 'Vue 3, FastAPI'" />
          </label>
          <label class="field">
            <span>状态</span>
            <select v-model.number="form.status" class="select">
              <option :value="0">进行中</option>
              <option :value="1">已完成</option>
              <option :value="2">已归档</option>
            </select>
          </label>
          <label class="field">
            <span>预览地址</span>
            <input v-model="form.preview_url" class="text-input" placeholder="https://" />
          </label>
          <label class="field">
            <span>仓库地址</span>
            <input v-model="form.repo_url" class="text-input" placeholder="https://github.com/…" />
          </label>
          <label class="field">
            <span>开始时间</span>
            <input v-model="form.start_at" type="date" class="text-input mono" />
          </label>
          <div class="drawer-actions">
            <button v-if="editing" class="btn-danger" @click="remove">删除</button>
            <button class="btn-secondary" @click="drawer = false">取消</button>
            <button class="btn-primary" :disabled="!form.name" @click="save">保存</button>
          </div>
        </div>
      </div>
    </transition>
  </div>
</template>

<style scoped>
/* ============ 案头场景：光源左上，投影统一朝右下 ============ */
.desk-works {
  margin: -88px -280px -64px -40px;
  padding: 108px 280px 48px 40px;
  min-height: 100vh;
}

/* ============ 头部 ============ */
.page-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  margin-bottom: 36px;
}
.head-left {
  display: flex;
  align-items: center;
  gap: 18px;
}
.seal {
  width: 52px;
  height: 52px;
  border-radius: 8px;
  border: 2.5px solid #a65c41;
  color: #a65c41;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 26px;
  transform: rotate(-4deg);
  box-shadow:
    2px 3px 6px rgba(30, 15, 8, 0.18),
    inset 0 0 0 2px rgba(166, 92, 65, 0.25);
  opacity: 0.9;
}
.page-title {
  font-size: 40px;
  color: #4a3f30;
  text-shadow:
    0 1px 0 rgba(255, 250, 235, 0.5),
    0 2px 6px rgba(120, 95, 60, 0.22);
}
.page-sub {
  color: var(--color-text-2);
  font-size: 13px;
  margin-top: 8px;
}

/* 状态印章筛选 */
.status-tabs {
  display: flex;
  gap: 12px;
}
.status-stamp {
  border: 2px dashed rgba(122, 107, 92, 0.55);
  background: transparent;
  color: var(--color-text-2);
  padding: 6px 16px;
  font-size: 14px;
  font-family: var(--font-body);
  letter-spacing: 0.08em;
  border-radius: 4px;
  transition: all 0.16s ease;
}
.status-stamp:hover {
  border-color: rgba(166, 92, 65, 0.6);
  color: #a65c41;
}
.status-stamp.active {
  border: 2px solid #a65c41;
  color: #a65c41;
  background: rgba(244, 238, 225, 0.55);
  box-shadow:
    2px 3px 6px rgba(30, 15, 8, 0.18),
    inset 0 0 0 1px rgba(166, 92, 65, 0.3);
}

/* ============ 浏览器窗口卡片 ============ */
.works-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 28px;
}
.work-card {
  background: url(/textures/card-paper.jpg) center / cover;
  border-radius: 6px;
  overflow: hidden;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  box-shadow:
    10px 16px 30px rgba(12, 8, 4, 0.36),
    3px 5px 10px rgba(12, 8, 4, 0.26),
    inset 0 0 0 1px rgba(120, 100, 70, 0.12);
  transition: transform 0.18s ease, box-shadow 0.18s ease;
}
.work-card:hover {
  transform: rotate(0deg) translateY(-5px) !important;
  box-shadow:
    14px 24px 40px rgba(12, 8, 4, 0.44),
    4px 8px 14px rgba(12, 8, 4, 0.3);
}

/* 窗口栏 */
.win-bar {
  display: flex;
  align-items: center;
  gap: 7px;
  padding: 10px 14px;
  background: rgba(122, 107, 92, 0.14);
  border-bottom: 1px solid rgba(122, 107, 92, 0.25);
}
.win-dot {
  width: 9px;
  height: 9px;
  border-radius: 50%;
  flex-shrink: 0;
  box-shadow: inset 0 -1px 1px rgba(0, 0, 0, 0.2);
}
.win-dot.red {
  background: #c96f5c;
}
.win-dot.yellow {
  background: #d4a94f;
}
.win-dot.green {
  background: #8a9a6b;
}
.win-url {
  margin-left: 8px;
  flex: 1;
  background: rgba(253, 250, 243, 0.7);
  border-radius: 3px;
  font-size: 11px;
  color: var(--color-text-2);
  padding: 3px 10px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  box-shadow: inset 0 1px 2px rgba(60, 45, 30, 0.12);
}

.work-cover {
  position: relative;
  height: 180px;
  overflow: hidden;
  background: rgba(122, 107, 92, 0.12);
}
.work-cover img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.4s ease;
}
.work-card:hover .work-cover img {
  transform: scale(1.04);
}
.cover-empty {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 32px;
  color: var(--color-text-2);
}
.cover-hint {
  position: absolute;
  inset: auto 0 0;
  background: linear-gradient(transparent, rgba(40, 30, 20, 0.55));
  color: #fdf6e6;
  font-size: 12px;
  padding: 20px 12px 8px;
  opacity: 0;
  transition: opacity 0.2s ease;
}
.work-card:hover .cover-hint {
  opacity: 1;
}

.work-body {
  padding: 16px 20px 16px;
  display: flex;
  flex-direction: column;
  flex: 1;
}
.work-name-row {
  display: flex;
  align-items: center;
  gap: 10px;
}
.work-name {
  font-size: 18px;
  color: #4a3f30;
}
.status-tag {
  flex-shrink: 0;
  color: #fdf6e6;
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 2px;
  box-shadow: 1px 2px 4px rgba(30, 15, 8, 0.3);
}
.work-intro {
  font-size: 13px;
  color: var(--color-text-2);
  padding-top: 8px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  min-height: 2.6em;
}
.work-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-top: 12px;
  margin-top: auto;
}
.tech-row {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}
.tech-chip {
  border: 1px solid rgba(122, 107, 92, 0.45);
  color: var(--color-text-2);
  font-size: 11px;
  padding: 1px 8px;
  border-radius: 2px;
  background: rgba(253, 250, 243, 0.5);
}
.tech-more {
  font-size: 11px;
  color: var(--color-text-2);
}
.edit-btn {
  margin-left: auto;
  border: none;
  background: transparent;
  color: var(--color-text-2);
  padding: 2px 8px;
  font-size: 12px;
  cursor: pointer;
}
.edit-btn:hover {
  color: var(--color-accent);
}
.status-dot {
  width: 10px;
  height: 10px;
  margin-left: 6px;
  border-radius: 50%;
  flex-shrink: 0;
  box-shadow: 1px 1px 3px rgba(30, 20, 10, 0.35);
}

/* 新建作品 */
.new-card {
  border: 2px dashed rgba(122, 107, 92, 0.55);
  background: rgba(244, 238, 225, 0.35);
  align-items: center;
  justify-content: center;
  min-height: 320px;
  gap: 12px;
  box-shadow: none;
}
.new-card:hover {
  border-color: #a65c41;
}
.new-plus {
  font-size: 40px;
  color: var(--color-text-2);
}
.new-text {
  font-size: 15px;
  color: var(--color-text-2);
  letter-spacing: 0.08em;
}
.new-card:hover .new-plus,
.new-card:hover .new-text {
  color: #a65c41;
}

/* ============ 抽屉（纸质面板） ============ */
.drawer-mask {
  position: fixed;
  inset: 0;
  background: rgba(30, 22, 14, 0.45);
  z-index: 200;
  display: flex;
  justify-content: flex-end;
}
.drawer {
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
.drawer-title {
  font-size: 22px;
  margin-bottom: 8px;
  color: #4a3f30;
}
.field {
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 13px;
  color: var(--color-text-2);
}
.text-input {
  border: none;
  border-bottom: 1px solid rgba(122, 107, 92, 0.45);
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
.select {
  border: 1px solid rgba(122, 107, 92, 0.5);
  background: rgba(253, 250, 243, 0.6);
  color: var(--color-text);
  padding: 8px;
  font-family: var(--font-body);
  border-radius: 3px;
  outline: none;
}
.drawer-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: auto;
  padding-top: 24px;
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

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

@media (max-width: 1280px) {
  .desk-works {
    margin: -88px -64px -64px -40px;
    padding: 108px 64px 48px 40px;
  }
  .works-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
@media (max-width: 1024px) {
  .desk-works {
    margin: -88px -20px -64px;
    padding: 108px 20px 48px;
  }
}
@media (max-width: 768px) {
  .works-grid {
    grid-template-columns: 1fr;
  }
}
</style>
