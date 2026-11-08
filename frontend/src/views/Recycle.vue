<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { recycleApi } from '../api'

const router = useRouter()

const TABS = [
  { key: 'record', label: '记录' },
  { key: 'photo', label: '照片' },
]
const activeTab = ref('record')
const items = ref([])
const total = ref(0)
const confirming = ref(null)
const toast = ref('')

let toastTimer = null
function showToast(text) {
  toast.value = text
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => (toast.value = ''), 2000)
}

async function load() {
  const data = await recycleApi.list({ type: activeTab.value, page_size: 50 })
  items.value = data.list
  total.value = data.total
}

onMounted(load)

function switchTab(key) {
  activeTab.value = key
  load()
}

async function restore(item) {
  await recycleApi.restore(item.id, activeTab.value)
  showToast('已恢复')
  load()
}

async function hardDelete() {
  await recycleApi.hardDelete(confirming.value.id, activeTab.value)
  confirming.value = null
  showToast('已彻底删除')
  load()
}
</script>

<template>
  <div class="recycle-page">
    <div class="head">
      <span class="back" @click="router.push('/settings')">← 返回设置</span>
      <h1 class="page-title serif">回收站</h1>
    </div>

    <div class="tabs">
      <button
        v-for="t in TABS"
        :key="t.key"
        class="tab"
        :class="{ active: activeTab === t.key }"
        @click="switchTab(t.key)"
      >
        {{ t.label }}
      </button>
    </div>

    <div v-if="items.length" class="list">
      <div v-for="item in items" :key="item.id" class="row">
        <span class="row-title">{{ item.title }}</span>
        <span class="row-date mono">删于 {{ item.deleted_at.slice(0, 16) }}</span>
        <span class="row-days">{{ item.days_left }} 天后清除</span>
        <span class="row-actions">
          <button class="btn-restore" @click="restore(item)">恢复</button>
          <button class="btn-delete" @click="confirming = item">彻底删除</button>
        </span>
      </div>
    </div>

    <div v-else class="empty-state">
      <div class="empty-icon">🗑</div>
      <p>回收站是空的，挺好。</p>
    </div>

    <!-- 二次确认 -->
    <transition name="fade">
      <div v-if="confirming" class="confirm-mask" @click.self="confirming = null">
        <div class="confirm-box">
          <p class="confirm-title serif">彻底删除「{{ confirming.title }}」？</p>
          <p class="confirm-desc">这次删了就真的找不回来了，回收站也救不了。</p>
          <div class="confirm-actions">
            <button class="btn-cancel" @click="confirming = null">再想想</button>
            <button class="btn-confirm" @click="hardDelete">确认彻底删除</button>
          </div>
        </div>
      </div>
    </transition>

    <transition name="fade">
      <div v-if="toast" class="toast">{{ toast }}</div>
    </transition>
  </div>
</template>

<style scoped>
.head {
  display: flex;
  align-items: baseline;
  gap: 24px;
  margin-bottom: 32px;
}
.back {
  color: var(--color-text-2);
  cursor: pointer;
  font-size: 14px;
}
.back:hover {
  color: var(--color-text);
}
.page-title {
  font-size: 32px;
}

.tabs {
  display: flex;
  gap: 8px;
  margin-bottom: 24px;
}
.tab {
  border: 1px solid var(--color-line);
  background: transparent;
  color: var(--color-text-2);
  padding: 6px 20px;
  font-size: 14px;
  border-radius: 2px;
  font-family: var(--font-body);
}
.tab.active {
  background: var(--color-accent);
  border-color: var(--color-accent);
  color: var(--color-photo-white);
}

.row {
  display: flex;
  align-items: center;
  gap: 20px;
  padding: 16px 8px;
  border-bottom: 1px dashed var(--color-line);
}
.row-title {
  flex: 1;
  font-size: 15px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.row-date {
  font-size: 12px;
  color: var(--color-text-2);
}
.row-days {
  font-size: 12px;
  color: var(--cat-growth);
}
.row-actions {
  display: flex;
  gap: 12px;
}
.btn-restore {
  border: 1px solid var(--cat-life);
  background: transparent;
  color: var(--cat-life);
  padding: 6px 16px;
  font-size: 13px;
  border-radius: 8px;
}
.btn-restore:hover {
  background: var(--cat-life);
  color: #fffdf8;
}
.btn-delete {
  border: 1px solid var(--color-line);
  background: transparent;
  color: var(--color-text-2);
  padding: 6px 16px;
  font-size: 13px;
  border-radius: 8px;
}
.btn-delete:hover {
  border-color: var(--color-accent);
  color: var(--color-accent);
}

.empty-state {
  text-align: center;
  padding: 96px 0;
  color: var(--color-text-2);
}
.empty-icon {
  font-size: 48px;
  margin-bottom: 16px;
  opacity: 0.5;
}

.confirm-mask {
  position: fixed;
  inset: 0;
  background: var(--color-mask);
  z-index: 200;
  display: flex;
  align-items: flex-end;
  justify-content: center;
}
.confirm-box {
  width: 440px;
  background: var(--color-card);
  border: 1px solid var(--color-line);
  border-radius: var(--radius-card) var(--radius-card) 0 0;
  padding: 28px;
}
.confirm-title {
  font-size: 20px;
  margin-bottom: 12px;
}
.confirm-desc {
  font-size: 13px;
  color: var(--color-text-2);
  margin-bottom: 24px;
}
.confirm-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}
.btn-cancel {
  border: 1px solid var(--color-text-2);
  background: transparent;
  color: var(--color-text-2);
  padding: 10px 20px;
  border-radius: 8px;
  font-size: 14px;
}
.btn-confirm {
  border: none;
  background: var(--color-accent);
  color: var(--color-photo-white);
  padding: 10px 24px;
  border-radius: 8px;
  font-size: 14px;
}

.toast {
  position: fixed;
  top: 80px;
  left: 50%;
  transform: translateX(-50%);
  background: var(--color-text);
  color: var(--color-bg);
  font-size: 13px;
  padding: 8px 24px;
  border-radius: 16px;
  z-index: 300;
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
