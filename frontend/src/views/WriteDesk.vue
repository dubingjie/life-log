<script setup>
// P4 写记录（案头布景）：桌上一页信纸 + 左侧索引纸签 + 右侧便签属性条
// 逻辑与册页版完全一致，仅视觉重做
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

const TYPE_HINTS = { diary: '完整写一篇', oneline: '只留一句', photo: '照片为主', work: '进度记录' }

const WORK_STATUS = { 0: '进行中', 1: '已完成', 2: '已归档' }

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
const draftsMode = ref(false)
const templateOpen = ref(false)

const saveState = ref('idle') // idle | saving | saved | failed
const savedAt = ref('')
const dirty = ref(false)
const publishing = ref(false)

let autosaveTimer = null

const currentType = computed(() => TYPES.find((t) => t.key === uiType.value))
const isOneline = computed(() => uiType.value === 'oneline')
const isPhoto = computed(() => uiType.value === 'photo')
const isWork = computed(() => uiType.value === 'work')

// 作品进度：可选作品列表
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
  if (publishing.value || !categoryId.value) return false
  if (isOneline.value) return !!content.value.trim()
  if (isPhoto.value) return photos.value.length > 0 || !!content.value.trim()
  if (isWork.value) return !!workId.value && !!content.value.trim()
  return !!(content.value.trim() || title.value.trim() || photos.value.length)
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
  draftsMode.value = false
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
  let finalTitle = title.value.trim()
  if (isPhoto.value && !finalTitle) finalTitle = content.value.trim().slice(0, 20)
  if (isWork.value) {
    finalTitle = finalTitle || (linkedWork.value ? `${linkedWork.value.name} · 进度` : '作品进度')
  }
  return {
    record_type: currentType.value.recordType,
    title: finalTitle,
    content: content.value,
    category_id: categoryId.value,
    tag_ids: selectedTagIds.value,
    new_tags: newTags.value,
    mood: mood.value,
    location: location.value.trim(),
    photo_ids: photos.value.filter((p) => typeof p.id === 'number').map((p) => p.id),
    links: isWork.value && workId.value ? [{ target_type: 'work', target_id: workId.value }] : [],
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
  draftsMode.value = false
  router.replace({ path: `/write/${draft.id}`, query: route.query })
}

onBeforeRouteLeave(() => {
  if (dirty.value && (content.value.trim() || title.value.trim())) {
    return window.confirm('有内容没保存，确定离开吗？')
  }
  return true
})

// 左侧纸签的摆放角度与位置错落（确定性伪随机，像真档案夹索引签）
function tabStyle(i) {
  const rot = (((i * 41) % 10) - 5) / 2
  const x = (i * 17) % 18
  return { transform: `translateX(${x}px) rotate(${rot}deg)` }
}
// 草稿卡片的摆放角度（确定性伪随机）
function draftCardStyle(i) {
  const rot = (((i * 31) % 14) - 7) / 2
  return { transform: `rotate(${rot}deg)` }
}
</script>

<template>
  <div class="desk-write">
    <!-- 顶部小条：返回 / 保存状态 / 模板 -->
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

    <!-- 页面标题（原型图 3） -->
    <header class="write-hero">
      <h1 class="hero-title serif">写一条记录</h1>
      <p class="hero-sub">把此刻的想法，存入个人记忆档案</p>
    </header>

    <div class="stage">
      <!-- A 类型索引纸签（左） -->
      <aside class="tab-stack">
        <button
          v-for="(t, i) in TYPES"
          :key="t.key"
          class="tab-item"
          :class="['tab-' + t.key, { active: uiType === t.key }]"
          :style="tabStyle(i)"
          @click="switchType(t.key)"
        >
          <span class="tab-icon">{{ t.icon }}</span>{{ t.label }}
          <span class="tab-hint">{{ TYPE_HINTS[t.key] }}</span>
        </button>
        <button
          class="tab-item tab-drafts"
          :class="{ active: draftsMode }"
          :style="tabStyle(7)"
          @click="draftsMode = !draftsMode"
        >
          <span class="tab-icon">⋯</span>草稿箱
          <span v-if="drafts.length" class="draft-badge">{{ drafts.length }}</span>
        </button>
        <!-- 铅笔装饰 -->
        <div class="pencil">
          <span class="pencil-tip" />
          <span class="pencil-body" />
          <span class="pencil-eraser" />
        </div>
      </aside>

      <!-- B 主编辑区（中）：四种类型四种形态 + 草稿箱 -->
      <!-- 草稿箱：一桌没写完的草稿卡片 -->
      <section v-if="draftsMode" class="letter drafts-mode">
        <span class="tape tl" />
        <span class="tape tr" />
        <span class="today-stamp serif">草稿箱</span>
        <p class="drafts-intro">没写完的都收在这里，点一张继续写。</p>
        <p v-if="!drafts.length" class="drafts-empty">
          没有草稿，想到什么就先写下来。
        </p>
        <div class="draft-cards">
          <button
            v-for="(d, i) in drafts"
            :key="d.id"
            class="draft-card"
            :style="draftCardStyle(i)"
            @click="openDraft(d)"
          >
            <span class="draft-card-title serif">{{ d.title || d.excerpt || '（无标题）' }}</span>
            <span class="draft-card-time mono">{{ d.created_at.slice(5, 16) }}</span>
          </button>
        </div>
      </section>

      <!-- 日记：完整信纸 -->
      <section v-else-if="uiType === 'diary'" class="letter">
        <span class="tape tl" />
        <span class="tape tr" />
        <span class="today-stamp serif">今日记录</span>
        <input
          v-model="title"
          class="title-input serif"
          placeholder="给今天起个名字"
          maxlength="200"
          @input="markDirty"
        />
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

        <!-- 拍立得照片槽 -->
        <div class="photo-slots">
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

      <!-- 一句话：一张小便签 -->
      <section v-else-if="isOneline" class="oneline-stage">
        <div class="mini-card">
          <span class="tape" />
          <textarea
            v-model="content"
            class="oneline-text serif"
            placeholder="今天的一句话…"
            maxlength="200"
            rows="3"
            @input="markDirty"
          />
          <div class="mini-foot">
            <span class="char-count mono">{{ content.length }} / 200</span>
          </div>
        </div>
        <!-- 心情 -->
        <div class="mood-row centered">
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

      <!-- 照片：上面说明文字，下面大图槽 -->
      <section v-else-if="isPhoto" class="letter photo-mode">
        <span class="tape tl" />
        <span class="tape tr" />
        <span class="today-stamp serif">照片记录</span>
        <textarea
          v-model="content"
          class="caption-input serif"
          placeholder="给这组照片写段说明…"
          rows="3"
          @input="markDirty"
        />
        <div class="photo-slots hero" @drop.prevent="onDrop" @dragover.prevent>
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
            <span class="empty-hint">点选或拖入照片</span>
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

      <!-- 作品进度：选作品 + 写进展 -->
      <section v-else class="letter work-mode">
        <span class="tape tl" />
        <span class="tape tr" />
        <span class="today-stamp serif">进度记录</span>
        <label class="work-label">这次进展属于哪个作品？</label>
        <div class="work-picker">
          <button
            v-for="w in works"
            :key="w.id"
            class="work-chip"
            :class="{ active: workId === w.id }"
            @click="workId = workId === w.id ? null : w.id; markDirty()"
          >
            <span class="work-status-dot" :data-s="w.status" />
            <span class="work-name">{{ w.name }}</span>
            <span class="work-status">{{ WORK_STATUS[w.status] }}</span>
          </button>
          <p v-if="worksLoaded && !works.length" class="work-empty">
            还没有作品，先到「作品集」创建一个。
          </p>
        </div>
        <textarea
          v-model="content"
          class="caption-input note"
          placeholder="做了什么、进展到哪、接下来要做什么…"
          rows="7"
          @input="markDirty"
        />
        <input
          v-model="title"
          class="title-sub"
          :placeholder="linkedWork ? `${linkedWork.name} · 进度` : '进度标题（可留空自动生成）'"
          maxlength="200"
          @input="markDirty"
        />
      </section>

      <!-- C 便签属性条（右） -->
      <aside class="notes">
        <div class="note note-meta">
          <span class="note-pin" />
          <div class="prop-block">
            <label class="prop-label">时间</label>
            <input v-model="dateTime" type="datetime-local" class="prop-input mono" @change="markDirty" />
          </div>
          <div class="prop-block">
            <label class="prop-label">地点</label>
            <input v-model="location" class="prop-input" placeholder="在哪里？" maxlength="100" @input="markDirty" />
          </div>
        </div>

        <div class="note note-cat">
          <span class="note-pin green" />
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

        <div class="note note-tag">
          <span class="note-pin" />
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

        <div class="note note-actions">
          <p class="prop-static">仅自己可见</p>
          <button class="btn-primary" :disabled="!canPublish" @click="publish">
            {{ publishing ? '正在存入…' : '存入档案' }}
          </button>
          <button class="btn-secondary" @click="saveDraft">保存草稿</button>
        </div>
      </aside>
    </div>
  </div>
</template>

<style scoped>
/* ============ 案头场景：光源左上，投影统一朝右下 ============ */
.desk-write {
  display: flex;
  flex-direction: column;
  gap: 20px;
  margin: -88px -280px -64px -40px;
  padding: 108px 280px 48px 40px;
  min-height: 100vh;
}

/* ---------- 页面标题（原型图 3） ---------- */
.write-hero {
  display: flex;
  align-items: baseline;
  gap: 20px;
}
.hero-title {
  font-size: 30px;
  letter-spacing: 0.06em;
  color: #4a3f30;
  text-shadow:
    0 1px 0 rgba(255, 250, 235, 0.5),
    0 2px 6px rgba(120, 95, 60, 0.22);
}
.hero-sub {
  font-size: 14px;
  color: rgba(90, 74, 56, 0.8);
  letter-spacing: 0.08em;
}

/* ---------- 顶部小条 ---------- */
.write-topline {
  display: flex;
  align-items: center;
  gap: 24px;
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
  border: 1px solid rgba(122, 107, 92, 0.5);
  background: rgba(244, 238, 225, 0.75);
  color: var(--color-text-2);
  padding: 6px 14px;
  font-size: 13px;
  border-radius: 8px;
  box-shadow: 2px 3px 6px rgba(12, 8, 4, 0.18);
}
.template-btn:hover {
  background: rgba(244, 238, 225, 0.95);
}
.template-menu {
  position: absolute;
  top: 38px;
  right: 0;
  width: 160px;
  background: url(/textures/card-paper.jpg) center / cover;
  border-radius: 8px;
  padding: 8px;
  z-index: 60;
  display: flex;
  flex-direction: column;
  box-shadow: 8px 12px 24px rgba(12, 8, 4, 0.35);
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
  background: rgba(122, 107, 92, 0.14);
}

/* ---------- 舞台三栏 ---------- */
.stage {
  display: grid;
  grid-template-columns: 170px minmax(0, 1fr) 300px;
  gap: 44px;
  align-items: start;
  flex: 1;
}

/* ============ A 左侧索引纸签 ============ */
.tab-stack {
  display: flex;
  flex-direction: column;
  gap: 14px;
  position: sticky;
  top: 108px;
  padding-top: 40px;
}
.tab-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 8px;
  width: 172px;
  white-space: nowrap;
  border: none;
  padding: 10px 14px;
  font-size: 14px;
  font-family: var(--font-body);
  color: var(--color-text-2);
  text-align: left;
  border-radius: 3px 8px 8px 3px;
  box-shadow:
    4px 6px 10px rgba(12, 8, 4, 0.3),
    inset 0 0 0 1px rgba(120, 100, 70, 0.14);
  transition: transform 0.18s ease, background 0.18s ease, color 0.18s ease;
}
/* 每个类型一个底色，像不同科目的索引签 */
.tab-diary {
  background: linear-gradient(160deg, #f3ead4, #e6dbbe);
}
.tab-oneline {
  background: linear-gradient(160deg, #eaebd8, #d9dcbf);
}
.tab-photo {
  background: linear-gradient(160deg, #dde6ec, #ccd8e2);
}
.tab-work {
  background: linear-gradient(160deg, #f0e0cc, #e4d0b4);
}
.tab-drafts {
  background: linear-gradient(160deg, #e9e5da, #d9d3c2);
}
.tab-item::before {
  content: '';
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 5px;
  border-radius: 3px 0 0 3px;
  background: rgba(122, 107, 92, 0.4);
}
.tab-item:hover {
  transform: translateX(6px) rotate(0deg) !important;
}
.tab-item.active {
  color: #a65c41;
  transform: translateX(14px) rotate(0deg) !important;
  filter: brightness(1.05);
}
.tab-item.active::before {
  background: #a65c41;
}
.tab-icon {
  width: 20px;
  text-align: center;
}
.tab-hint {
  margin-left: auto;
  font-size: 10px;
  color: var(--color-text-2);
  opacity: 0.7;
  letter-spacing: 0.02em;
}
.tab-item.active .tab-hint {
  color: #a65c41;
  opacity: 0.85;
}
.draft-badge {
  margin-left: auto;
  background: #a65c41;
  color: #fdf6e6;
  font-size: 11px;
  border-radius: 8px;
  padding: 0 6px;
  line-height: 16px;
}

/* 铅笔装饰 */
.pencil {
  margin-top: 44px;
  margin-left: 8px;
  display: flex;
  align-items: center;
  transform: rotate(-38deg);
  width: 150px;
  filter: drop-shadow(5px 8px 8px rgba(12, 8, 4, 0.4));
}
.pencil-tip {
  width: 0;
  height: 0;
  border-top: 7px solid transparent;
  border-bottom: 7px solid transparent;
  border-right: 20px solid #d8b98a;
  position: relative;
}
.pencil-body {
  flex: 1;
  height: 14px;
  background: linear-gradient(180deg, #c96f4a 0 45%, #b25f3e 45% 60%, #c96f4a 60%);
  border-radius: 0 2px 2px 0;
}
.pencil-eraser {
  width: 14px;
  height: 14px;
  background: linear-gradient(180deg, #e8a7a0, #d9857d);
  border-radius: 0 4px 4px 0;
  box-shadow: inset -2px 0 0 #c8cdd2;
}

/* ============ B 信纸 ============ */
.letter {
  position: relative;
  max-width: 760px;
  width: 100%;
  margin: 0 auto;
  background:
    repeating-linear-gradient(
      180deg,
      transparent 0,
      transparent 35px,
      rgba(122, 107, 92, 0.22) 35px,
      rgba(122, 107, 92, 0.22) 36px
    ),
    url(/textures/card-paper.jpg) center / cover;
  background-position: 0 44px, center;
  border-radius: 4px;
  padding: 52px 56px 48px;
  transform: rotate(-0.4deg);
  box-shadow:
    12px 18px 34px rgba(12, 8, 4, 0.42),
    3px 6px 12px rgba(12, 8, 4, 0.32),
    inset 0 0 0 1px rgba(120, 100, 70, 0.12);
}
/* 纸张厚度 */
.letter::before {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: 4px;
  box-shadow:
    inset -3px -4px 0 rgba(150, 130, 96, 0.22),
    inset 2px 2px 0 rgba(255, 255, 255, 0.5);
  pointer-events: none;
}
/* 右上角翘边 */
.letter::after {
  content: '';
  position: absolute;
  right: 0;
  top: 0;
  width: 30px;
  height: 30px;
  background: linear-gradient(
    225deg,
    rgba(0, 0, 0, 0) 44%,
    rgba(50, 38, 24, 0.26) 50%,
    #e6ddc8 56%,
    #faf5e9 100%
  );
  border-radius: 0 4px 0 0;
  pointer-events: none;
}

/* 胶带 */
.tape {
  position: absolute;
  width: 84px;
  height: 26px;
  background: url(/textures/tape.png) center / 100% 100%;
  filter: drop-shadow(2px 3px 2px rgba(10, 6, 3, 0.3));
  z-index: 2;
  pointer-events: none;
}
.tape.tl {
  top: -12px;
  left: 36px;
  transform: rotate(-8deg);
}
.tape.tr {
  top: -12px;
  right: 160px;
  transform: rotate(6deg);
}

/* 红色「今日记录」印章标签 */
.today-stamp {
  position: absolute;
  top: 18px;
  right: 26px;
  padding: 4px 12px;
  border: 2px solid #a65c41;
  border-radius: 4px;
  color: #a65c41;
  font-size: 14px;
  letter-spacing: 0.12em;
  transform: rotate(4deg);
  box-shadow:
    2px 3px 6px rgba(30, 15, 8, 0.18),
    inset 0 0 0 1px rgba(166, 92, 65, 0.25);
  opacity: 0.9;
  pointer-events: none;
  z-index: 2;
}

.title-input {
  width: 100%;
  border: none;
  background: transparent;
  font-size: 34px;
  color: var(--color-text);
  outline: none;
  padding: 0 0 14px;
  border-bottom: 1px solid rgba(122, 107, 92, 0.4);
  margin-bottom: 20px;
}
.title-input::placeholder {
  color: var(--color-text-2);
  opacity: 0.55;
}

.md-paper {
  --md-bk-color: transparent;
  --md-color: var(--color-text);
  --md-border-color: transparent;
  --md-bk-color-outstand: rgba(122, 107, 92, 0.12);
  background: transparent;
  min-height: 400px;
  height: auto;
  box-shadow: none;
}
.md-paper :deep(.md-editor-toolbar-wrapper) {
  border-bottom: 1px dashed rgba(122, 107, 92, 0.35);
}
/* 隐藏编辑器自定义滚动条，避免在信纸上出现竖线 */
.md-paper :deep(.md-editor-custom-scrollbar__track),
.md-paper :deep(.md-editor-custom-scrollbar__thumb) {
  opacity: 0 !important;
}
.md-paper :deep(.md-editor-content) {
  font-family: var(--font-body);
  font-size: 16px;
  line-height: 1.9;
}
.md-paper :deep(.cm-content) {
  font-family: var(--font-body) !important;
  font-size: 16px !important;
  line-height: 1.9 !important;
}

/* 拍立得照片槽 */
.photo-slots {
  display: flex;
  flex-wrap: wrap;
  gap: 18px;
  margin-top: 30px;
}
.photo-slot {
  width: 120px;
  height: 132px;
  position: relative;
}
.photo-slot.empty {
  height: 120px;
  border: 1px dashed rgba(122, 107, 92, 0.55);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: border-color 0.16s ease;
  border-radius: 2px;
}
.photo-slot.empty:hover {
  border-color: #a65c41;
}
.photo-slot .plus {
  font-size: 28px;
  color: var(--color-text-2);
}
.photo-slot.filled {
  background: #fdfaf3;
  padding: 7px 7px 22px;
  box-shadow:
    5px 8px 16px rgba(12, 8, 4, 0.35),
    inset 0 0 0 1px rgba(120, 100, 70, 0.1);
  cursor: grab;
  transform: rotate(-1deg);
}
.photo-slot.filled:nth-child(even) {
  transform: rotate(1.2deg);
}
.photo-slot.filled img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
.cover-stamp {
  position: absolute;
  top: -12px;
  right: -8px;
  background: #a65c41;
  color: #fdf6e6;
  font-size: 11px;
  padding: 1px 6px;
  transform: rotate(3deg);
  box-shadow: 2px 3px 5px rgba(30, 15, 8, 0.35);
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
  gap: 18px;
  margin-top: 30px;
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
  color: #a65c41;
  transform: scale(1.1);
}
.mood-item.active .mood-icon {
  filter: drop-shadow(0 0 0 #a65c41);
}
.mood-row.centered {
  justify-content: center;
}

/* ============ 一句话：小便签 ============ */
.oneline-stage {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 36px;
  padding-top: 56px;
}
.mini-card {
  position: relative;
  width: 480px;
  max-width: 100%;
  background: linear-gradient(160deg, #f6eece, #efe4b8);
  border-radius: 2px;
  padding: 44px 36px 28px;
  transform: rotate(-1.2deg);
  box-shadow:
    10px 16px 30px rgba(12, 8, 4, 0.4),
    3px 6px 12px rgba(12, 8, 4, 0.3),
    inset 0 0 0 1px rgba(120, 100, 70, 0.1);
}
.mini-card .tape {
  top: -12px;
  left: 50%;
  transform: translateX(-50%) rotate(2deg);
}
.oneline-text {
  width: 100%;
  border: none;
  background: transparent;
  resize: none;
  font-size: 22px;
  line-height: 1.8;
  color: var(--color-text);
  outline: none;
  text-align: center;
}
.oneline-text::placeholder {
  color: var(--color-text-2);
  opacity: 0.5;
}
.mini-foot {
  display: flex;
  justify-content: flex-end;
  margin-top: 10px;
}
.char-count {
  font-size: 11px;
  color: var(--color-text-2);
  opacity: 0.7;
}

/* ============ 照片 / 作品进度：说明文字区 ============ */
.caption-input {
  width: 100%;
  border: none;
  border-bottom: 1px dashed rgba(122, 107, 92, 0.4);
  background: transparent;
  appearance: none;
  resize: none;
  font-size: 17px;
  line-height: 1.9;
  color: var(--color-text);
  outline: none;
  padding: 4px 0 14px;
  margin-bottom: 8px;
}
.caption-input::placeholder {
  color: var(--color-text-2);
  opacity: 0.55;
}
.caption-input.note {
  margin-top: 18px;
  border-bottom: none;
}

/* 照片模式的大图槽 */
.photo-slots.hero .photo-slot {
  width: 180px;
  height: 196px;
}
.photo-slots.hero .photo-slot.empty {
  height: 196px;
  flex-direction: column;
  gap: 6px;
}
.empty-hint {
  font-size: 11px;
  color: var(--color-text-2);
}

/* ============ 作品进度 ============ */
.work-label {
  display: block;
  font-size: 15px;
  color: var(--color-text);
  letter-spacing: 0.04em;
  margin-bottom: 14px;
}
.work-picker {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}
.work-chip {
  display: flex;
  align-items: center;
  gap: 8px;
  border: 1px solid rgba(122, 107, 92, 0.45);
  background: rgba(244, 238, 225, 0.6);
  padding: 8px 14px;
  font-size: 14px;
  font-family: var(--font-body);
  color: var(--color-text);
  border-radius: 3px;
  box-shadow: 2px 3px 6px rgba(12, 8, 4, 0.15);
  transition: border-color 0.16s ease, background 0.16s ease;
}
.work-chip.active {
  border-color: #a65c41;
  background: rgba(166, 92, 65, 0.1);
  color: #a65c41;
}
.work-status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}
.work-status-dot[data-s='0'] {
  background: #b8913c;
}
.work-status-dot[data-s='1'] {
  background: #626c59;
}
.work-status-dot[data-s='2'] {
  background: #a89a89;
}
.work-status {
  font-size: 11px;
  color: var(--color-text-2);
}
.work-chip.active .work-status {
  color: #a65c41;
}
.work-empty {
  font-size: 13px;
  color: var(--color-text-2);
}
.title-sub {
  width: 100%;
  border: none;
  border-bottom: 1px solid rgba(122, 107, 92, 0.4);
  background: transparent;
  padding: 8px 2px;
  font-size: 15px;
  font-family: var(--font-serif);
  color: var(--color-text);
  outline: none;
  margin-top: 12px;
}
.title-sub::placeholder {
  color: var(--color-text-2);
  opacity: 0.55;
}

/* ============ C 便签 ============ */
.notes {
  position: sticky;
  top: 108px;
  display: flex;
  flex-direction: column;
  gap: 20px;
}
.note {
  position: relative;
  padding: 22px 20px 18px;
  border-radius: 2px;
  box-shadow:
    6px 9px 16px rgba(12, 8, 4, 0.32),
    inset 0 0 0 1px rgba(120, 100, 70, 0.08);
}
.note-meta {
  background: linear-gradient(160deg, #f6eece, #efe4b8);
  transform: rotate(0.8deg);
}
.note-cat {
  background: linear-gradient(160deg, #eef0e0, #e2e6cd);
  transform: rotate(-0.9deg);
}
.note-tag {
  background: linear-gradient(160deg, #f6eece, #efe4b8);
  transform: rotate(0.5deg);
}
.note-actions {
  background: linear-gradient(160deg, #f3e9d8, #eaddc4);
  transform: rotate(-0.4deg);
  display: flex;
  flex-direction: column;
  gap: 12px;
}

/* 便签顶部图钉 */
.note-pin {
  position: absolute;
  top: -8px;
  left: 50%;
  transform: translateX(-50%);
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: radial-gradient(circle at 35% 28%, #d4755c, #a34c38 55%, #6e2f20);
  box-shadow:
    2px 4px 5px rgba(10, 6, 3, 0.45),
    inset 0 1px 2px rgba(255, 220, 200, 0.5);
  z-index: 2;
}
.note-pin.green {
  background: radial-gradient(circle at 35% 28%, #8a9a6b, #6b7a4d 55%, #47522f);
}

.prop-block + .prop-block {
  margin-top: 14px;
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
  border-bottom: 1px solid rgba(122, 107, 92, 0.45);
  background: transparent;
  padding: 6px 2px;
  font-size: 14px;
  font-family: var(--font-body);
  color: var(--color-text);
  outline: none;
}
.prop-input:focus {
  border-bottom-color: #a65c41;
}
.prop-static {
  font-size: 13px;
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
  border: 1px solid rgba(122, 107, 92, 0.45);
  background: transparent;
  color: var(--color-text-2);
  padding: 3px 10px;
  font-size: 12px;
  border-radius: 2px;
}
.tag-chip.active {
  border-color: #a65c41;
  color: #a65c41;
  background: rgba(166, 92, 65, 0.12);
}
.tag-chip.new {
  border-color: #a65c41;
  color: #a65c41;
  cursor: pointer;
}

/* 火漆印主按钮 */
.btn-primary {
  border: none;
  border-radius: 4px;
  background: #a65c41;
  color: #fdf6e6;
  padding: 12px 0;
  font-size: 16px;
  font-family: var(--font-serif);
  letter-spacing: 0.08em;
  box-shadow:
    3px 5px 10px rgba(30, 15, 8, 0.4),
    inset 0 1px 0 rgba(255, 220, 190, 0.3);
  cursor: pointer;
  transition: filter 0.16s ease;
}
.btn-primary:hover:not(:disabled) {
  filter: brightness(1.08);
}
.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.btn-secondary {
  border: 1px solid rgba(122, 107, 92, 0.55);
  border-radius: 4px;
  background: transparent;
  color: var(--color-text-2);
  padding: 10px 0;
  font-size: 14px;
  transition: background 0.16s ease;
}
.btn-secondary:hover {
  background: rgba(122, 107, 92, 0.12);
}

/* ============ 草稿箱：一桌草稿卡片 ============ */
.drafts-intro {
  font-size: 15px;
  color: var(--color-text-2);
  margin-bottom: 28px;
}
.drafts-empty {
  font-size: 15px;
  color: var(--color-text-2);
  padding: 40px 0;
  text-align: center;
}
.draft-cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
  gap: 22px;
  padding: 6px 4px 10px;
}
.draft-card {
  display: flex;
  flex-direction: column;
  gap: 14px;
  border: none;
  background: url(/textures/card-paper.jpg) center / cover;
  border-radius: 3px;
  padding: 20px 18px 16px;
  text-align: left;
  cursor: pointer;
  box-shadow:
    6px 9px 16px rgba(12, 8, 4, 0.3),
    inset 0 0 0 1px rgba(120, 100, 70, 0.12);
  transition: transform 0.18s ease, box-shadow 0.18s ease;
}
.draft-card:hover {
  transform: rotate(0deg) translateY(-4px) !important;
  box-shadow:
    10px 16px 26px rgba(12, 8, 4, 0.4),
    inset 0 0 0 1px rgba(120, 100, 70, 0.12);
}
.draft-card-title {
  font-size: 15px;
  color: var(--color-text);
  line-height: 1.5;
  height: 44px;
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}
.draft-card-time {
  font-size: 11px;
  color: var(--color-text-2);
  border-top: 1px dashed rgba(122, 107, 92, 0.45);
  padding-top: 10px;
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
  .desk-write {
    margin: -88px -64px -64px -40px;
    padding: 108px 64px 48px 40px;
  }
  .stage {
    grid-template-columns: 150px minmax(0, 1fr);
  }
  .notes {
    grid-column: 2;
    position: static;
    display: flex;
  }
  .letter {
    padding: 44px 40px 40px;
  }
}
@media (max-width: 1024px) {
  .desk-write {
    margin: -88px -20px -64px;
    padding: 108px 20px 48px;
  }
  .write-hero {
    flex-wrap: wrap;
    gap: 4px 16px;
  }
  .stage {
    grid-template-columns: minmax(0, 1fr);
    gap: 24px;
  }
  .tab-stack {
    position: static;
    flex-direction: row;
    gap: 10px;
    padding: 0 0 8px;
    overflow-x: auto;
  }
  .tab-item {
    width: auto;
    flex-shrink: 0;
    padding: 10px 14px;
  }
  .tab-hint,
  .pencil {
    display: none;
  }
  .letter {
    max-width: 100%;
    padding: 36px 20px 28px;
    transform: none;
  }
  .notes {
    grid-column: auto;
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: 14px;
  }
  .title-input {
    font-size: 28px;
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
}
</style>
