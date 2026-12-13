<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

// 右侧时间索引：对齐原型图 1 —— 年份 + 当年照片 + 记录注脚 + 底部分类签
import { dashboardApi, metaApi } from '../../api'
import { useThemeStore } from '../../stores/theme'

const route = useRoute()
const router = useRouter()
const themeStore = useThemeStore()
const collapsed = ref(localStorage.getItem('rail_collapsed') === '1')
// 案头布景：全站面板压更厚的纸质投影
const onDesk = computed(() => themeStore.homeStyle === 'desk')

function syncDefault() {
  if (localStorage.getItem('rail_collapsed') === null) {
    collapsed.value = window.innerWidth < 1280
  }
}

function toggle() {
  collapsed.value = !collapsed.value
  localStorage.setItem('rail_collapsed', collapsed.value ? '1' : '0')
}

const currentYear = new Date().getFullYear()
const years = ref([])
const categories = ref([])

onMounted(async () => {
  syncDefault()
  window.addEventListener('resize', syncDefault)
  try {
    const data = await dashboardApi.years()
    const list = data.list ?? []
    years.value = list.some((y) => y.year === currentYear)
      ? list
      : [{ year: currentYear, count: 0, cover: null, titles: [] }, ...list]
  } catch {
    years.value = [{ year: currentYear, count: 0, cover: null, titles: [] }]
  }
  try {
    const data = await metaApi.categories()
    categories.value = (data.list ?? []).filter((c) => !c.is_deleted).slice(0, 5)
  } catch {
    // 分类签是辅助入口，失败不挡面板
  }
})
onBeforeUnmount(() => window.removeEventListener('resize', syncDefault))
</script>

<template>
  <aside class="index-rail" :class="{ collapsed, 'on-desk': onDesk }">
    <button class="collapse-btn" :title="collapsed ? '展开索引' : '收起索引'" @click="toggle">
      {{ collapsed ? '⟨' : '⟩' }}
    </button>

    <div v-if="!collapsed" class="rail-panel">
      <div class="rail-head">
        <span class="rail-title serif">时间索引</span>
        <button class="rail-search" title="搜索" @click="router.push('/archive')">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
            <circle cx="11" cy="11" r="7" />
            <path d="m20 20-3.5-3.5" />
          </svg>
        </button>
      </div>
      <div class="rail-divider" />

      <div class="rail-years">
        <div
          v-for="(y, i) in years"
          :key="y.year"
          class="year-node"
          @click="router.push({ path: '/timeline', query: { year: y.year } })"
        >
          <span class="node-dot" :class="{ active: i === 0 }" />
          <div class="year-body">
            <div class="year-line">
              <span class="node-year serif" :class="{ current: i === 0 }">{{ y.year }}</span>
              <span v-if="y.count" class="node-count mono">{{ y.count }}</span>
            </div>
            <div v-if="y.cover" class="year-photo">
              <img :src="y.cover" loading="lazy" alt="" />
            </div>
            <p
              v-for="t in y.titles"
              :key="t.id ?? t"
              class="year-note"
              :class="{ link: t.id }"
              @click.stop="t.id && router.push(`/records/${t.id}`)"
            >{{ t.title ?? t }}</p>
          </div>
        </div>
        <p v-if="!years.some((y) => y.count)" class="rail-hint">
          记录多起来后，这里会长出年份与照片。
        </p>
      </div>

      <div class="rail-cats">
        <span
          v-for="c in categories"
          :key="c.id"
          class="cat-chip"
          :style="{ '--cat-color': c.color }"
          @click="router.push({ path: '/archive', query: { category_id: c.id } })"
        >{{ c.name }}</span>
      </div>
    </div>
    <div v-else class="rail-narrow" title="展开索引" @click="toggle">
      <span class="narrow-line" />
    </div>
  </aside>
</template>

<style scoped>
.index-rail {
  position: fixed;
  top: 88px;
  right: 24px;
  bottom: 56px;
  width: 240px;
  transition: width 0.24s ease;
  z-index: 90;
}
.index-rail.collapsed {
  width: 24px;
  right: 0;
}

.collapse-btn {
  position: absolute;
  top: 12px;
  right: 12px;
  width: 24px;
  height: 24px;
  border: none;
  background: transparent;
  color: var(--color-text-2);
  font-size: 13px;
  border-radius: 4px;
  z-index: 2;
}
.collapse-btn:hover {
  background: var(--color-bg-deep);
}

.rail-panel {
  height: 100%;
  background: var(--color-card);
  border: 1px solid var(--color-line);
  border-radius: var(--radius-card);
  padding: 24px 24px 16px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
}
.index-rail.on-desk .rail-panel {
  background: url(/textures/card-paper.jpg) center / cover;
  border: none;
  border-radius: 4px;
  transform: rotate(0.4deg);
  box-shadow:
    12px 18px 36px rgba(10, 6, 3, 0.5),
    3px 5px 10px rgba(10, 6, 3, 0.35),
    inset 0 0 0 1px rgba(120, 100, 70, 0.12);
}

.rail-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.rail-title {
  font-size: 22px;
  letter-spacing: 0.04em;
}
.rail-search {
  border: none;
  background: transparent;
  color: var(--color-text);
  width: 28px;
  height: 28px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}
.rail-search:hover {
  background: var(--color-bg-deep);
}
.rail-search svg {
  width: 16px;
  height: 16px;
}
.rail-divider {
  height: 1px;
  background: var(--color-line);
  margin: 16px 0 20px;
}

.rail-years {
  position: relative;
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 28px;
  padding-left: 4px;
}
.rail-years::before {
  content: '';
  position: absolute;
  left: 9px;
  top: 8px;
  bottom: 8px;
  border-left: 1px dashed var(--color-line);
}

.year-node {
  position: relative;
  display: flex;
  gap: 16px;
  cursor: pointer;
}
.node-dot {
  width: 11px;
  height: 11px;
  border-radius: 50%;
  background: var(--color-accent);
  flex-shrink: 0;
  z-index: 1;
  margin-top: 8px;
  transition: transform 0.16s ease;
}
.node-dot.active {
  background: transparent;
  border: 2.5px solid var(--color-accent);
  width: 13px;
  height: 13px;
  margin-top: 7px;
}
.year-node:hover .node-dot {
  transform: scale(1.2);
}
.year-body {
  flex: 1;
  min-width: 0;
}
.year-line {
  display: flex;
  align-items: baseline;
  gap: 10px;
}
.node-year {
  font-size: 21px;
  color: var(--color-text-2);
}
.node-year.current {
  font-size: 24px;
  color: var(--color-text);
}
.node-count {
  font-size: 11px;
  color: var(--color-text-2);
  opacity: 0.7;
}
.year-photo {
  margin-top: 10px;
  width: 120px;
  aspect-ratio: 4 / 3;
  background: var(--color-photo-white);
  padding: 5px;
  border-radius: 3px;
  box-shadow: 0 4px 10px rgba(58, 50, 41, 0.16);
  transform: rotate(1.2deg);
  transition: transform 0.16s ease;
}
.year-node:hover .year-photo {
  transform: rotate(0deg) scale(1.03);
}
.year-photo img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
.year-note {
  margin-top: 8px;
  font-size: 12px;
  color: var(--color-text-2);
  opacity: 0.85;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.year-note.link {
  cursor: pointer;
}
.year-note.link:hover {
  color: var(--color-accent);
  opacity: 1;
}
.year-note::before {
  content: '· ';
}
.rail-hint {
  font-size: 12px;
  color: var(--color-text-2);
  opacity: 0.8;
  line-height: 1.8;
  padding-left: 24px;
}

.rail-cats {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding-top: 16px;
  border-top: 1px solid var(--color-line);
  margin-top: 20px;
}
.cat-chip {
  font-size: 12px;
  color: var(--cat-color);
  border: 1px solid var(--cat-color);
  border-radius: 2px;
  padding: 3px 10px;
  cursor: pointer;
  transition: all 0.15s ease;
}
.cat-chip:hover {
  background: var(--cat-color);
  color: var(--color-card);
}

.rail-narrow {
  height: 100%;
  display: flex;
  justify-content: center;
  padding-top: 48px;
  cursor: pointer;
}
.narrow-line {
  width: 0;
  height: 60%;
  border-left: 1px dashed var(--color-line);
}

@media (max-width: 1024px) {
  .index-rail {
    display: none;
  }
}
</style>
