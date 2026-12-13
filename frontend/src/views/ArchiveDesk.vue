<script setup>
// P7 归档搜索（案头布景）：检索卡 + 分类档案盒 + 结果单 —— 原型图 11
// 逻辑与册页版一致，视觉重做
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
    const params = { q, type: 'all', page_size: 50 }
    if (filterCategory.value) params.category_id = filterCategory.value
    if (filterTag.value) params.tag_id = filterTag.value.id
    if (filterMood.value) params.mood = filterMood.value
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
  <div class="desk-archive">
    <!-- A 检索卡 -->
    <div class="search-area">
      <div class="search-card">
        <svg class="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
          <circle cx="11" cy="11" r="7" />
          <path d="M20 20l-4-4" />
        </svg>
        <input
          v-model="keyword"
          class="search-input serif"
          placeholder="搜索正文、标题、标签…（#标签 直接搜标签）"
          @focus="inputFocused = true"
          @blur="setTimeout(() => (inputFocused = false), 150)"
        />
        <button v-if="keyword" class="clear-btn" @click="keyword = ''">×</button>
      </div>
      <div v-if="history.length" class="search-history" :class="{ show: inputFocused }">
        <span class="history-label">最近搜索：</span>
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
      <!-- B 分类档案盒 -->
      <aside class="cat-panel">
        <p class="panel-title serif">档案分类</p>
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
              <img v-if="item.thumbnail_path" class="row-thumb" :src="item.thumbnail_path" loading="lazy" alt="" />
              <span v-if="item.category" class="row-cat">{{ item.category.name }}</span>
            </div>
          </template>
          <template v-else>
            <div
              v-for="item in results.filter((i) => i.thumbnail_path)"
              :key="item.type + item.id"
              class="wf-card"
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
          <button class="cloud-toggle serif" @click="cloudOpen = !cloudOpen">
            关系 {{ cloudOpen ? '收起 ↑' : '展开 ↓' }}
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
/* ============ 案头场景：光源左上，投影统一朝右下 ============ */
.desk-archive {
  margin: -88px -280px -64px -40px;
  padding: 108px 280px 48px 40px;
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

/* ============ A 检索卡 ============ */
.search-area {
  max-width: 720px;
  margin: 0 auto 36px;
  width: 100%;
  position: relative;
}
.search-card {
  display: flex;
  align-items: center;
  gap: 12px;
  background: url(/textures/card-paper.jpg) center / cover;
  border-radius: 6px;
  padding: 6px 20px;
  transform: rotate(-0.3deg);
  box-shadow:
    8px 12px 22px rgba(12, 8, 4, 0.32),
    inset 0 0 0 1px rgba(120, 100, 70, 0.12);
  transition: box-shadow 0.2s ease;
}
.search-card:focus-within {
  box-shadow:
    10px 16px 28px rgba(12, 8, 4, 0.4),
    inset 0 0 0 1px rgba(166, 92, 65, 0.45);
}
.search-icon {
  width: 20px;
  height: 20px;
  color: var(--color-text-2);
  flex-shrink: 0;
}
.search-input {
  flex: 1;
  border: none;
  background: transparent;
  font-size: 19px;
  color: var(--color-text);
  padding: 12px 0;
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

/* 最近搜索：药丸小签 */
.search-history {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  margin-top: 14px;
  opacity: 0.55;
  transition: opacity 0.2s ease;
}
.search-history.show,
.search-history:hover {
  opacity: 1;
}
.history-label {
  font-size: 13px;
  color: var(--color-text-2);
}
.history-chip {
  border: 1px solid rgba(122, 107, 92, 0.5);
  background: rgba(244, 238, 225, 0.7);
  color: var(--color-text-2);
  font-size: 12px;
  padding: 3px 12px;
  border-radius: 10px;
  cursor: pointer;
  box-shadow: 1px 2px 4px rgba(12, 8, 4, 0.15);
}
.history-chip:hover {
  border-color: #a65c41;
  color: #a65c41;
}

/* ============ B 分类档案盒 ============ */
.archive-body {
  display: grid;
  grid-template-columns: 250px minmax(0, 1fr);
  gap: 44px;
  align-items: start;
}
.cat-panel {
  position: sticky;
  top: 108px;
  background: url(/textures/card-paper.jpg) center / cover;
  border-radius: 6px;
  padding: 20px 16px 16px;
  transform: rotate(-0.4deg);
  box-shadow:
    8px 12px 24px rgba(12, 8, 4, 0.35),
    inset 0 0 0 1px rgba(120, 100, 70, 0.12);
}
.panel-title {
  font-size: 16px;
  letter-spacing: 0.12em;
  color: var(--color-text);
  padding-bottom: 12px;
  margin-bottom: 8px;
  border-bottom: 1px solid rgba(122, 107, 92, 0.35);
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
  border-radius: 3px;
  transition: background 0.16s ease, color 0.16s ease;
}
.cat-item.active {
  color: #a65c41;
  background: rgba(166, 92, 65, 0.1);
}
.cat-item.active::before {
  content: '';
  position: absolute;
  left: 0;
  top: 8px;
  bottom: 8px;
  width: 3px;
  background: #a65c41;
  border-radius: 2px;
}
.cat-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  box-shadow: 1px 1px 2px rgba(30, 20, 10, 0.3);
}
.cat-count {
  margin-left: auto;
  font-size: 12px;
  color: var(--color-text-2);
}

/* ============ C 结果区 ============ */
.result-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  gap: 16px;
}
.chips {
  display: flex;
  gap: 8px;
  align-items: center;
}
.filter-chip {
  border: 1px solid #a65c41;
  color: #a65c41;
  background: rgba(166, 92, 65, 0.08);
  font-size: 12px;
  padding: 3px 10px;
  border-radius: 2px;
  cursor: pointer;
}
.mood-select {
  border: 1px solid rgba(122, 107, 92, 0.5);
  background: rgba(244, 238, 225, 0.7);
  color: var(--color-text);
  font-size: 13px;
  padding: 4px 8px;
  border-radius: 3px;
  outline: none;
  font-family: var(--font-body);
  box-shadow: 1px 2px 4px rgba(12, 8, 4, 0.12);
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
  border: 1px solid rgba(122, 107, 92, 0.5);
  background: rgba(244, 238, 225, 0.7);
  color: var(--color-text-2);
  font-size: 13px;
  padding: 5px 14px;
  border-radius: 3px;
  box-shadow: 1px 2px 4px rgba(12, 8, 4, 0.12);
}
.view-toggle:hover {
  color: #a65c41;
  border-color: rgba(166, 92, 65, 0.6);
}

/* 结果行：档案单 */
.result-list {
  background: url(/textures/card-paper.jpg) center / cover;
  border-radius: 6px;
  padding: 8px 24px;
  box-shadow:
    8px 12px 24px rgba(12, 8, 4, 0.32),
    inset 0 0 0 1px rgba(120, 100, 70, 0.12);
}
.result-row {
  display: flex;
  align-items: center;
  gap: 16px;
  min-height: 88px;
  border-bottom: 1px dashed rgba(122, 107, 92, 0.4);
  padding: 12px 8px;
  cursor: pointer;
  border-radius: 3px;
  transition: background 0.16s ease;
}
.result-row:last-child {
  border-bottom: none;
}
.result-row:hover {
  background: rgba(122, 107, 92, 0.1);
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
  background: #a65c41;
  color: #fdf6e6;
  font-style: normal;
  padding: 0 2px;
  border-radius: 2px;
}
.row-thumb {
  width: 64px;
  height: 64px;
  object-fit: cover;
  flex-shrink: 0;
  background: #fdfaf3;
  padding: 4px;
  box-shadow: 2px 3px 6px rgba(12, 8, 4, 0.3);
}
.row-cat {
  font-size: 11px;
  color: var(--color-text-2);
  flex-shrink: 0;
}

/* 图片瀑布流 */
.result-waterfall {
  columns: 4 200px;
  column-gap: 20px;
}
.wf-card {
  break-inside: avoid;
  margin-bottom: 20px;
  cursor: pointer;
  background: #fdfaf3;
  padding: 8px 8px 4px;
  box-shadow:
    6px 9px 16px rgba(12, 8, 4, 0.3),
    inset 0 0 0 1px rgba(120, 100, 70, 0.1);
}
.wf-card img {
  width: 100%;
  display: block;
}
.wf-title {
  font-size: 13px;
  padding: 8px 4px 6px;
  color: var(--color-text);
}

.no-result,
.idle-hint {
  text-align: center;
  padding: 80px 0;
  color: var(--color-text-2);
}
.no-icon {
  font-size: 48px;
  color: rgba(122, 107, 92, 0.5);
  margin-bottom: 16px;
}
.text-btn {
  border: none;
  background: transparent;
  color: #a65c41;
  font-size: 13px;
  text-decoration: underline;
  text-underline-offset: 3px;
  margin-top: 12px;
}

/* ============ D 关系标签云 ============ */
.cloud-block {
  margin-top: 44px;
  border-top: 1px dashed rgba(122, 107, 92, 0.45);
  padding-top: 16px;
}
.cloud-toggle {
  border: none;
  background: transparent;
  color: var(--color-text-2);
  font-size: 15px;
  letter-spacing: 0.12em;
}
.cloud-toggle:hover {
  color: #a65c41;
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
  transition: color 0.16s ease, transform 0.16s ease;
}
.cloud-tag:hover {
  color: #a65c41;
  transform: scale(1.06);
}

@media (max-width: 1280px) {
  .desk-archive {
    margin: -88px -64px -64px -40px;
    padding: 108px 64px 48px 40px;
  }
}
@media (max-width: 1024px) {
  .desk-archive {
    margin: -88px -20px -64px;
    padding: 108px 20px 48px;
  }
  .archive-body {
    grid-template-columns: 1fr;
  }
  .cat-panel {
    position: static;
  }
}
</style>
