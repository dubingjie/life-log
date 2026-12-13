<script setup>
// 回收站（案头布景）：碎纸篮里的纸团清单；逻辑与册页版一致，视觉重做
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
  <div class="recycle-page desk-recycle">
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
/* ============ 案头场景：回收纸单 ============ */
.desk-recycle {
  margin: -88px -280px -64px -40px;
  padding: 108px 280px 48px 40px;
  min-height: 100vh;
}
.head {
  display: flex;
  align-items: baseline;
  gap: 24px;
  margin-bottom: 30px;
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
  font-size: 30px;
  color: #4a3f30;
  text-shadow:
    0 1px 0 rgba(255, 250, 235, 0.5),
    0 2px 6px rgba(120, 95, 60, 0.22);
}

/* 分类印章 */
.tabs {
  display: flex;
  gap: 14px;
  margin-bottom: 26px;
}
.tab {
  border: 2px dashed rgba(122, 107, 92, 0.55);
  background: transparent;
  color: var(--color-text-2);
  padding: 7px 22px;
  font-size: 14px;
  font-family: var(--font-body);
  letter-spacing: 0.1em;
  border-radius: 4px;
  transition: all 0.16s ease;
}
.tab.active {
  border: 2px solid #a65c41;
  color: #a65c41;
  background: rgba(244, 238, 225, 0.55);
  box-shadow:
    2px 3px 6px rgba(30, 15, 8, 0.18),
    inset 0 0 0 1px rgba(166, 92, 65, 0.3);
}

/* 纸单列表 */
.list {
  max-width: 860px;
  background: url(/textures/card-paper.jpg) center / cover;
  border-radius: 5px;
  padding: 10px 28px;
  transform: rotate(-0.2deg);
  box-shadow:
    8px 12px 24px rgba(12, 8, 4, 0.35),
    inset 0 0 0 1px rgba(120, 100, 70, 0.12);
}
.row {
  display: flex;
  align-items: center;
  gap: 18px;
  padding: 15px 6px;
  border-bottom: 1px dashed rgba(122, 107, 92, 0.45);
}
.row:last-child {
  border-bottom: none;
}
.row-title {
  flex: 1;
  font-size: 15px;
  color: var(--color-text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.row-date {
  font-size: 12px;
  color: var(--color-text-2);
  flex-shrink: 0;
}
.row-days {
  font-size: 12px;
  color: #a65c41;
  flex-shrink: 0;
}
.row-actions {
  display: flex;
  gap: 10px;
  flex-shrink: 0;
}
.btn-restore {
  border: 1.5px solid #6b7a4d;
  background: rgba(253, 250, 243, 0.6);
  color: #6b7a4d;
  font-size: 12px;
  padding: 4px 14px;
  border-radius: 3px;
}
.btn-restore:hover {
  background: rgba(107, 122, 77, 0.12);
}
.btn-delete {
  border: 1.5px solid rgba(166, 92, 65, 0.7);
  background: transparent;
  color: #a65c41;
  font-size: 12px;
  padding: 4px 14px;
  border-radius: 3px;
}
.btn-delete:hover {
  background: rgba(166, 92, 65, 0.1);
}

.empty-state {
  text-align: center;
  padding: 96px 0;
  color: var(--color-text-2);
}
.empty-icon {
  font-size: 52px;
  margin-bottom: 16px;
  opacity: 0.6;
}

/* 二次确认 */
.confirm-mask {
  position: fixed;
  inset: 0;
  background: rgba(30, 22, 14, 0.45);
  z-index: 200;
  display: flex;
  align-items: center;
  justify-content: center;
}
.confirm-box {
  width: 380px;
  background: url(/textures/card-paper.jpg) center / cover;
  border-radius: 6px;
  padding: 30px 28px 26px;
  transform: rotate(-0.5deg);
  box-shadow:
    12px 18px 36px rgba(12, 8, 4, 0.45),
    inset 0 0 0 1px rgba(120, 100, 70, 0.12);
}
.confirm-title {
  font-size: 19px;
  margin-bottom: 10px;
  color: #4a3f30;
}
.confirm-desc {
  font-size: 13px;
  color: var(--color-text-2);
  margin-bottom: 24px;
  line-height: 1.8;
}
.confirm-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}
.btn-cancel {
  border: 1.5px solid rgba(122, 107, 92, 0.6);
  background: rgba(253, 250, 243, 0.6);
  color: var(--color-text-2);
  padding: 9px 20px;
  font-size: 14px;
  border-radius: 4px;
}
.btn-confirm {
  border: none;
  background: #a65c41;
  color: #fdf6e6;
  padding: 9px 20px;
  font-size: 14px;
  border-radius: 4px;
  font-family: var(--font-serif);
  box-shadow:
    3px 5px 10px rgba(30, 15, 8, 0.35),
    inset 0 1px 0 rgba(255, 220, 190, 0.3);
}

.toast {
  position: fixed;
  top: 80px;
  left: 50%;
  transform: translateX(-50%);
  background: #4a3f30;
  color: #f2ede4;
  font-size: 13px;
  padding: 8px 24px;
  border-radius: 16px;
  z-index: 300;
  box-shadow: 4px 6px 14px rgba(12, 8, 4, 0.4);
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
  .desk-recycle {
    margin: -88px -64px -64px -40px;
    padding: 108px 64px 48px 40px;
  }
}
@media (max-width: 1024px) {
  .desk-recycle {
    margin: -88px -20px -64px;
    padding: 108px 20px 48px;
  }
}
</style>
