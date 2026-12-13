<script setup>
// 作品详情（案头布景）：项目档案袋；逻辑与册页版一致，视觉重做
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { workApi } from '../api'
import { renderMarkdown } from '../utils/format'

const route = useRoute()
const router = useRouter()

const work = ref(null)
const loading = ref(true)
const errorMessage = ref('')
const moreOpen = ref(false)

const STATUS_STYLE = {
  0: { label: '进行中', color: '#B8913C', solid: false },
  1: { label: '已完成', color: '#626C59', solid: true },
  2: { label: '已归档', color: '#A89A89', solid: false },
}

const renderedDesc = computed(() => renderMarkdown(work.value?.description))

// 开发日志按月分组
const logByMonth = computed(() => {
  const groups = []
  let current = null
  for (const r of work.value?.related_records ?? []) {
    const key = r.created_at.slice(0, 7)
    if (!current || current.key !== key) {
      current = { key, label: `${key.slice(0, 4)} 年 ${Number(key.slice(5))} 月`, items: [] }
      groups.push(current)
    }
    current.items.push(r)
  }
  return groups
})

async function load() {
  loading.value = true
  errorMessage.value = ''
  work.value = null
  try {
    work.value = await workApi.detail(route.params.id)
  } catch (err) {
    errorMessage.value = err?.code === 40401 ? '这个作品不存在，或者已经被删除了。' : '作品加载失败，请稍后重试。'
  } finally {
    loading.value = false
  }
}

onMounted(load)
watch(() => route.params.id, () => route.params.id && load())

async function doDelete() {
  moreOpen.value = false
  if (!window.confirm(`删除作品「${work.value.name}」？相关记录不会被删除。`)) return
  await workApi.remove(work.value.id)
  router.replace('/works')
}
</script>

<template>
  <div v-if="work" class="work-detail desk-work"><div class="dossier">
    <div class="top-row">
      <span class="back" @click="router.push('/works')">← 返回作品集</span>
      <div class="more-wrap">
        <button class="more-btn" @click="moreOpen = !moreOpen">⋯ 更多</button>
        <transition name="fade">
          <div v-if="moreOpen" class="more-menu" @mouseleave="moreOpen = false">
            <button class="menu-row danger" @click="doDelete">删除</button>
          </div>
        </transition>
      </div>
    </div>

    <!-- A 封面 -->
    <div v-if="work.cover" class="cover photo-frame">
      <img :src="work.cover.thumbnail_path" alt="" />
    </div>

    <!-- B 头部 -->
    <div class="head">
      <h1 class="work-title serif">{{ work.name }}</h1>
      <p class="work-intro">{{ work.intro }}</p>
      <div class="head-row">
        <div class="tech-row">
          <span v-for="t in work.tech_stack" :key="t" class="tech-chip mono">{{ t }}</span>
        </div>
        <span
          class="status-stamp"
          :class="{ solid: STATUS_STYLE[work.status].solid }"
          :style="{ '--s-color': STATUS_STYLE[work.status].color }"
        >
          {{ STATUS_STYLE[work.status].label }}
        </span>
      </div>
      <div class="link-row">
        <a v-if="work.preview_url" class="btn-primary" :href="work.preview_url" target="_blank" rel="noopener">访问项目</a>
        <a v-if="work.repo_url" class="btn-secondary" :href="work.repo_url" target="_blank" rel="noopener">源码</a>
      </div>
    </div>

    <div class="body-grid">
      <!-- C 正文 -->
      <div class="main-col">
        <div class="desc" v-html="renderedDesc" />

        <!-- E 开发日志 -->
        <div v-if="logByMonth.length" class="devlog">
          <h2 class="section-title serif">开发日志</h2>
          <div v-for="g in logByMonth" :key="g.key" class="log-month">
            <p class="log-month-label serif">{{ g.label }}</p>
            <div
              v-for="r in g.items"
              :key="r.id"
              class="log-row"
              @click="router.push(`/records/${r.id}`)"
            >
              <span class="log-date mono">{{ r.created_at.slice(5, 10).replace('-', '.') }}</span>
              <span class="log-title">{{ r.title || r.excerpt }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- D 右侧信息栏 -->
      <aside class="side-col">
        <div class="side-block">
          <p class="side-label">起止时间</p>
          <p class="side-value mono">
            {{ work.start_at || '—' }} ~ {{ work.finish_at || '进行中' }}
          </p>
        </div>
        <div v-if="work.related_records.length" class="side-block">
          <p class="side-label">关联记录</p>
          <div
            v-for="r in work.related_records.slice(0, 3)"
            :key="r.id"
            class="side-record"
            @click="router.push(`/records/${r.id}`)"
          >
            <span class="side-record-date mono">{{ r.created_at.slice(5, 10).replace('-', '.') }}</span>
            <span class="side-record-title">{{ r.title || r.excerpt }}</span>
          </div>
        </div>
      </aside>
    </div>
  </div></div>
  <div v-else class="work-state">
    <p v-if="loading">正在打开作品档案…</p>
    <template v-else>
      <p>{{ errorMessage }}</p>
      <button class="btn-secondary" @click="router.push('/works')">返回作品集</button>
    </template>
  </div>
</template>

<style scoped>
.work-state {
  min-height: 50vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 20px;
  color: var(--color-text-2);
}
/* ============ 案头场景：项目档案袋 ============ */
.desk-work {
  margin: -88px -280px -64px -40px;
  padding: 108px 280px 48px 40px;
  min-height: 100vh;
}
.dossier {
  max-width: 980px;
  margin: 0 auto;
  position: relative;
  background:
    repeating-linear-gradient(
      180deg,
      transparent 0,
      transparent 35px,
      rgba(122, 107, 92, 0.14) 35px,
      rgba(122, 107, 92, 0.14) 36px
    ),
    url(/textures/card-paper.jpg) center / cover;
  background-position: 0 100px, center;
  border-radius: 4px;
  padding: 40px 52px 48px;
  transform: rotate(0.2deg);
  box-shadow:
    12px 18px 34px rgba(12, 8, 4, 0.4),
    3px 6px 12px rgba(12, 8, 4, 0.3),
    inset 0 0 0 1px rgba(120, 100, 70, 0.12);
}
.dossier::before {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: 4px;
  box-shadow:
    inset -3px -4px 0 rgba(150, 130, 96, 0.2),
    inset 2px 2px 0 rgba(255, 255, 255, 0.45);
  pointer-events: none;
}

.top-row {
  display: flex;
  justify-content: space-between;
  margin-bottom: 24px;
  padding-bottom: 14px;
  border-bottom: 1px solid rgba(122, 107, 92, 0.35);
}
.back {
  color: var(--color-text-2);
  cursor: pointer;
  font-size: 14px;
}
.back:hover {
  color: var(--color-text);
}
.more-wrap {
  position: relative;
}
.more-btn {
  border: none;
  background: transparent;
  color: var(--color-text-2);
  font-size: 14px;
}
.more-menu {
  position: absolute;
  right: 0;
  top: 28px;
  width: 120px;
  background: url(/textures/card-paper.jpg) center / cover;
  border-radius: 8px;
  padding: 6px;
  z-index: 50;
  box-shadow: 8px 12px 24px rgba(12, 8, 4, 0.35);
}
.menu-row {
  border: none;
  background: transparent;
  width: 100%;
  text-align: left;
  padding: 8px 10px;
  font-size: 13px;
  color: var(--color-text);
  border-radius: 6px;
}
.menu-row:hover {
  background: rgba(122, 107, 92, 0.14);
}
.menu-row.danger {
  color: #a65c41;
}

/* 封面：拍立得 */
.cover {
  max-width: 640px;
  margin: 0 auto 36px;
  background: #fdfaf3;
  padding: 12px 12px 14px;
  transform: rotate(-0.8deg);
  box-shadow:
    10px 16px 28px rgba(12, 8, 4, 0.4),
    inset 0 0 0 1px rgba(120, 100, 70, 0.1);
}
.cover img {
  width: 100%;
  max-height: 420px;
  object-fit: cover;
  display: block;
}

.head {
  margin-bottom: 36px;
}
.work-title {
  font-size: 38px;
  margin-bottom: 8px;
  color: #4a3f30;
}
.work-intro {
  color: var(--color-text-2);
  margin-bottom: 20px;
}
.head-row {
  display: flex;
  align-items: center;
  gap: 20px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}
.tech-row {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.tech-chip {
  border: 1px solid rgba(122, 107, 92, 0.5);
  background: rgba(253, 250, 243, 0.5);
  color: var(--color-text-2);
  font-size: 12px;
  padding: 2px 10px;
  border-radius: 2px;
}
.status-stamp {
  border: 2px solid var(--s-color);
  color: var(--s-color);
  font-size: 13px;
  padding: 4px 14px;
  letter-spacing: 0.1em;
  transform: rotate(-3deg);
  border-radius: 3px;
  box-shadow: 1px 2px 4px rgba(30, 15, 8, 0.15);
}
.status-stamp.solid {
  background: var(--s-color);
  color: #fdf6e6;
}
.link-row {
  display: flex;
  gap: 12px;
}
.btn-primary {
  border: none;
  border-radius: 4px;
  background: #a65c41;
  color: #fdf6e6;
  padding: 10px 28px;
  font-size: 14px;
  font-family: var(--font-serif);
  display: inline-block;
  box-shadow:
    3px 5px 10px rgba(30, 15, 8, 0.35),
    inset 0 1px 0 rgba(255, 220, 190, 0.3);
}
.btn-secondary {
  border: 1.5px solid rgba(122, 107, 92, 0.6);
  border-radius: 4px;
  background: rgba(253, 250, 243, 0.6);
  color: var(--color-text-2);
  padding: 10px 24px;
  font-size: 14px;
  display: inline-block;
  box-shadow: 2px 3px 6px rgba(12, 8, 4, 0.15);
}

.body-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 280px;
  gap: 44px;
  align-items: start;
}
.desc {
  font-size: 16px;
  line-height: 1.9;
}
.desc :deep(h1),
.desc :deep(h2),
.desc :deep(h3) {
  font-family: var(--font-serif);
  margin: 32px 0 16px;
}
.desc :deep(p) {
  margin-bottom: 20px;
}
.desc :deep(code) {
  font-family: var(--font-mono);
  font-size: 0.9em;
  background: rgba(122, 107, 92, 0.12);
  padding: 2px 6px;
  border-radius: 4px;
}
.desc :deep(pre) {
  background: rgba(122, 107, 92, 0.14);
  padding: 16px;
  border-radius: 8px;
  overflow-x: auto;
}

.devlog {
  margin-top: 48px;
}
.section-title {
  font-size: 22px;
  margin-bottom: 20px;
  color: #4a3f30;
}
.log-month {
  margin-bottom: 24px;
}
.log-month-label {
  font-size: 16px;
  color: var(--color-text-2);
  margin-bottom: 8px;
}
.log-row {
  display: flex;
  gap: 16px;
  padding: 8px;
  border-bottom: 1px dashed rgba(122, 107, 92, 0.45);
  cursor: pointer;
  border-radius: 3px;
  transition: background 0.16s ease;
}
.log-row:hover {
  background: rgba(122, 107, 92, 0.1);
}
.log-date {
  font-size: 13px;
  color: var(--color-text-2);
  flex-shrink: 0;
}
.log-title {
  font-size: 14px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* 侧栏：钉着的小便签 */
.side-col {
  position: sticky;
  top: 108px;
  display: flex;
  flex-direction: column;
  gap: 22px;
}
.side-block {
  position: relative;
  background: linear-gradient(160deg, #f6eece, #efe4b8);
  border-radius: 2px;
  padding: 24px 20px 18px;
  box-shadow:
    6px 9px 16px rgba(12, 8, 4, 0.3),
    inset 0 0 0 1px rgba(120, 100, 70, 0.08);
}
.side-block::before {
  content: '';
  position: absolute;
  top: -7px;
  left: 50%;
  transform: translateX(-50%);
  width: 14px;
  height: 14px;
  border-radius: 50%;
  background: radial-gradient(circle at 35% 28%, #d4755c, #a34c38 55%, #6e2f20);
  box-shadow: 2px 4px 5px rgba(10, 6, 3, 0.45), inset 0 1px 2px rgba(255, 220, 200, 0.5);
}
.side-block:nth-child(2) {
  background: linear-gradient(160deg, #eef0e0, #e2e6cd);
  transform: rotate(0.8deg);
}
.side-block:nth-child(1) {
  transform: rotate(-0.6deg);
}
.side-label {
  font-size: 12px;
  color: var(--color-text-2);
  letter-spacing: 0.1em;
  margin-bottom: 10px;
}
.side-value {
  font-size: 14px;
}
.side-record {
  display: flex;
  gap: 10px;
  padding: 10px;
  border: 1px solid rgba(122, 107, 92, 0.4);
  border-radius: 4px;
  margin-bottom: 8px;
  cursor: pointer;
  background: rgba(253, 250, 243, 0.5);
  transition: background 0.16s ease;
}
.side-record:hover {
  background: rgba(122, 107, 92, 0.12);
}
.side-record-date {
  font-size: 12px;
  color: var(--color-text-2);
  flex-shrink: 0;
}
.side-record-title {
  font-size: 13px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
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
  .desk-work {
    margin: -88px -64px -64px -40px;
    padding: 108px 64px 48px 40px;
  }
}
@media (max-width: 1024px) {
  .desk-work {
    margin: -88px -20px -64px;
    padding: 108px 20px 48px;
  }
  .body-grid {
    grid-template-columns: 1fr;
  }
}
</style>
