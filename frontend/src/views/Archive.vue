<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { metaApi, searchApi } from '../api'

const router = useRouter()

const keyword = ref('')
const results = ref([])
const total = ref(0)
const searching = ref(false)
const viewMode = ref('list') // list | waterfall
const categories = ref([])
const tagCloud = ref([])
const cloudOpen = ref(false)
const history = ref(JSON.parse(localStorage.getItem('search_history') || '[]'))
const inputFocused = ref(false)

// 组合筛选
const filterCategory = ref(null)
const filterTag = ref(null)
const filterMood = ref('')
const MOODS = ['很好', '愉快', '平静', '疲惫', '低落', '复杂']

let debounceTimer = null

watch([keyword, filterCategory, filterTag, filterMood], () => {
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(doSearch, 200)
})

async function doSearch() {
  let q = keyword.value.trim()
  // #标签 语法
  if (q.startsWith('#')) {
    const tagName = q.slice(1)
    const tags = await metaApi.tags()
    const tag = tags.list.find((t) => t.name === tagName)
    if (tag) {
      filterTag.value = tag
      q = ''
    }
  }
  if (!q && !filterTag.value && !filterCategory.value && !filterMood.value) {
    results.value = []
    total.value = 0
    return
  }
  searching.value = true
  try {
    const params = { q: q || ' ', type: 'all', page_size: 50 }
    if (filterCategory.value) params.category_id = filterCategory.value
    if (filterTag.value) params.tag_id = filterTag.value.id
    if (filterMood.value) params.mood = filterMood.value
    if (!q) {
      // 纯筛选时走记录列表接口更准，但搜索接口要求 q 必填，给一个空格兜底
      params.q = ' '
    }
    const data = await searchApi.search(params)
    results.value = data.list
    total.value = data.total
    if (q) pushHistory(q)
  } catch {
    results.value = []
    total.value = 0
  } finally {
    searching.value = false
  }
}

function pushHistory(q) {
  const list = [q, ...history.value.filter((h) => h !== q)].slice(0, 5)
  history.value = list
  localStorage.setItem('search_history', JSON.stringify(list))
}

function clearFilters() {
  filterCategory.value = null
  filterTag.value = null
  filterMood.value = ''
  keyword.value = ''
}

const hasFilter = computed(() => filterCategory.value || filterTag.value || filterMood.value)

onMounted(async () => {
  const [cats, cloud] = await Promise.all([metaApi.categories(), metaApi.tagCloud(50)])
  categories.value = cats.list
  tagCloud.value = cloud.list
})

function cloudSize(count) {
  const max = Math.max(...tagCloud.value.map((t) => t.count), 1)
  return 14 + (count / max) * 14
}

function goResult(item) {
  if (item.type === 'record') router.push(`/records/${item.id}`)
  else if (item.type === 'work') router.push(`/works/${item.id}`)
  else if (item.type === 'media') router.push('/collection')
  else if (item.type === 'photo') router.push('/gallery')
}
</script>

<template>
  <div class="archive-page">
    <!-- A 搜索框 -->
    <div class="search-area">
      <div class="search-box">
        <input
          v-model="keyword"
          class="search-input"
          placeholder="搜索正文、标题、标签…（#标签 直接搜标签）"
          @focus="inputFocused = true"
          @blur="setTimeout(() => (inputFocused = false), 150)"
        />
        <button v-if="keyword" class="clear-btn" @click="keyword = ''">×</button>
      </div>
      <div v-if="inputFocused && history.length" class="search-history">
        <span
          v-for="h in history"
          :key="h"
          class="history-chip"
          @mousedown.prevent="keyword = h"
        >
          {{ h }}
        </span>
      </div>
    </div>

    <div class="archive-body">
      <!-- B 分类树 -->
      <aside class="cat-tree">
        <div
          class="cat-item"
          :class="{ active: !filterCategory }"
          @click="filterCategory = null"
        >
          全部
        </div>
        <div
          v-for="c in categories"
          :key="c.id"
          class="cat-item"
          :class="{ active: filterCategory === c.id }"
          @click="filterCategory = c.id"
        >
          <span class="cat-dot" :style="{ background: c.color }" />
          {{ c.name }}
          <span class="cat-count mono">{{ c.record_count }}</span>
        </div>
      </aside>

      <!-- C 结果区 -->
      <section class="result-area">
        <div class="result-bar">
          <div class="chips">
            <span v-if="filterTag" class="filter-chip" @click="filterTag = null">
              #{{ filterTag.name }} ×
            </span>
            <span v-if="filterMood" class="filter-chip" @click="filterMood = ''">
              {{ filterMood }} ×
            </span>
            <select class="mood-select" v-model="filterMood">
              <option value="">全部心情</option>
              <option v-for="m in MOODS" :key="m" :value="m">{{ m }}</option>
            </select>
          </div>
          <div class="result-meta">
            <span v-if="total || searching" class="result-count">
              {{ searching ? '正在找…' : `找到 ${total} 条` }}
            </span>
            <button
              class="view-toggle"
              @click="viewMode = viewMode === 'list' ? 'waterfall' : 'list'"
            >
              {{ viewMode === 'list' ? '看图片' : '看文字' }}
            </button>
          </div>
        </div>

        <div v-if="results.length" :class="viewMode === 'list' ? 'result-list' : 'result-waterfall'">
          <template v-if="viewMode === 'list'">
            <div v-for="item in results" :key="item.type + item.id" class="result-row" @click="goResult(item)">
              <span class="row-date mono">{{ item.created_at.slice(0, 10) }}</span>
              <div class="row-main">
                <p class="row-title">{{ item.title }}</p>
                <p class="row-highlight" v-html="item.highlight" />
              </div>
              <img v-if="item.thumbnail_path" class="row-thumb photo-frame" :src="item.thumbnail_path" loading="lazy" alt="" />
              <span v-if="item.category" class="row-cat">{{ item.category.name }}</span>
            </div>
          </template>
          <template v-else>
            <div
              v-for="item in results.filter((i) => i.thumbnail_path)"
              :key="item.type + item.id"
              class="wf-card photo-frame"
              @click="goResult(item)"
            >
              <img :src="item.thumbnail_path" loading="lazy" alt="" />
              <p class="wf-title">{{ item.title }}</p>
            </div>
          </template>
        </div>

        <div v-else-if="keyword || hasFilter" class="no-result">
          <div class="no-icon">◎</div>
          <p>没找到。试试只搜一个词，或者去掉筛选条件。</p>
          <button class="text-btn" @click="clearFilters">清除全部筛选</button>
        </div>

        <div v-else class="idle-hint">
          <p>输入关键词开始找，或者点左边的分类慢慢翻。</p>
        </div>

        <!-- D 标签云 -->
        <div class="cloud-block">
          <button class="cloud-toggle" @click="cloudOpen = !cloudOpen">
            标签云 {{ cloudOpen ? '收起 ↑' : '展开 ↓' }}
          </button>
          <div v-if="cloudOpen" class="tag-cloud">
            <span
              v-for="t in tagCloud"
              :key="t.id"
              class="cloud-tag"
              :style="{ fontSize: cloudSize(t.count) + 'px' }"
              @click="filterTag = t"
            >
              {{ t.name }}
            </span>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.archive-page {
  display: flex;
  flex-direction: column;
}

/* A 搜索 */
.search-area {
  max-width: 720px;
  margin: 0 auto 48px;
  width: 100%;
  position: relative;
}
.search-box {
  display: flex;
  align-items: center;
  border-bottom: 1px solid var(--color-line);
  transition: border-color 0.2s ease;
}
.search-box:focus-within {
  border-bottom-color: var(--color-accent);
}
.search-input {
  flex: 1;
  border: none;
  background: transparent;
  font-size: 20px;
  font-family: var(--font-body);
  color: var(--color-text);
  padding: 12px 4px;
  outline: none;
}
.search-input::placeholder {
  color: var(--color-text-2);
  opacity: 0.6;
}
.clear-btn {
  border: none;
  background: transparent;
  color: var(--color-text-2);
  font-size: 22px;
}
.search-history {
  position: absolute;
  top: 100%;
  left: 0;
  right: 0;
  background: var(--color-card);
  border: 1px solid var(--color-line);
  border-radius: 8px;
  padding: 10px;
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  z-index: 20;
}
.history-chip {
  border: 1px solid var(--color-line);
  color: var(--color-text-2);
  font-size: 12px;
  padding: 3px 10px;
  border-radius: 2px;
  cursor: pointer;
}
.history-chip:hover {
  border-color: var(--color-accent);
  color: var(--color-accent);
}

/* B/C 布局 */
.archive-body {
  display: grid;
  grid-template-columns: 240px minmax(0, 1fr);
  gap: 48px;
  align-items: start;
}
.cat-tree {
  position: sticky;
  top: 88px;
}
.cat-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  font-size: 15px;
  color: var(--color-text-2);
  cursor: pointer;
  position: relative;
  transition: color 0.16s ease;
}
.cat-item.active {
  color: var(--color-text);
}
.cat-item.active::before {
  content: '';
  position: absolute;
  left: 0;
  top: 10px;
  bottom: 10px;
  width: 2px;
  background: var(--color-accent);
}
.cat-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}
.cat-count {
  margin-left: auto;
  font-size: 12px;
  color: var(--color-text-2);
}

/* C 结果区 */
.result-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  gap: 16px;
}
.chips {
  display: flex;
  gap: 8px;
  align-items: center;
}
.filter-chip {
  border: 1px solid var(--color-accent);
  color: var(--color-accent);
  font-size: 12px;
  padding: 3px 10px;
  border-radius: 2px;
  cursor: pointer;
}
.mood-select {
  border: 1px solid var(--color-line);
  background: transparent;
  color: var(--color-text);
  font-size: 13px;
  padding: 4px 8px;
  border-radius: 2px;
  outline: none;
  font-family: var(--font-body);
}
.result-meta {
  display: flex;
  align-items: center;
  gap: 16px;
}
.result-count {
  font-size: 13px;
  color: var(--color-text-2);
}
.view-toggle {
  border: 1px solid var(--color-line);
  background: transparent;
  color: var(--color-text-2);
  font-size: 13px;
  padding: 5px 14px;
  border-radius: 2px;
}
.view-toggle:hover {
  background: var(--color-bg-deep);
}

.result-row {
  display: flex;
  align-items: center;
  gap: 16px;
  min-height: 88px;
  border-bottom: 1px dashed var(--color-line);
  padding: 12px 8px;
  cursor: pointer;
  transition: background 0.16s ease;
}
.result-row:hover {
  background: var(--color-bg-deep);
}
.row-date {
  font-size: 12px;
  color: var(--color-text-2);
  flex-shrink: 0;
}
.row-main {
  flex: 1;
  min-width: 0;
}
.row-title {
  font-size: 15px;
  margin-bottom: 4px;
}
.row-highlight {
  font-size: 13px;
  color: var(--color-text-2);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.row-highlight :deep(em) {
  background: var(--color-accent);
  color: var(--color-photo-white);
  font-style: normal;
  padding: 0 2px;
  border-radius: 2px;
}
.row-thumb {
  width: 64px;
  height: 64px;
  object-fit: cover;
  flex-shrink: 0;
  border-width: 3px;
}
.row-cat {
  font-size: 11px;
  color: var(--color-text-2);
  flex-shrink: 0;
}

.result-waterfall {
  columns: 4 200px;
  column-gap: 16px;
}
.wf-card {
  break-inside: avoid;
  margin-bottom: 16px;
  cursor: pointer;
}
.wf-card img {
  width: 100%;
}
.wf-title {
  font-size: 13px;
  padding: 8px 4px 2px;
}

.no-result,
.idle-hint {
  text-align: center;
  padding: 80px 0;
  color: var(--color-text-2);
}
.no-icon {
  font-size: 48px;
  color: var(--color-line);
  margin-bottom: 16px;
}
.text-btn {
  border: none;
  background: transparent;
  color: var(--color-accent);
  font-size: 13px;
  text-decoration: underline;
  text-underline-offset: 3px;
  margin-top: 12px;
}

/* D 标签云 */
.cloud-block {
  margin-top: 48px;
  border-top: 1px dashed var(--color-line);
  padding-top: 16px;
}
.cloud-toggle {
  border: none;
  background: transparent;
  color: var(--color-text-2);
  font-size: 13px;
}
.tag-cloud {
  display: flex;
  flex-wrap: wrap;
  gap: 16px 24px;
  align-items: baseline;
  padding: 20px 0;
}
.cloud-tag {
  color: var(--color-text-2);
  cursor: pointer;
  transition: color 0.16s ease;
}
.cloud-tag:hover {
  color: var(--color-accent);
}
</style>
