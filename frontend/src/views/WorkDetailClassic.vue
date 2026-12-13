<script setup>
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
  <div v-if="work" class="work-detail">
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
  </div>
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
.work-detail {
  max-width: 1080px;
  margin: 0 auto;
}
.top-row {
  display: flex;
  justify-content: space-between;
  margin-bottom: 24px;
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
  background: var(--color-card);
  border: 1px solid var(--color-line);
  border-radius: 8px;
  padding: 6px;
  z-index: 50;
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
  background: var(--color-bg-deep);
}
.menu-row.danger {
  color: var(--color-accent);
}

.cover {
  max-height: 480px;
  overflow: hidden;
  margin-bottom: 32px;
}
.cover img {
  width: 100%;
  max-height: 480px;
  object-fit: cover;
}

.head {
  margin-bottom: 40px;
}
.work-title {
  font-size: 36px;
  margin-bottom: 8px;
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
}
.tech-row {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.tech-chip {
  border: 1px solid var(--color-line);
  color: var(--color-text-2);
  font-size: 12px;
  padding: 2px 10px;
  border-radius: 2px;
}
.status-stamp {
  border: 1px solid var(--s-color);
  color: var(--s-color);
  font-size: 13px;
  padding: 4px 14px;
  letter-spacing: 0.1em;
  transform: rotate(-1.5deg);
  border-radius: 2px;
}
.status-stamp.solid {
  background: var(--s-color);
  color: #fffdf8;
}
.link-row {
  display: flex;
  gap: 12px;
}
.btn-primary {
  border: none;
  border-radius: 8px;
  background: var(--color-accent);
  color: var(--color-photo-white);
  padding: 10px 28px;
  font-size: 14px;
  font-family: var(--font-serif);
  display: inline-block;
}
.btn-secondary {
  border: 1px solid var(--color-text-2);
  border-radius: 8px;
  background: transparent;
  color: var(--color-text-2);
  padding: 10px 24px;
  font-size: 14px;
  display: inline-block;
}

.body-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  gap: 48px;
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
  background: var(--color-bg-deep);
  padding: 2px 6px;
  border-radius: 4px;
}
.desc :deep(pre) {
  background: var(--color-bg-deep);
  padding: 16px;
  border-radius: 8px;
  overflow-x: auto;
}

.devlog {
  margin-top: 56px;
}
.section-title {
  font-size: 24px;
  margin-bottom: 24px;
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
  border-bottom: 1px dashed var(--color-line);
  cursor: pointer;
  transition: background 0.16s ease;
}
.log-row:hover {
  background: var(--color-bg-deep);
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

.side-col {
  position: sticky;
  top: 88px;
  display: flex;
  flex-direction: column;
  gap: 32px;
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
  border: 1px solid var(--color-line);
  border-radius: 8px;
  margin-bottom: 8px;
  cursor: pointer;
  transition: background 0.16s ease;
}
.side-record:hover {
  background: var(--color-bg-deep);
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
</style>
