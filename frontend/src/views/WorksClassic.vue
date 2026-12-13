<script setup>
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
</script>

<template>
  <div class="works-page">
    <div class="page-head">
      <div>
        <h1 class="page-title serif">作品</h1>
        <p class="page-sub">{{ total }} 个项目，还有更多在路上</p>
      </div>
      <div class="status-tabs">
        <button
          v-for="t in STATUS_TABS"
          :key="t.label"
          class="status-tab"
          :class="{ active: filterStatus === t.key }"
          @click="switchStatus(t.key)"
        >
          {{ t.label }}
        </button>
      </div>
    </div>

    <div class="works-grid">
      <div
        v-for="(w, i) in works"
        :key="w.id"
        class="work-card paper-card"
        draggable="true"
        @dragstart="onDragStart(i)"
        @dragover="onDragOver($event, i)"
        @dragend="onDragEnd"
        @click="router.push(`/works/${w.id}`)"
      >
        <div class="work-cover">
          <img v-if="w.cover" :src="w.cover.thumbnail_path" loading="lazy" alt="" />
          <div v-else class="cover-empty serif">{{ w.name.slice(0, 4) }}</div>
          <span class="cover-hint">查看详情</span>
        </div>
        <h3 class="work-name serif">{{ w.name }}</h3>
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

      <div class="work-card new-card" @click="openCreate">
        <span class="new-plus">＋</span>
        <span class="new-text">新建作品</span>
      </div>
    </div>

    <!-- 新建 / 编辑抽屉 -->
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
.page-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  margin-bottom: 40px;
}
.page-title {
  font-size: 36px;
}
.page-sub {
  color: var(--color-text-2);
  font-size: 13px;
  margin-top: 8px;
}
.status-tabs {
  display: flex;
  gap: 8px;
}
.status-tab {
  border: 1px solid var(--color-line);
  background: transparent;
  color: var(--color-text-2);
  padding: 6px 16px;
  font-size: 13px;
  border-radius: 2px;
  font-family: var(--font-body);
}
.status-tab.active {
  background: var(--color-accent);
  border-color: var(--color-accent);
  color: var(--color-photo-white);
}

.works-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 24px;
}
@media (max-width: 1280px) {
  .works-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
.work-card {
  padding: 0;
  overflow: hidden;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  transition: transform 0.16s ease, border-color 0.16s ease;
}
.work-card:hover {
  transform: translateY(-2px);
  border-color: var(--color-text-2);
}
.work-cover {
  position: relative;
  height: 180px;
  overflow: hidden;
  background: var(--color-bg-deep);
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
  background: linear-gradient(transparent, rgba(58, 50, 41, 0.5));
  color: var(--color-photo-white);
  font-size: 12px;
  padding: 20px 12px 8px;
  opacity: 0;
  transition: opacity 0.2s ease;
}
.work-card:hover .cover-hint {
  opacity: 1;
}
.work-name {
  font-size: 18px;
  padding: 16px 20px 0;
}
.work-intro {
  font-size: 13px;
  color: var(--color-text-2);
  padding: 6px 20px 0;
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
  padding: 12px 20px 16px;
  margin-top: auto;
}
.tech-row {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}
.tech-chip {
  border: 1px solid var(--color-line);
  color: var(--color-text-2);
  font-size: 11px;
  padding: 1px 8px;
  border-radius: 2px;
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
}

.new-card {
  border: 1px dashed var(--color-text-2);
  background: transparent;
  align-items: center;
  justify-content: center;
  min-height: 300px;
  gap: 12px;
  box-shadow: none;
}
.new-card:hover {
  border-color: var(--color-accent);
}
.new-plus {
  font-size: 40px;
  color: var(--color-text-2);
}
.new-text {
  font-size: 14px;
  color: var(--color-text-2);
}

/* 抽屉 */
.drawer-mask {
  position: fixed;
  inset: 0;
  background: var(--color-mask);
  z-index: 200;
  display: flex;
  justify-content: flex-end;
}
.drawer {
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
.drawer-title {
  font-size: 22px;
  margin-bottom: 8px;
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
  border-bottom: 1px solid var(--color-line);
  background: transparent;
  padding: 8px 2px;
  font-size: 15px;
  color: var(--color-text);
  outline: none;
  font-family: var(--font-body);
}
.text-input:focus {
  border-bottom-color: var(--color-accent);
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
.drawer-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: auto;
  padding-top: 24px;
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

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
