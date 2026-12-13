<script setup>
// 美化工坊（案头布景）：暗房工作台；逻辑与册页版一致，视觉重做
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { photoApi, recordApi, templateApi } from '../api'
import {
  FRAME_PRESETS,
  TEMPLATE_TABS,
  defaultParams,
  exportBlob,
  hitSticker,
  renderComposition,
} from '../utils/canvas-editor'
import { toDateTimeString } from '../utils/format'

const route = useRoute()
const router = useRouter()

// ---------- 图片加载 ----------
const photo = ref(null) // { id, title? } 来自相册
const img = ref(null) // HTMLImageElement
const imageReady = ref(false)
const recentPhotos = ref([])
const localFile = ref(null) // 本地上传的临时图

async function loadImage(src) {
  return new Promise((resolve, reject) => {
    const el = new Image()
    el.crossOrigin = 'anonymous'
    el.onload = () => resolve(el)
    el.onerror = reject
    el.src = src
  })
}

const targetRecordId = ref(null)

async function openPhoto(p) {
  photo.value = p
  targetRecordId.value = p.record_id || null
  localFile.value = null
  img.value = await loadImage(p.medium_path || p.original_path)
  imageReady.value = true
  resetView()
  renderAll()
  renderThumbs()
}

async function openLocalFile(file) {
  const url = URL.createObjectURL(file)
  photo.value = null
  targetRecordId.value = null
  localFile.value = file
  img.value = await loadImage(url)
  imageReady.value = true
  resetView()
  renderAll()
  renderThumbs()
}

// ---------- 参数与撤销 ----------
const params = reactive(defaultParams(toDateTimeString().slice(0, 10).replaceAll('-', '.')))
const undoStack = ref([])
const redoStack = ref([])
let applying = false
let committedSnapshot = JSON.stringify(params)

function snapshot() {
  return JSON.stringify(params)
}

function commit() {
  if (applying) return
  const current = snapshot()
  if (current === committedSnapshot) return
  undoStack.value.push(committedSnapshot)
  if (undoStack.value.length > 20) undoStack.value.shift()
  redoStack.value = []
  committedSnapshot = current
  renderAll()
}

function undo() {
  if (!undoStack.value.length) return
  redoStack.value.push(snapshot())
  applySnapshot(undoStack.value.pop())
}

function redo() {
  if (!redoStack.value.length) return
  undoStack.value.push(snapshot())
  applySnapshot(redoStack.value.pop())
}

function applySnapshot(snap) {
  applying = true
  Object.assign(params, JSON.parse(snap))
  applying = false
  committedSnapshot = snap
  renderAll()
  renderThumbs()
}

// ---------- 画布渲染 ----------
const canvasEl = ref(null)
const compare = ref(false)
const EMPTY_PARAMS = defaultParams('')

function renderAll() {
  if (!canvasEl.value || !img.value) return
  renderComposition(canvasEl.value, img.value, compare.value ? EMPTY_PARAMS : params, displayScale())
}

// 显示分辨率：长边限制 1200，导出时另算
function displayScale() {
  if (!img.value) return 1
  return Math.min(1, 1200 / Math.max(img.value.naturalWidth, img.value.naturalHeight))
}

watch(params, () => renderAll(), { deep: true })

// ---------- 缩放与平移 ----------
const zoom = ref(1)
const pan = reactive({ x: 0, y: 0 })
const stageRef = ref(null)

function resetView() {
  pan.x = 0
  pan.y = 0
  nextTick(() => {
    if (!stageRef.value || !canvasEl.value) return
    const stageW = stageRef.value.clientWidth - 80
    const stageH = stageRef.value.clientHeight - 80
    zoom.value = Math.min(
      1,
      Math.min(stageW / canvasEl.value.width, stageH / canvasEl.value.height),
    )
  })
}

function onWheel(e) {
  e.preventDefault()
  const next = zoom.value * (e.deltaY < 0 ? 1.12 : 0.89)
  zoom.value = Math.min(4, Math.max(0.1, next))
}

// 指针：贴纸拖动（带 8px 吸附）或画布平移
let pointer = null

function canvasPoint(e) {
  const rect = canvasEl.value.getBoundingClientRect()
  return {
    x: ((e.clientX - rect.left) / rect.width) * canvasEl.value.width,
    y: ((e.clientY - rect.top) / rect.height) * canvasEl.value.height,
  }
}

function onPointerDown(e) {
  if (!imageReady.value) return
  const pt = canvasPoint(e)
  // 从最新添加的贴纸开始找
  for (let i = params.stickers.length - 1; i >= 0; i--) {
    const st = params.stickers[i]
    if (hitSticker(st, pt.x, pt.y, canvasEl.value.width, canvasEl.value.height)) {
      pointer = { mode: 'sticker', index: i, moved: false }
      e.target.setPointerCapture(e.pointerId)
      return
    }
  }
  pointer = { mode: 'pan', startX: e.clientX, startY: e.clientY, panX: pan.x, panY: pan.y }
  e.target.setPointerCapture(e.pointerId)
}

function onPointerMove(e) {
  if (!pointer) return
  if (pointer.mode === 'pan') {
    pan.x = pointer.panX + (e.clientX - pointer.startX)
    pan.y = pointer.panY + (e.clientY - pointer.startY)
    return
  }
  const pt = canvasPoint(e)
  const st = params.stickers[pointer.index]
  const W = canvasEl.value.width
  const H = canvasEl.value.height
  let fx = pt.x / W
  let fy = pt.y / H
  // 8px 边缘吸附
  const snapX = 8 / W
  const snapY = 8 / H
  if (Math.abs(fx) < snapX) fx = 0
  if (Math.abs(fx - 1) < snapX) fx = 1
  if (Math.abs(fx - 0.5) < snapX) fx = 0.5
  if (Math.abs(fy) < snapY) fy = 0
  if (Math.abs(fy - 1) < snapY) fy = 1
  if (Math.abs(fy - 0.5) < snapY) fy = 0.5
  st.x = Math.min(1.05, Math.max(-0.05, fx))
  st.y = Math.min(1.05, Math.max(-0.05, fy))
  pointer.moved = true
  renderAll()
}

function onPointerUp() {
  if (pointer?.mode === 'sticker' && pointer.moved) commit()
  pointer = null
}

// ---------- 模板面板 ----------
const activeTab = ref('polaroid')
const myTemplates = ref([])

const presets = computed(() => FRAME_PRESETS[activeTab.value] || [])

watch(activeTab, () => renderThumbs())

function applyPreset(preset) {
  if (activeTab.value === 'sticker') {
    params.stickers.push({
      type: preset.sticker,
      x: 0.5,
      y: 0.5,
      scale: 1,
      rotation: 0,
    })
  } else if (activeTab.value === 'stamp') {
    Object.assign(params.stamp, preset.params, { enabled: true })
  } else {
    params.frame = activeTab.value
    Object.assign(params[activeTab.value], preset.params)
  }
  commit()
}

function clearFrame() {
  params.frame = null
  commit()
}

// 模板缩略图（真实渲染）
const thumbRefs = ref({})
function setThumbRef(key, el) {
  if (el) thumbRefs.value[key] = el
}

function renderThumbs() {
  if (!img.value) return
  nextTick(() => {
    for (const tab of TEMPLATE_TABS) {
      for (const preset of FRAME_PRESETS[tab.key] || []) {
        const el = thumbRefs.value[`${tab.key}:${preset.name}`]
        if (!el) continue
        const preview = JSON.parse(JSON.stringify(params))
        if (tab.key === 'sticker') {
          preview.stickers = [{ type: preset.sticker, x: 0.5, y: 0.55, scale: 1.4, rotation: 0 }]
        } else if (tab.key === 'stamp') {
          Object.assign(preview.stamp, preset.params, { enabled: true })
        } else {
          preview.frame = tab.key
          Object.assign(preview[tab.key], preset.params)
        }
        renderComposition(el, img.value, preview, 0.12)
      }
    }
  })
}

async function loadMyTemplates() {
  try {
    const data = await templateApi.list()
    myTemplates.value = data.list.filter((t) => !t.is_builtin)
  } catch { /* 忽略 */ }
}

async function saveAsTemplate() {
  const name = window.prompt('给这套参数起个名字：', '我的模板')
  if (!name) return
  const type = params.frame || (params.stamp.enabled ? 'stamp' : 'sticker')
  await templateApi.create({ name, type, config: JSON.parse(JSON.stringify(params)) })
  await loadMyTemplates()
}

function applyMyTemplate(tpl) {
  applying = true
  Object.assign(params, defaultParams(params.polaroid.dateText), JSON.parse(JSON.stringify(tpl.config)))
  applying = false
  commit()
  renderThumbs()
}

async function removeMyTemplate(tpl) {
  if (!window.confirm(`删除模板「${tpl.name}」？`)) return
  await templateApi.remove(tpl.id)
  await loadMyTemplates()
}

// ---------- 对比原图 ----------
function startCompare() {
  compare.value = true
  renderAll()
}
function endCompare() {
  compare.value = false
  renderAll()
}

// ---------- 存进记录 / 下载 ----------
const saveDrawer = ref(false)
const setCover = ref(false)
const saving = ref(false)
const saveDone = ref(false)
const records = ref([])

async function loadRecords() {
  const data = await recordApi.list({ page: 1, page_size: 50 })
  records.value = data.list
}

const recordLabel = (r) => r.title || r.excerpt?.slice(0, 30) || '无题记录'

async function saveToRecord() {
  if (!img.value) return
  saving.value = true
  try {
    const blob = await exportBlob(img.value, params)
    let photoId = photo.value?.id
    if (!photoId) {
      const uploaded = await photoApi.upload(localFile.value)
      photoId = uploaded.id
      photo.value = { id: photoId }
      loadRecent()
    }
    await photoApi.uploadRendered(photoId, blob)
    if (targetRecordId.value) {
      await photoApi.patch(photoId, { record_id: targetRecordId.value })
      photo.value = { ...photo.value, record_id: targetRecordId.value }
    }
    if (setCover.value && targetRecordId.value) {
      await photoApi.patch(photoId, { is_cover: true })
    }
    saveDone.value = true
    setTimeout(() => {
      saveDone.value = false
      saveDrawer.value = false
    }, 1200)
  } catch (err) {
    alert(err?.message || '保存失败')
  } finally {
    saving.value = false
  }
}

async function download() {
  const blob = await exportBlob(img.value, params)
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  const date = toDateTimeString().slice(0, 10)
  const name = photo.value?.record_title || '廿一札记'
  a.href = url
  a.download = `${date}-${name}.png`
  a.click()
  URL.revokeObjectURL(url)
}

// ---------- 底部胶片条 ----------
async function loadRecent() {
  const data = await photoApi.list({ page: 1, page_size: 6 })
  recentPhotos.value = data.list
}

const fileInput = ref(null)
function pickLocal(e) {
  const file = e.target.files[0]
  if (file) openLocalFile(file)
  e.target.value = ''
}

// ---------- 键盘 ----------
function onKeydown(e) {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') {
    e.preventDefault()
    if (e.shiftKey) redo()
    else undo()
  }
}

onMounted(async () => {
  window.addEventListener('keydown', onKeydown)
  loadMyTemplates()
  loadRecent()
  loadRecords()
  if (route.params.photoId) {
    const p = await photoApi.detail(route.params.photoId)
    await openPhoto(p)
  } else {
    const data = await photoApi.list({ page: 1, page_size: 1 })
    if (data.list.length) await openPhoto(data.list[0])
  }
})

onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
</script>

<template>
  <div class="studio-page desk-studio">
    <!-- 顶部工具条 -->
    <div class="studio-top">
      <span class="back" @click="router.push('/gallery')">← 返回相册</span>
      <div class="history">
        <button class="tool-btn" :disabled="!undoStack.length" title="撤销 (Ctrl+Z)" @click="undo">↩ 撤销</button>
        <button class="tool-btn" :disabled="!redoStack.length" title="重做 (Ctrl+Shift+Z)" @click="redo">↪ 重做</button>
        <button
          class="tool-btn compare"
          @mousedown="startCompare"
          @mouseup="endCompare"
          @mouseleave="compare && endCompare()"
        >对比原图</button>
      </div>
      <div class="top-actions">
        <button class="btn-secondary" @click="saveDrawer = true">存进记录</button>
        <button class="btn-primary" @click="download">下载</button>
      </div>
    </div>

    <div class="studio-main">
      <!-- 画布区 -->
      <div ref="stageRef" class="stage" :class="{ paper: params.frame === 'paper' }">
        <span class="zoom-label mono">{{ Math.round(zoom * 100) }}%</span>
        <div v-if="!imageReady" class="stage-empty">
          <p>选一张图开始玩。</p>
          <button class="btn-primary" @click="fileInput?.click()">从本地上传</button>
        </div>
        <div
          v-show="imageReady"
          class="canvas-holder"
          :style="{ transform: `translate(${pan.x}px, ${pan.y}px) scale(${zoom})` }"
          @wheel="onWheel"
          @pointerdown="onPointerDown"
          @pointermove="onPointerMove"
          @pointerup="onPointerUp"
          @pointercancel="onPointerUp"
        >
          <canvas ref="canvasEl" />
        </div>
      </div>

      <!-- 模板面板 -->
      <aside class="panel">
        <div class="my-templates">
          <div class="panel-head">
            <span class="panel-title">我的模板</span>
            <button class="mini-btn" @click="saveAsTemplate">存当前参数</button>
          </div>
          <div v-if="myTemplates.length" class="my-list">
            <span v-for="t in myTemplates" :key="t.id" class="my-tpl" @click="applyMyTemplate(t)">
              {{ t.name }}
              <i class="del" @click.stop="removeMyTemplate(t)">×</i>
            </span>
          </div>
          <p v-else class="my-empty">调出一套喜欢的参数，存下来下次直接用。</p>
        </div>

        <div class="tabs">
          <button
            v-for="t in TEMPLATE_TABS"
            :key="t.key"
            :class="{ active: activeTab === t.key }"
            @click="activeTab = t.key"
          >
            {{ t.label }}
          </button>
        </div>

        <div class="preset-grid">
          <div v-for="p in presets" :key="p.name" class="preset" @click="applyPreset(p)">
            <canvas :ref="(el) => setThumbRef(`${activeTab}:${p.name}`, el)" />
            <span class="preset-name">{{ p.name }}</span>
          </div>
        </div>

        <!-- 参数区 -->
        <div class="params">
          <template v-if="activeTab === 'polaroid'">
            <label>白边宽度 <input v-model.number="params.polaroid.border" type="range" min="0.02" max="0.15" step="0.005" @change="commit" /></label>
            <label>底部留白 <input v-model.number="params.polaroid.bottom" type="range" min="0.05" max="0.4" step="0.01" @change="commit" /></label>
            <label class="row"><input v-model="params.polaroid.dateStamp" type="checkbox" @change="commit" /> 日期印章</label>
            <label>日期文字 <input v-model="params.polaroid.dateText" class="text-input mono" @change="commit" /></label>
          </template>

          <template v-else-if="activeTab === 'film'">
            <label>颗粒强度 <input v-model.number="params.film.grain" type="range" min="0" max="1" step="0.05" @change="commit" /></label>
            <label>暗角 <input v-model.number="params.film.vignette" type="range" min="0" max="1" step="0.05" @change="commit" /></label>
            <label>卷号文字 <input v-model="params.film.rollNo" class="text-input mono" @change="commit" /></label>
          </template>

          <template v-else-if="activeTab === 'paper'">
            <label>投影强度 <input v-model.number="params.paper.shadow" type="range" min="0" max="1" step="0.05" @change="commit" /></label>
            <label class="row">纸纹
              <select v-model="params.paper.texture" @change="commit">
                <option value="plain">米色净面</option>
                <option value="lined">稿纸格线</option>
              </select>
            </label>
          </template>

          <template v-else-if="activeTab === 'stamp'">
            <label>印章文字 <input v-model="params.stamp.text" class="text-input" maxlength="2" @change="commit" /></label>
            <label>颜色
              <select v-model="params.stamp.color" @change="commit">
                <option value="#A65C41">砖红</option>
                <option value="#3A3229">墨黑</option>
                <option value="#3E5C76">靛蓝</option>
              </select>
            </label>
            <label>旋转 <input v-model.number="params.stamp.rotation" type="range" min="-30" max="30" step="1" @change="commit" /></label>
            <label>透明度 <input v-model.number="params.stamp.opacity" type="range" min="0.2" max="1" step="0.05" @change="commit" /></label>
          </template>

          <template v-else-if="activeTab === 'sticker'">
            <p class="hint">点击上方贴纸加入画面，在画布上拖动定位（边缘自动吸附）。</p>
            <div v-if="params.stickers.length" class="sticker-list">
              <div v-for="(st, i) in params.stickers" :key="i" class="sticker-item">
                <span>{{ { cat: '小猫', coffee: '咖啡', star: '星星', tape: '胶带', note: '便签' }[st.type] }}</span>
                <input v-model.number="st.scale" type="range" min="0.4" max="3" step="0.1" @change="commit" />
                <input v-model.number="st.rotation" type="range" min="-45" max="45" step="1" @change="commit" />
                <button class="mini-btn" @click="params.stickers.splice(i, 1); commit()">移除</button>
              </div>
            </div>
          </template>

          <template v-else-if="activeTab === 'geometric'">
            <label>边框粗细 <input v-model.number="params.geometric.width" type="range" min="0.004" max="0.04" step="0.002" @change="commit" /></label>
            <label>圆角 <input v-model.number="params.geometric.radius" type="range" min="0" max="60" step="2" @change="commit" /></label>
            <label>颜色
              <select v-model="params.geometric.color" @change="commit">
                <option value="#3E6E8E">雾蓝</option>
                <option value="#626C59">暗橄榄</option>
                <option value="#B8913C">土黄</option>
                <option value="#A65C41">砖红</option>
              </select>
            </label>
          </template>

          <div class="filter-block">
            <p class="filter-title">滤镜</p>
            <label>暖调 <input v-model.number="params.filter.warmth" type="range" min="0" max="1" step="0.05" @change="commit" /></label>
            <label>颗粒 <input v-model.number="params.filter.grain" type="range" min="0" max="1" step="0.05" @change="commit" /></label>
            <label>暗角 <input v-model.number="params.filter.vignette" type="range" min="0" max="1" step="0.05" @change="commit" /></label>
          </div>

          <button v-if="params.frame" class="mini-btn clear" @click="clearFrame">去掉边框模板</button>
        </div>
      </aside>
    </div>

    <!-- 底部胶片条 -->
    <div class="film-strip">
      <div
        v-for="p in recentPhotos"
        :key="p.id"
        class="film-thumb"
        :class="{ active: photo?.id === p.id }"
        @click="openPhoto(p)"
      >
        <img :src="p.thumbnail_path" loading="lazy" alt="" />
      </div>
      <div class="film-thumb empty" @click="fileInput?.click()">换一张图</div>
      <input ref="fileInput" type="file" accept=".jpg,.jpeg,.png,.webp" hidden @change="pickLocal" />
    </div>

    <!-- 存进记录抽屉 -->
    <transition name="fade">
      <div v-if="saveDrawer" class="drawer-mask" @click.self="saveDrawer = false">
        <div class="drawer">
          <p class="drawer-title serif">存进记录</p>
          <p class="drawer-desc">
            美化后的图会存成这张照片的「美化版」，原图不会被覆盖；选择记录后，这张照片会插入到该记录中。
          </p>
          <label class="field">
            <span>插入到记录</span>
            <select v-model.number="targetRecordId" class="text-input">
              <option :value="null">暂不插入记录</option>
              <option v-for="r in records" :key="r.id" :value="r.id">
                {{ recordLabel(r) }} · {{ r.created_at.slice(0, 10) }}
              </option>
            </select>
          </label>
          <label v-if="targetRecordId" class="row">
            <input v-model="setCover" type="checkbox" /> 同时设为这条记录的封面
          </label>
          <p v-if="saveDone" class="save-done">已存好 ✓</p>
          <div class="drawer-actions">
            <button class="btn-secondary" @click="saveDrawer = false">取消</button>
            <button class="btn-primary" :disabled="saving || !imageReady" @click="saveToRecord">
              {{ saving ? '正在存…' : targetRecordId ? '保存并插入记录' : '存为美化图' }}
            </button>
          </div>
        </div>
      </div>
    </transition>
  </div>
</template>

<style scoped>
/* ============ 案头场景：暗房工作台（原型图 4） ============ */
.desk-studio {
  display: flex;
  flex-direction: column;
  height: 100vh;
  margin: -88px -280px -64px -40px;
  padding: 0;
}

/* 顶部工具条：桌面上的木条（右侧给时间索引栏留出 280px） */
.studio-top {
  display: flex;
  align-items: center;
  gap: 24px;
  height: 60px;
  padding: 0 304px 0 64px;
  margin-top: 88px;
  flex-shrink: 0;
}
.back {
  color: var(--color-text-2);
  cursor: pointer;
  font-size: 14px;
}
.back:hover {
  color: var(--color-text);
}
.history {
  display: flex;
  gap: 8px;
}
.tool-btn {
  border: 1px solid rgba(122, 107, 92, 0.5);
  background: rgba(244, 238, 225, 0.7);
  color: var(--color-text-2);
  padding: 6px 14px;
  font-size: 13px;
  border-radius: 4px;
  box-shadow: 2px 3px 6px rgba(12, 8, 4, 0.15);
}
.tool-btn:hover:not(:disabled) {
  border-color: rgba(166, 92, 65, 0.6);
  color: #a65c41;
}
.tool-btn:disabled {
  opacity: 0.4;
}
.top-actions {
  margin-left: auto;
  display: flex;
  gap: 12px;
}

.studio-main {
  flex: 1;
  display: flex;
  min-height: 0;
  padding: 0 304px 0 64px;
  gap: 24px;
}

/* 画布区：垫着网格衬板的桌面 */
.stage {
  flex: 1;
  position: relative;
  overflow: hidden;
  border-radius: 8px;
  background-color: #d9d0ba;
  background-image:
    linear-gradient(45deg, rgba(122, 107, 92, 0.08) 25%, transparent 25%),
    linear-gradient(-45deg, rgba(122, 107, 92, 0.08) 25%, transparent 25%),
    linear-gradient(45deg, transparent 75%, rgba(122, 107, 92, 0.08) 75%),
    linear-gradient(-45deg, transparent 75%, rgba(122, 107, 92, 0.08) 75%);
  background-size: 24px 24px;
  background-position: 0 0, 0 12px, 12px -12px, -12px 0;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow:
    inset 0 2px 8px rgba(60, 45, 30, 0.2),
    6px 10px 20px rgba(12, 8, 4, 0.25);
}
.stage.paper {
  background-color: #ddd4bf;
}
.zoom-label {
  position: absolute;
  top: 16px;
  left: 16px;
  font-size: 12px;
  color: var(--color-text-2);
  background: rgba(253, 250, 243, 0.9);
  border: 1px solid rgba(122, 107, 92, 0.4);
  padding: 2px 10px;
  border-radius: 8px;
  z-index: 5;
  box-shadow: 2px 3px 6px rgba(12, 8, 4, 0.2);
}
.stage-empty {
  text-align: center;
  color: var(--color-text-2);
}
.stage-empty p {
  margin-bottom: 20px;
}
.canvas-holder {
  cursor: grab;
  transform-origin: center center;
}
.canvas-holder:active {
  cursor: grabbing;
}
.canvas-holder canvas {
  display: block;
  max-width: none;
  box-shadow: 0 14px 36px rgba(30, 20, 10, 0.4);
}

/* 模板面板：纸质面板 */
.panel {
  width: 360px;
  overflow-y: auto;
  padding: 20px;
  flex-shrink: 0;
  background: url(/textures/card-paper.jpg) center / cover;
  border-radius: 8px;
  box-shadow:
    8px 12px 24px rgba(12, 8, 4, 0.35),
    inset 0 0 0 1px rgba(120, 100, 70, 0.12);
}
.panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}
.panel-title {
  font-family: var(--font-serif);
  font-size: 15px;
  color: #4a3f30;
}
.mini-btn {
  border: 1px solid rgba(122, 107, 92, 0.5);
  background: rgba(253, 250, 243, 0.6);
  color: var(--color-text-2);
  font-size: 12px;
  padding: 4px 10px;
  border-radius: 4px;
}
.mini-btn:hover {
  border-color: rgba(166, 92, 65, 0.6);
  color: #a65c41;
}
.my-empty {
  font-size: 12px;
  color: var(--color-text-2);
  opacity: 0.8;
  margin-bottom: 16px;
}
.my-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 16px;
}
.my-tpl {
  border: 1px solid #a65c41;
  color: #a65c41;
  background: rgba(166, 92, 65, 0.08);
  font-size: 12px;
  padding: 3px 10px;
  border-radius: 2px;
  cursor: pointer;
}
.my-tpl .del {
  margin-left: 6px;
  font-style: normal;
  opacity: 0.6;
}
.my-tpl .del:hover {
  opacity: 1;
}

.tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  border-bottom: 1px dashed rgba(122, 107, 92, 0.45);
  margin-bottom: 16px;
}
.tabs button {
  border: none;
  background: transparent;
  color: var(--color-text-2);
  font-size: 13px;
  padding: 8px 10px;
  font-family: var(--font-body);
  border-bottom: 2px solid transparent;
}
.tabs button.active {
  color: #a65c41;
  border-bottom-color: #a65c41;
}

.preset-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  margin-bottom: 20px;
}
.preset {
  cursor: pointer;
  border-radius: 6px;
  overflow: hidden;
  background: #fdfaf3;
  box-shadow:
    3px 5px 10px rgba(12, 8, 4, 0.22),
    inset 0 0 0 1px rgba(120, 100, 70, 0.12);
  transition: transform 0.16s ease, box-shadow 0.16s ease;
}
.preset:hover {
  transform: translateY(-3px);
  box-shadow:
    6px 10px 16px rgba(12, 8, 4, 0.32),
    inset 0 0 0 1px rgba(166, 92, 65, 0.5);
}
.preset canvas {
  width: 100%;
  display: block;
  background: #e4dcc8;
}
.preset-name {
  display: block;
  text-align: center;
  font-size: 12px;
  color: var(--color-text-2);
  padding: 6px 0;
}

.params {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.params label {
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 13px;
  color: var(--color-text-2);
}
.params label.row {
  flex-direction: row;
  align-items: center;
  gap: 10px;
}
.params input[type='range'] {
  width: 100%;
  accent-color: #a65c41;
}
.params select {
  border: 1px solid rgba(122, 107, 92, 0.5);
  background: rgba(253, 250, 243, 0.6);
  color: var(--color-text);
  padding: 5px 10px;
  font-family: var(--font-body);
  border-radius: 3px;
  outline: none;
}
.text-input {
  border: none;
  border-bottom: 1px solid rgba(122, 107, 92, 0.5);
  background: transparent;
  padding: 6px 2px;
  font-size: 14px;
  color: var(--color-text);
  outline: none;
  font-family: var(--font-body);
}
.text-input:focus {
  border-bottom-color: #a65c41;
}
.hint {
  font-size: 12px;
  color: var(--color-text-2);
  line-height: 1.8;
}
.sticker-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.sticker-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
}
.sticker-item span {
  width: 40px;
  flex-shrink: 0;
}
.sticker-item input[type='range'] {
  flex: 1;
}
.filter-block {
  border-top: 1px dashed rgba(122, 107, 92, 0.45);
  padding-top: 14px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.filter-title {
  font-size: 13px;
  color: var(--color-text);
}
.mini-btn.clear {
  align-self: flex-start;
}

/* 底部胶片条：真胶片 */
.film-strip {
  height: 96px;
  margin: 16px 304px 20px 64px;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 20px;
  overflow-x: auto;
  flex-shrink: 0;
  background:
    repeating-linear-gradient(90deg, #cfc8b8 0 10px, transparent 10px 26px) top / 100% 10px no-repeat,
    repeating-linear-gradient(90deg, #cfc8b8 0 10px, transparent 10px 26px) bottom / 100% 10px no-repeat,
    #3b3733;
  border-radius: 4px;
  box-shadow:
    5px 8px 16px rgba(12, 8, 4, 0.45),
    inset 0 1px 0 rgba(255, 255, 255, 0.1);
}
.film-thumb {
  height: 58px;
  width: 80px;
  flex-shrink: 0;
  border: 2px solid rgba(253, 250, 243, 0.85);
  cursor: pointer;
  opacity: 0.75;
  transition: opacity 0.16s ease, transform 0.16s ease;
}
.film-thumb:hover,
.film-thumb.active {
  opacity: 1;
  transform: translateY(-2px);
}
.film-thumb.active {
  outline: 2px solid #c9a05a;
}
.film-thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.film-thumb.empty {
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1px dashed rgba(253, 250, 243, 0.5);
  background: transparent;
  box-shadow: none;
  color: rgba(253, 250, 243, 0.7);
  font-size: 12px;
}

/* 抽屉 */
.drawer-mask {
  position: fixed;
  inset: 0;
  background: rgba(30, 22, 14, 0.45);
  z-index: 200;
  display: flex;
  align-items: flex-end;
  justify-content: center;
}
.drawer {
  width: 440px;
  background: url(/textures/card-paper.jpg) center / cover;
  border-radius: 12px 12px 0 0;
  padding: 28px;
  box-shadow: 0 -12px 32px rgba(12, 8, 4, 0.4);
}
.drawer-title {
  font-size: 20px;
  margin-bottom: 12px;
  color: #4a3f30;
}
.drawer-desc {
  font-size: 13px;
  color: var(--color-text-2);
  margin-bottom: 16px;
  line-height: 1.8;
}
.drawer .row {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  margin-bottom: 16px;
}
.save-done {
  color: #6b7a4d;
  font-size: 14px;
  margin-bottom: 12px;
}
.drawer-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

.btn-primary {
  border: none;
  border-radius: 4px;
  background: #a65c41;
  color: #fdf6e6;
  padding: 8px 24px;
  font-size: 14px;
  font-family: var(--font-serif);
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
.btn-secondary {
  border: 1.5px solid rgba(122, 107, 92, 0.6);
  border-radius: 4px;
  background: rgba(253, 250, 243, 0.6);
  color: var(--color-text-2);
  padding: 8px 20px;
  font-size: 14px;
  box-shadow: 2px 3px 6px rgba(12, 8, 4, 0.15);
}
.btn-secondary:hover {
  border-color: #a65c41;
  color: #a65c41;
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
  .desk-studio {
    margin: -88px -64px -64px -40px;
  }
  .studio-top,
  .studio-main {
    padding: 0 88px 0 64px;
  }
  .film-strip {
    margin: 16px 88px 20px 64px;
  }
}
@media (max-width: 1024px) {
  .desk-studio {
    margin: -88px -20px -64px;
  }
  .studio-top,
  .studio-main {
    padding: 0 44px;
  }
  .film-strip {
    margin: 16px 44px 20px;
  }
  .panel {
    width: 300px;
  }
}
</style>
