<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { onBeforeRouteLeave, useRoute, useRouter } from 'vue-router'
import { MdEditor } from 'md-editor-v3'
import 'md-editor-v3/lib/style.css'

import { metaApi, photoApi, recordApi, workApi } from '../api'
import { toDateTimeString } from '../utils/format'

const route = useRoute()
const router = useRouter()

const TYPES = [
  { key: 'diary', icon: '✎', label: '日记', recordType: 0 },
  { key: 'oneline', icon: '〝', label: '一句话', recordType: 1 },
  { key: 'photo', icon: '▣', label: '照片', recordType: 0 },
  { key: 'work', icon: '◇', label: '作品进度', recordType: 3 },
]

const MOODS = ['很好', '愉快', '平静', '疲惫', '低落', '复杂']
const MOOD_ICONS = { 很好: '😄', 愉快: '🙂', 平静: '😌', 疲惫: '😮‍💨', 低落: '☁️', 复杂: '🌀' }

const TEMPLATES = [
  { name: '今日一餐', body: '## 今日一餐\n\n吃了：\n\n味道：\n\n想再来一次吗：\n' },
  { name: '今日状态', body: '## 今日状态\n\n身体：\n\n心情：\n\n效率：\n' },
  { name: '周复盘', body: '## 本周复盘\n\n做成了：\n\n没做成：\n\n下周最重要的一件事：\n' },
  { name: '月复盘', body: '## 本月复盘\n\n关键词：\n\n最好的时刻：\n\n想改变的事：\n' },
  { name: '读书笔记', body: '## 读书笔记\n\n书名：\n\n摘抄：\n\n我的想法：\n' },
  { name: '项目日志', body: '## 项目日志\n\n做了：\n\n卡在：\n\n下一步：\n' },
]

const editId = ref(route.params.id ? Number(route.params.id) : null)
const uiType = ref('diary')
const title = ref('')
const content = ref('')
const mood = ref('')
const location = ref('')
const categoryId = ref(null)
const categories = ref([])
const allTags = ref([])
const selectedTagIds = ref([])
const newTagInput = ref('')
const newTags = ref([])
const photos = ref([]) // { id, thumbnail_path, uploading }
const dateTime = ref(toDateTimeString().slice(0, 16).replace(' ', 'T'))
const drafts = ref([])
const draftsOpen = ref(false)
const templateOpen = ref(false)

const saveState = ref('idle') // idle | saving | saved | failed
const savedAt = ref('')
const dirty = ref(false)
const publishing = ref(false)

let autosaveTimer = null

const currentType = computed(() => TYPES.find((t) => t.key === uiType.value))
const showTitle = computed(() => uiType.value !== 'oneline')
const showPhotos = computed(() => uiType.value === 'diary' || uiType.value === 'photo')
const works = ref([])
const worksLoaded = ref(false)
const workId = ref(null)
const linkedWork = computed(() => works.value.find((w) => w.id === workId.value))

async function loadWorks() {
  if (worksLoaded.value) return
  const data = await workApi.list({ page_size: 50 })
  works.value = data.list
  worksLoaded.value = true
}

const canPublish = computed(() => {
  if (!categoryId.value || publishing.value) return false
  if (uiType.value === 'work') return !!workId.value && !!content.value.trim()
  const hasContent = content.value.trim() || title.value.trim() || photos.value.length
  return hasContent
})

function markDirty() {
  dirty.value = true
}

async function loadMeta() {
  const [cats, tags, draftData] = await Promise.all([
    metaApi.categories(),
    metaApi.tags(),
    recordApi.drafts(),
  ])
  categories.value = cats.list
  allTags.value = tags.list
  drafts.value = draftData.list
  if (!categoryId.value && cats.list.length && !editId.value) {
    categoryId.value = cats.list[0].id
  }
}

async function loadRecord(id) {
  const data = await recordApi.detail(id)
  title.value = data.title
  content.value = data.content
  mood.value = data.mood
  location.value = data.location
  categoryId.value = data.category?.id ?? null
  selectedTagIds.value = data.tags.map((t) => t.id)
  photos.value = data.photos.map((p) => ({ ...p, uploading: false }))
  dateTime.value = data.created_at.slice(0, 16).replace(' ', 'T')
  if (data.record_type === 1) uiType.value = 'oneline'
  else if (data.record_type === 3) uiType.value = 'work'
  else if (data.photos.length && !data.content.trim()) uiType.value = 'photo'
  if (uiType.value === 'work') {
    await loadWorks()
    const link = (data.links || []).find((l) => l.target_type === 'work')
    workId.value = link ? link.target_id : null
  }
  isDraftRecord.value = !!data.is_draft
  dirty.value = false
}

onMounted(async () => {
  await loadMeta()
  if (editId.value) await loadRecord(editId.value)
  if (route.query.type === '1') uiType.value = 'oneline'
  if (route.query.type === '3') uiType.value = 'work'
  if (uiType.value === 'work') await loadWorks()
  autosaveTimer = setInterval(doAutosave, 8000)
  window.addEventListener('keydown', onKeydown)
})

onBeforeUnmount(() => {
  clearInterval(autosaveTimer)
  window.removeEventListener('keydown', onKeydown)
})

function onKeydown(e) {
  if ((e.ctrlKey || e.metaKey) && e.key === 's') {
    e.preventDefault()
    saveDraft()
  }
  if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
    e.preventDefault()
    publish()
  }
}

async function doAutosave() {
  if (!dirty.value || saveState.value === 'saving') return
  if (!content.value.trim() && !title.value.trim()) return
  // 只对新草稿自动保存；已发布记录的编辑不静默改库
  if (editId.value && !isDraftRecord.value) return
  saveState.value = 'saving'
  try {
    const res = await recordApi.autosave({
      id: editId.value,
      title: title.value,
      content: content.value,
    })
    if (!editId.value) {
      editId.value = res.id
      router.replace({ path: `/write/${res.id}`, query: route.query })
      isDraftRecord.value = true
    }
    savedAt.value = res.saved_at.slice(11, 16)
    saveState.value = 'saved'
    dirty.value = false
  } catch {
    saveState.value = 'failed'
  }
}

const isDraftRecord = ref(true)

async function retrySave() {
  if (saveState.value === 'failed') {
    dirty.value = true
    await doAutosave()
  }
}

function switchType(key) {
  uiType.value = key
  if (key === 'work') loadWorks()
}

async function uploadFiles(files) {
  for (const file of files) {
    if (!/^image\/(jpeg|png|webp)$/.test(file.type)) continue
    const placeholder = { id: `tmp-${Date.now()}-${Math.random()}`, uploading: true, thumbnail_path: '' }
    photos.value.push(placeholder)
    try {
      const res = await photoApi.upload(file)
      Object.assign(placeholder, { ...res, uploading: false })
      markDirty()
    } catch (err) {
      photos.value = photos.value.filter((p) => p !== placeholder)
      alert(err?.message || '上传失败')
    }
  }
}

function onPickImages(e) {
  uploadFiles([...e.target.files])
  e.target.value = ''
}

function onDrop(e) {
  e.preventDefault()
  uploadFiles([...e.dataTransfer.files])
}

async function removePhoto(photo) {
  photos.value = photos.value.filter((p) => p !== photo)
  if (typeof photo.id === 'number') {
    try {
      await photoApi.remove(photo.id)
    } catch { /* 删除失败不阻塞编辑 */ }
  }
  markDirty()
}

// 拖动排序
let dragIndex = null
function onDragStart(i) {
  dragIndex = i
}
function onDragOver(e, i) {
  e.preventDefault()
  if (dragIndex === null || dragIndex === i) return
  const moved = photos.value.splice(dragIndex, 1)[0]
  photos.value.splice(i, 0, moved)
  dragIndex = i
  markDirty()
}
function onDragEnd() {
  dragIndex = null
}

function addNewTag() {
  const name = newTagInput.value.trim()
  if (!name) return
  const existing = allTags.value.find((t) => t.name === name)
  if (existing) {
    if (!selectedTagIds.value.includes(existing.id)) selectedTagIds.value.push(existing.id)
  } else if (!newTags.value.includes(name)) {
    newTags.value.push(name)
  }
  newTagInput.value = ''
  markDirty()
}

function removeNewTag(name) {
  newTags.value = newTags.value.filter((t) => t !== name)
  markDirty()
}

function toggleTag(id) {
  const i = selectedTagIds.value.indexOf(id)
  if (i >= 0) selectedTagIds.value.splice(i, 1)
  else selectedTagIds.value.push(id)
  markDirty()
}

function applyTemplate(tpl) {
  content.value = content.value ? `${tpl.body}\n---\n\n${content.value}` : tpl.body
  templateOpen.value = false
  markDirty()
}

function buildPayload(isDraft) {
  return {
    record_type: currentType.value.recordType,
    title: title.value.trim(),
    content: content.value,
    category_id: categoryId.value,
    tag_ids: selectedTagIds.value,
    new_tags: newTags.value,
    mood: mood.value,
    location: location.value.trim(),
    photo_ids: photos.value.filter((p) => typeof p.id === 'number').map((p) => p.id),
    links: uiType.value === 'work' && workId.value ? [{ target_type: 'work', target_id: workId.value }] : [],
    is_draft: isDraft,
    created_at: dateTime.value ? dateTime.value.replace('T', ' ') + ':00' : undefined,
  }
}

async function publish() {
  if (!canPublish.value) return
  publishing.value = true
  try {
    const payload = buildPayload(false)
    const res = editId.value
      ? await recordApi.update(editId.value, payload)
      : await recordApi.create(payload)
    const id = editId.value ?? res.id
    dirty.value = false
    router.replace(`/records/${id}`)
  } catch (err) {
    alert(err?.message || '发布失败')
  } finally {
    publishing.value = false
  }
}

async function saveDraft() {
  if (publishing.value) return
  publishing.value = true
  try {
    const payload = buildPayload(true)
    const res = editId.value
      ? await recordApi.update(editId.value, payload)
      : await recordApi.create({ ...payload, category_id: payload.category_id ?? undefined })
    if (!editId.value) {
      editId.value = res.id
      router.replace({ path: `/write/${res.id}`, query: route.query })
    }
    isDraftRecord.value = true
    dirty.value = false
    saveState.value = 'saved'
    savedAt.value = new Date().toTimeString().slice(0, 5)
    await loadMeta()
  } catch (err) {
    alert(err?.message || '保存草稿失败')
  } finally {
    publishing.value = false
  }
}

async function openDraft(draft) {
  // 直接在当前页加载草稿，避免 push + reload 竞态导致跳转丢失
  editId.value = draft.id
  title.value = ''
  content.value = ''
  mood.value = ''
  location.value = ''
  selectedTagIds.value = []
  newTags.value = []
  photos.value = []
  workId.value = null
  uiType.value = 'diary'
  await loadRecord(draft.id)
  isDraftRecord.value = true
  draftsOpen.value = false
  router.replace({ path: `/write/${draft.id}`, query: route.query })
}

onBeforeRouteLeave(() => {
  if (dirty.value && (content.value.trim() || title.value.trim())) {
    return window.confirm('有内容没保存，确定离开吗？')
  }
  return true
})
</script>

<template>
  <div class="write-page">
    <div class="write-topline">
      <span class="back" @click="router.back()">← 返回</span>
      <span
        class="save-status"
        :class="{ failed: saveState === 'failed' }"
        @click="retrySave"
      >
        <template v-if="saveState === 'saving'">正在保存…</template>
        <template v-else-if="saveState === 'saved'">草稿已保存 {{ savedAt }}</template>
        <template v-else-if="saveState === 'failed'">保存失败，点此重试</template>
      </span>
      <div class="template-wrap">
        <button class="template-btn" @click="templateOpen = !templateOpen">模板 ▾</button>
        <transition name="fade">
          <div v-if="templateOpen" class="template-menu" @mouseleave="templateOpen = false">
            <button v-for="t in TEMPLATES" :key="t.name" class="menu-row" @click="applyTemplate(t)">
              {{ t.name }}
            </button>
          </div>
        </transition>
      </div>
    </div>

    <div class="write-body">
      <!-- A 类型切换 -->
      <aside class="type-rail">
        <button
          v-for="t in TYPES"
          :key="t.key"
          class="type-item"
          :class="{ active: uiType === t.key }"
          @click="switchType(t.key)"
        >
          <span class="type-icon">{{ t.icon }}</span>{{ t.label }}
        </button>
        <button class="type-item drafts" @click="draftsOpen = !draftsOpen">
          <span class="type-icon">⋯</span>草稿箱
          <span v-if="drafts.length" class="draft-badge">{{ drafts.length }}</span>
        </button>
      </aside>

      <!-- B 编辑区 -->
      <section class="editor-area">
        <input
          v-if="showTitle"
          v-model="title"
          class="title-input serif"
          placeholder="给今天起个名字"
          maxlength="200"
          @input="markDirty"
        />
        <div v-if="uiType === 'work'" class="work-picker">
          <p class="work-picker-label">{{ linkedWork ? `已选择：${linkedWork.name}` : '这次进展属于哪个作品？' }}</p>
          <div class="work-picker-options">
            <button
              v-for="w in works"
              :key="w.id"
              class="work-option"
              :class="{ active: workId === w.id }"
              @click="workId = workId === w.id ? null : w.id; markDirty()"
            >
              {{ w.name }}
            </button>
          </div>
          <p v-if="worksLoaded && !works.length" class="work-picker-empty">还没有作品，先到「作品集」创建一个。</p>
        </div>
        <MdEditor
          v-model="content"
          class="md-paper"
          language="zh-CN"
          :preview="false"
          :toolbars="['bold', 'italic', 'strikeThrough', 'title', 'quote', 'unorderedList', 'orderedList', 'code', 'link', '-', 'preview']"
          :footers="[]"
          placeholder="写点什么…"
          @on-change="markDirty"
          @on-drop="onDrop"
        />

        <!-- 图片槽 -->
        <div v-if="showPhotos" class="photo-slots" :class="{ hero: uiType === 'photo' }">
          <div
            v-for="(p, i) in photos"
            :key="p.id"
            class="photo-slot filled"
            draggable="true"
            @dragstart="onDragStart(i)"
            @dragover="onDragOver($event, i)"
            @dragend="onDragEnd"
          >
            <img :src="p.thumbnail_path" alt="" />
            <span v-if="i === 0" class="cover-stamp">封面</span>
            <span v-if="p.uploading" class="uploading">上传中…</span>
            <button class="remove" title="移除" @click="removePhoto(p)">×</button>
          </div>
          <label class="photo-slot empty">
            <input type="file" accept=".jpg,.jpeg,.png,.webp" multiple hidden @change="onPickImages" />
            <span class="plus">＋</span>
          </label>
        </div>

        <!-- 心情 -->
        <div class="mood-row">
          <button
            v-for="m in MOODS"
            :key="m"
            class="mood-item"
            :class="{ active: mood === m }"
            @click="mood = mood === m ? '' : m; markDirty()"
          >
            <span class="mood-icon">{{ MOOD_ICONS[m] }}</span>{{ m }}
          </button>
        </div>
      </section>

      <!-- C 属性面板 -->
      <aside class="props-panel">
        <div class="prop-block">
          <label class="prop-label">时间</label>
          <input v-model="dateTime" type="datetime-local" class="prop-input mono" @change="markDirty" />
        </div>
        <div class="prop-block">
          <label class="prop-label">地点</label>
          <input v-model="location" class="prop-input" placeholder="在哪里？" maxlength="100" @input="markDirty" />
        </div>
        <div class="prop-block">
          <label class="prop-label">分类</label>
          <div class="cat-row">
            <button
              v-for="c in categories"
              :key="c.id"
              class="cat-stamp"
              :class="{ active: categoryId === c.id }"
              :style="{ '--cat-color': c.color }"
              @click="categoryId = c.id; markDirty()"
            >
              {{ c.name }}
            </button>
          </div>
        </div>
        <div class="prop-block">
          <label class="prop-label">标签</label>
          <div class="tag-row">
            <button
              v-for="t in allTags"
              :key="t.id"
              class="tag-chip"
              :class="{ active: selectedTagIds.includes(t.id) }"
              @click="toggleTag(t.id)"
            >
              {{ t.name }}
            </button>
            <span v-for="t in newTags" :key="t" class="tag-chip new" @click="removeNewTag(t)">
              {{ t.name }} ×
            </span>
          </div>
          <input
            v-model="newTagInput"
            class="prop-input"
            placeholder="新建标签，回车确认"
            maxlength="50"
            @keydown.enter.prevent="addNewTag"
          />
        </div>
        <div class="prop-block">
          <label class="prop-label">可见性</label>
          <p class="prop-static">仅自己可见</p>
        </div>
        <div class="prop-actions">
          <button class="btn-primary" :disabled="!canPublish" @click="publish">
            {{ publishing ? '正在存入…' : '存入档案' }}
          </button>
          <button class="btn-secondary" @click="saveDraft">保存草稿</button>
        </div>
      </aside>
    </div>

    <!-- 草稿抽屉 -->
    <transition name="fade">
      <div v-if="draftsOpen" class="drafts-drawer" @mouseleave="draftsOpen = false">
        <p class="drawer-title">草稿箱</p>
        <p v-if="!drafts.length" class="drawer-empty">没有草稿，想到什么就先写下来。</p>
        <button v-for="d in drafts" :key="d.id" class="draft-row" @click="openDraft(d)">
          <span class="draft-title">{{ d.title || d.excerpt || '（无标题）' }}</span>
          <span class="draft-time mono">{{ d.created_at.slice(5, 16) }}</span>
        </button>
      </div>
    </transition>
  </div>
</template>

<style scoped>
.write-page {
  display: flex;
  flex-direction: column;
  min-height: calc(100vh - 120px);
}

.write-topline {
  display: flex;
  align-items: center;
  gap: 24px;
  padding-bottom: 16px;
}
.back {
  color: var(--color-text-2);
  cursor: pointer;
  font-size: 14px;
}
.back:hover {
  color: var(--color-text);
}
.save-status {
  font-size: 13px;
  color: var(--color-text-2);
}
.save-status.failed {
  color: var(--color-accent);
  cursor: pointer;
  text-decoration: underline;
}
.template-wrap {
  margin-left: auto;
  position: relative;
}
.template-btn {
  border: 1px solid var(--color-line);
  background: transparent;
  color: var(--color-text-2);
  padding: 6px 14px;
  font-size: 13px;
  border-radius: 8px;
}
.template-btn:hover {
  background: var(--color-bg-deep);
}
.template-menu {
  position: absolute;
  top: 38px;
  right: 0;
  width: 160px;
  background: var(--color-card);
  border: 1px solid var(--color-line);
  border-radius: 8px;
  padding: 8px;
  z-index: 60;
  display: flex;
  flex-direction: column;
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
  background: var(--color-bg-deep);
}

.write-body {
  display: grid;
  grid-template-columns: 140px minmax(0, 1fr) 280px;
  gap: 40px;
  align-items: start;
}

/* A 类型 */
.type-rail {
  display: flex;
  flex-direction: column;
  gap: 8px;
  position: sticky;
  top: 88px;
}
.type-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 8px;
  border: none;
  background: transparent;
  padding: 8px 12px;
  font-size: 15px;
  font-family: var(--font-body);
  color: var(--color-text-2);
  text-align: left;
  transition: transform 0.16s ease, color 0.16s ease;
}
.type-item.active {
  color: var(--color-accent);
  transform: translateX(4px);
}
.type-item.active::before {
  content: '';
  position: absolute;
  left: 0;
  top: 8px;
  bottom: 8px;
  width: 2px;
  background: var(--color-accent);
}
.type-icon {
  width: 20px;
  text-align: center;
}
.draft-badge {
  margin-left: auto;
  background: var(--color-accent);
  color: var(--color-photo-white);
  font-size: 11px;
  border-radius: 8px;
  padding: 0 6px;
  line-height: 16px;
}

/* B 编辑区 */
.editor-area {
  max-width: 720px;
  width: 100%;
  margin: 0 auto;
}
.title-input {
  width: 100%;
  border: none;
  background: transparent;
  font-size: 36px;
  color: var(--color-text);
  outline: none;
  padding: 0 0 16px;
  border-bottom: 1px solid var(--color-line);
  margin-bottom: 24px;
}
.title-input::placeholder {
  color: var(--color-text-2);
  opacity: 0.55;
}

.work-picker {
  margin-bottom: 20px;
  padding: 16px;
  border: 1px solid var(--color-line);
  border-radius: var(--radius-card);
  background: var(--color-card);
}
.work-picker-label {
  margin-bottom: 10px;
  font-size: 14px;
  color: var(--color-text-2);
}
.work-picker-options {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.work-option {
  border: 1px solid var(--color-line);
  border-radius: 2px;
  background: transparent;
  color: var(--color-text);
  padding: 5px 12px;
  font-size: 13px;
}
.work-option.active {
  border-color: var(--color-accent);
  background: var(--color-accent-soft);
  color: var(--color-accent);
}
.work-picker-empty {
  font-size: 13px;
  color: var(--color-text-2);
}

.md-paper {
  --md-bk-color: transparent;
  --md-color: var(--color-text);
  --md-border-color: var(--color-line);
  --md-bk-color-outstand: var(--color-bg-deep);
  background: transparent;
  min-height: 400px;
  height: auto;
}
.md-paper :deep(.md-editor-toolbar-wrapper) {
  border-bottom: 1px solid var(--color-line);
}
.md-paper :deep(.md-editor-content) {
  font-family: var(--font-body);
  font-size: 16px;
  line-height: 1.9;
}
.md-paper :deep(textarea) {
  font-family: var(--font-body) !important;
  font-size: 16px !important;
  line-height: 1.9 !important;
}

/* 图片槽 */
.photo-slots {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  margin-top: 32px;
}
.photo-slot {
  width: 120px;
  height: 120px;
  border-radius: 2px;
  position: relative;
}
.photo-slot.empty {
  border: 1px dashed var(--color-text-2);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: border-color 0.16s ease;
}
.photo-slot.empty:hover {
  border-color: var(--color-accent);
}
.photo-slot .plus {
  font-size: 28px;
  color: var(--color-text-2);
}
.photo-slot.filled {
  border: 6px solid var(--color-photo-white);
  box-shadow: 0 2px 8px rgba(58, 50, 41, 0.08);
  cursor: grab;
}
.photo-slot.filled img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.cover-stamp {
  position: absolute;
  top: -14px;
  right: -10px;
  background: var(--color-accent);
  color: var(--color-photo-white);
  font-size: 11px;
  padding: 1px 6px;
  transform: rotate(3deg);
}
.uploading {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(242, 237, 228, 0.7);
  font-size: 12px;
  color: var(--color-text-2);
}
.remove {
  position: absolute;
  top: -10px;
  left: -10px;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  border: none;
  background: var(--color-text-2);
  color: var(--color-photo-white);
  font-size: 13px;
  line-height: 1;
  opacity: 0;
  transition: opacity 0.16s ease;
}
.photo-slot:hover .remove {
  opacity: 1;
}

/* 心情 */
.mood-row {
  display: flex;
  gap: 16px;
  margin-top: 32px;
}
.mood-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  border: none;
  background: transparent;
  font-size: 12px;
  color: var(--color-text-2);
  transition: transform 0.16s ease, color 0.16s ease;
}
.mood-icon {
  font-size: 22px;
}
.mood-item.active {
  color: var(--color-accent);
  transform: scale(1.1);
}

/* C 属性面板 */
.props-panel {
  position: sticky;
  top: 88px;
  display: flex;
  flex-direction: column;
  gap: 24px;
  border-left: 1px solid var(--color-line);
  padding-left: 24px;
}
.prop-label {
  display: block;
  font-size: 13px;
  color: var(--color-text-2);
  letter-spacing: 0.08em;
  margin-bottom: 8px;
}
.prop-input {
  width: 100%;
  border: none;
  border-bottom: 1px solid var(--color-line);
  background: transparent;
  padding: 6px 2px;
  font-size: 14px;
  font-family: var(--font-body);
  color: var(--color-text);
  outline: none;
}
.prop-input:focus {
  border-bottom-color: var(--color-accent);
}
.prop-static {
  font-size: 14px;
  color: var(--color-text-2);
}

.cat-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.cat-stamp {
  border: 1px solid var(--cat-color);
  background: transparent;
  color: var(--cat-color);
  padding: 4px 12px;
  font-size: 13px;
  font-family: var(--font-body);
  border-radius: 2px;
  transition: background 0.16s ease, color 0.16s ease;
}
.cat-stamp.active {
  background: var(--cat-color);
  color: #fffdf8;
}

.tag-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 8px;
}
.tag-chip {
  border: 1px solid var(--color-line);
  background: transparent;
  color: var(--color-text-2);
  padding: 3px 10px;
  font-size: 12px;
  border-radius: 2px;
}
.tag-chip.active {
  border-color: var(--color-accent);
  color: var(--color-accent);
  background: var(--color-accent-soft);
}
.tag-chip.new {
  border-color: var(--color-accent);
  color: var(--color-accent);
  cursor: pointer;
}

.prop-actions {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding-top: 8px;
}
.btn-primary {
  border: none;
  border-radius: 8px;
  background: var(--color-accent);
  color: var(--color-photo-white);
  padding: 12px 0;
  font-size: 16px;
  font-family: var(--font-serif);
  letter-spacing: 0.08em;
  transition: background 0.16s ease;
}
.btn-primary:hover:not(:disabled) {
  background: var(--color-accent-deep);
}
.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.btn-secondary {
  border: 1px solid var(--color-text-2);
  border-radius: 8px;
  background: transparent;
  color: var(--color-text-2);
  padding: 10px 0;
  font-size: 14px;
  transition: background 0.16s ease;
}
.btn-secondary:hover {
  background: var(--color-bg-deep);
}

/* 草稿抽屉 */
.drafts-drawer {
  position: fixed;
  left: 140px;
  top: 160px;
  width: 300px;
  max-height: 60vh;
  overflow-y: auto;
  background: var(--color-card);
  border: 1px solid var(--color-line);
  border-radius: var(--radius-card);
  padding: 20px;
  z-index: 80;
  box-shadow: 0 8px 24px rgba(58, 50, 41, 0.1);
}
.drawer-title {
  font-family: var(--font-serif);
  font-size: 17px;
  margin-bottom: 12px;
}
.drawer-empty {
  font-size: 13px;
  color: var(--color-text-2);
}
.draft-row {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  width: 100%;
  border: none;
  background: transparent;
  padding: 10px 4px;
  border-bottom: 1px dashed var(--color-line);
  font-size: 14px;
  color: var(--color-text);
  text-align: left;
}
.draft-row:hover {
  background: var(--color-bg-deep);
}
.draft-title {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.draft-time {
  color: var(--color-text-2);
  font-size: 12px;
  flex-shrink: 0;
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.16s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

@media (max-width: 1280px) {
  .write-body {
    grid-template-columns: 120px minmax(0, 1fr);
  }
  .props-panel {
    grid-column: 2;
    position: static;
  }
}

@media (max-width: 1024px) {
  .write-body {
    grid-template-columns: minmax(0, 1fr);
    gap: 24px;
  }
  .type-rail {
    position: static;
    flex-direction: row;
    gap: 8px;
    overflow-x: auto;
    padding-bottom: 6px;
  }
  .type-item {
    flex-shrink: 0;
    white-space: nowrap;
  }
  .type-item.active {
    transform: none;
  }
  .editor-area {
    max-width: 100%;
    min-width: 0;
  }
  .title-input {
    font-size: 28px;
  }
  .props-panel {
    grid-column: auto;
    display: flex;
    border-left: none;
    border-top: 1px solid var(--color-line);
    padding: 20px 0 0;
  }
  .md-paper {
    min-width: 0;
  }
  .md-paper :deep(.md-editor-toolbar-wrapper) {
    max-width: 100%;
    overflow-x: auto;
  }
  .md-paper :deep(.md-editor-toolbar) {
    min-width: max-content;
  }
  .drafts-drawer {
    left: 20px;
    right: 20px;
    width: auto;
  }
}
</style>
