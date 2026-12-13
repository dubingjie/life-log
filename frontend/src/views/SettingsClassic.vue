<script setup>
import { onMounted, ref } from 'vue'

import { metaApi, settingsApi } from '../api'
import { useThemeStore } from '../stores/theme'
import { useUserStore } from '../stores/user'

const themeStore = useThemeStore()
const userStore = useUserStore()

const MENU = [
  { key: 'appearance', label: '外观与主题' },
  { key: 'record', label: '记录偏好' },
  { key: 'remind', label: '提醒' },
  { key: 'backup', label: '数据与备份' },
  { key: 'about', label: '关于' },
]
const activeMenu = ref('appearance')

const THEMES = [
  { key: 'archive', label: '复古档案', desc: '纸感旧档案，默认主题' },
  { key: 'cream', label: '奶油手账', desc: '更暖更甜的奶油色' },
  { key: 'minimal', label: '极简留白', desc: '克制、安静、大留白' },
  { key: 'geometric', label: '几何清爽', desc: '雾蓝几何，清爽理性' },
]
const MODES = [
  { key: 'light', label: '浅色' },
  { key: 'dark', label: '夜读' },
  { key: 'auto', label: '跟随系统' },
]
const HOME_STYLES = [
  { key: 'desk', label: '案头', desc: '木桌与档案柜的拟物场景 · 整套界面' },
  { key: 'classic', label: '册页', desc: '像翻开的一页档案册 · 平面卡片整套界面' },
]

const settings = ref(null)
const categories = ref([])
const toast = ref('')
let toastTimer = null

function showToast(text = '已保存') {
  toast.value = text
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => (toast.value = ''), 2000)
}

async function update(payload) {
  settings.value = await settingsApi.update(payload)
  if (payload.nickname !== undefined || payload.signature !== undefined) {
    await userStore.fetchMe()
  }
  showToast()
}

async function changeTheme(key) {
  themeStore.setTheme(key)
  await update({ theme: key })
}

async function changeMode(key) {
  themeStore.setMode(key)
  await update({ dark_mode: key })
}

// 备份
const importing = ref(false)
const importResult = ref('')

function download(url) {
  // 带 Cookie 的同源下载，直接开新窗口即可
  window.open(url, '_blank')
  showToast('备份已开始下载')
}

async function doImport(e) {
  const file = e.target.files[0]
  if (!file) return
  e.target.value = ''
  importing.value = true
  importResult.value = ''
  try {
    const res = await settingsApi.importBackup(file, 'merge')
    const total = Object.values(res.imported).reduce((a, b) => a + b, 0)
    importResult.value = `导入完成：新增 ${total} 条，跳过已存在 ${res.skipped} 条。`
    showToast('导入完成')
  } catch (err) {
    importResult.value = err?.message || '导入失败'
  } finally {
    importing.value = false
  }
}

// 修改密码
const newPassword = ref('')
async function changePassword() {
  if (newPassword.value.length < 6) return
  await update({ password: newPassword.value })
  newPassword.value = ''
  showToast('密码已更新')
}

onMounted(async () => {
  settings.value = await settingsApi.get()
  const cats = await metaApi.categories()
  categories.value = cats.list
})
</script>

<template>
  <div v-if="settings" class="settings-page">
    <!-- A 左侧菜单 -->
    <aside class="settings-menu">
      <button
        v-for="m in MENU"
        :key="m.key"
        class="menu-item"
        :class="{ active: activeMenu === m.key }"
        @click="activeMenu = m.key"
      >
        {{ m.label }}
      </button>
    </aside>

    <!-- B 内容区 -->
    <section class="settings-content">
      <!-- 外观与主题 -->
      <template v-if="activeMenu === 'appearance'">
        <h2 class="section-title serif">主题</h2>
        <h3 class="group-title">布景</h3>
        <div class="home-style-grid">
          <div
            v-for="h in HOME_STYLES"
            :key="h.key"
            class="theme-card"
            :class="{ active: themeStore.homeStyle === h.key }"
            @click="themeStore.setHomeStyle(h.key); showToast()"
          >
            <div class="theme-preview" :class="`home-preview-${h.key}`">
              <template v-if="h.key === 'desk'">
                <div class="hp-desk-bar" />
                <div class="hp-desk-body">
                  <div class="hp-desk-cabinet" />
                  <div class="hp-desk-cards">
                    <i /><i /><i />
                  </div>
                </div>
              </template>
              <template v-else>
                <div class="hp-cls-body">
                  <div class="hp-cls-side" />
                  <div class="hp-cls-main">
                    <div class="hp-cls-title" />
                    <div class="hp-cls-window">
                      <i /><i /><i /><i />
                    </div>
                  </div>
                </div>
              </template>
              <span v-if="themeStore.homeStyle === h.key" class="in-use">在用</span>
            </div>
            <p class="theme-name">{{ h.label }}</p>
            <p class="theme-desc">{{ h.desc }}</p>
          </div>
        </div>

        <h3 class="group-title">纯色</h3>
        <div class="theme-grid" :class="{ 'group-disabled': themeStore.homeStyle === 'desk' }">
          <div
            v-for="t in THEMES"
            :key="t.key"
            class="theme-card"
            :class="[`preview-${t.key}`, { active: themeStore.theme === t.key }]"
            @click="changeTheme(t.key)"
          >
            <div class="theme-preview">
              <div class="pv-bar" />
              <div class="pv-body">
                <div class="pv-card" />
                <div class="pv-card small" />
              </div>
              <span v-if="themeStore.theme === t.key" class="in-use">在用</span>
            </div>
            <p class="theme-name">{{ t.label }}</p>
            <p class="theme-desc">{{ t.desc }}</p>
          </div>
        </div>
        <p v-if="themeStore.homeStyle === 'desk'" class="group-hint">
          案头自带配色，纯色仅在册页布景下可用。
        </p>

        <h2 class="section-title serif">明暗</h2>
        <div class="mode-row" :class="{ 'group-disabled': themeStore.homeStyle === 'desk' }">
          <button
            v-for="m in MODES"
            :key="m.key"
            class="mode-chip"
            :class="{ active: themeStore.mode === m.key }"
            @click="changeMode(m.key)"
          >
            {{ m.label }}
          </button>
        </div>
        <p v-if="themeStore.homeStyle === 'desk'" class="group-hint">
          案头是固定的白天桌面，明暗仅在册页布景下可用。
        </p>

        <h2 class="section-title serif">编辑器字号</h2>
        <div class="mode-row">
          <button
            v-for="s in [['small', '小'], ['normal', '标准'], ['large', '大']]"
            :key="s[0]"
            class="mode-chip"
            :class="{ active: settings.font_size === s[0] }"
            @click="update({ font_size: s[0] })"
          >
            {{ s[1] }}
          </button>
        </div>
      </template>

      <!-- 记录偏好 -->
      <template v-else-if="activeMenu === 'record'">
        <h2 class="section-title serif">记录偏好</h2>
        <label class="setting-row">
          <span>写记录默认分类</span>
          <select
            class="select"
            :value="settings.default_category_id ?? ''"
            @change="update({ default_category_id: $event.target.value ? Number($event.target.value) : null })"
          >
            <option value="">不固定</option>
            <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option>
          </select>
        </label>
        <label class="setting-row">
          <span>看完 / 读完自动在时间线留一条记录</span>
          <input
            type="checkbox"
            :checked="settings.auto_media_record"
            @change="update({ auto_media_record: $event.target.checked })"
          />
        </label>
      </template>

      <!-- 提醒 -->
      <template v-else-if="activeMenu === 'remind'">
        <h2 class="section-title serif">提醒</h2>
        <label class="setting-row">
          <span>连续未记录提醒</span>
          <input
            type="checkbox"
            :checked="settings.remind_enabled"
            @change="update({ remind_enabled: $event.target.checked })"
          />
        </label>
        <label v-if="settings.remind_enabled" class="setting-row">
          <span>连续多少天未记录提醒</span>
          <input
            type="number"
            class="number-input mono"
            min="1"
            max="30"
            :value="settings.remind_days"
            @change="update({ remind_days: Number($event.target.value) })"
          />
        </label>
        <p class="hint">V1.0 的提醒会在你打开网站时温和地出现，不会发邮件或推送。</p>
      </template>

      <!-- 数据与备份 -->
      <template v-else-if="activeMenu === 'backup'">
        <h2 class="section-title serif">数据与备份</h2>
        <div class="backup-row">
          <div>
            <p class="backup-title">导出全部（JSON）</p>
            <p class="backup-desc">全部数据的结构化备份，可用于导入恢复。</p>
          </div>
          <button class="btn-secondary" @click="download(settingsApi.exportJsonUrl)">导出 JSON</button>
        </div>
        <div class="backup-row">
          <div>
            <p class="backup-title">导出为 Markdown</p>
            <p class="backup-desc">人类可读的 zip 包：记录、作品、收藏 + 原图。</p>
          </div>
          <button class="btn-secondary" @click="download(settingsApi.exportMarkdownUrl)">导出 Markdown</button>
        </div>
        <div class="backup-row">
          <div>
            <p class="backup-title">导入恢复</p>
            <p class="backup-desc">上传 JSON 备份，按 id 合并，已存在的会跳过。</p>
            <p v-if="importResult" class="import-result">{{ importResult }}</p>
          </div>
          <label class="btn-secondary upload-label">
            {{ importing ? '正在导入…' : '选择备份文件' }}
            <input type="file" accept=".json" hidden :disabled="importing" @change="doImport" />
          </label>
        </div>
      </template>

      <!-- 关于 -->
      <template v-else>
        <h2 class="section-title serif">关于</h2>
        <label class="setting-row">
          <span>昵称</span>
          <input
            class="text-input"
            :value="settings.nickname"
            maxlength="50"
            @change="update({ nickname: $event.target.value })"
          />
        </label>
        <label class="setting-row">
          <span>站点寄语</span>
          <input
            class="text-input"
            :value="settings.signature"
            maxlength="200"
            @change="update({ signature: $event.target.value })"
          />
        </label>
        <label class="setting-row">
          <span>修改密码（至少 6 位）</span>
          <span class="password-row">
            <input v-model="newPassword" type="password" class="text-input" placeholder="新密码" />
            <button class="btn-secondary" :disabled="newPassword.length < 6" @click="changePassword">
              更新密码
            </button>
          </span>
        </label>
        <div class="about-version">
          <p class="backup-title">廿一札记 · V1.0</p>
          <p class="backup-desc">写给自己的档案。数据只属于你。</p>
        </div>
      </template>
    </section>

    <!-- 已保存提示 -->
    <transition name="fade">
      <div v-if="toast" class="toast">{{ toast }}</div>
    </transition>
  </div>
</template>

<style scoped>
.settings-page {
  display: grid;
  grid-template-columns: 200px minmax(0, 720px);
  gap: 64px;
  align-items: start;
}

.settings-menu {
  position: sticky;
  top: 88px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.menu-item {
  position: relative;
  border: none;
  background: transparent;
  text-align: left;
  padding: 10px 16px;
  font-size: 15px;
  font-family: var(--font-body);
  color: var(--color-text-2);
  border-radius: 0 8px 8px 0;
  transition: color 0.16s ease;
}
.menu-item.active {
  color: var(--color-text);
}
.menu-item.active::before {
  content: '';
  position: absolute;
  left: 0;
  top: 10px;
  bottom: 10px;
  width: 2px;
  background: var(--color-accent);
}

.section-title {
  font-size: 24px;
  margin: 32px 0 24px;
}
.section-title:first-child {
  margin-top: 0;
}
.group-title {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 14px;
  font-weight: 400;
  letter-spacing: 0.2em;
  color: var(--color-text-2);
  margin: 28px 0 16px;
}
.group-title::after {
  content: '';
  flex: 1;
  border-top: 1px dashed var(--color-line);
}

/* 主题卡 */
.theme-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20px;
}
.theme-card {
  cursor: pointer;
}
.theme-preview {
  position: relative;
  height: 140px;
  border: 1px solid var(--color-line);
  border-radius: 8px;
  overflow: hidden;
  transition: border-color 0.16s ease, transform 0.16s ease;
}
.theme-card:hover .theme-preview {
  transform: translateY(-2px);
}
.theme-card.active .theme-preview {
  border-color: var(--color-accent);
}
.pv-bar {
  height: 18px;
}
.pv-body {
  display: flex;
  gap: 10px;
  padding: 14px;
  height: calc(100% - 18px);
}
.pv-card {
  flex: 2;
  border-radius: 4px;
}
.pv-card.small {
  flex: 1;
}
.preview-archive .pv-bar { background: #e8e1d5; }
.preview-archive .pv-body { background: #f2ede4; }
.preview-archive .pv-card { background: #fbf7ee; border: 1px solid #d6cdbf; }
.preview-cream .pv-bar { background: #f7f0e1; }
.preview-cream .pv-body { background: #fffdf7; }
.preview-cream .pv-card { background: #fffaf0; border: 1px solid #eadfc9; }
.preview-minimal .pv-bar { background: #f0efeb; }
.preview-minimal .pv-body { background: #fafaf8; }
.preview-minimal .pv-card { background: #ffffff; border: 1px solid #e3e1da; }
.preview-geometric .pv-bar { background: #e2eaee; }
.preview-geometric .pv-body { background: #eef2f4; }
.preview-geometric .pv-card { background: #f8fafb; border: 1px solid #d3dde2; }
.in-use {
  position: absolute;
  top: 8px;
  right: 8px;
  border: 1.5px solid #a65c41;
  color: #a65c41;
  font-size: 11px;
  padding: 2px 8px;
  transform: rotate(-6deg);
  background: rgba(255, 253, 248, 0.9);
  letter-spacing: 0.1em;
}
.theme-name {
  font-size: 15px;
  margin-top: 12px;
}
.theme-desc {
  font-size: 12px;
  color: var(--color-text-2);
  margin-top: 4px;
}

/* 首页风格预览卡 */
.home-style-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 20px;
  max-width: 460px;
}
.home-preview-desk,
.home-preview-classic {
  background: #efe9dc;
}
.hp-desk-bar {
  height: 14px;
  background: #7a7e61;
}
.hp-desk-body {
  display: flex;
  gap: 8px;
  padding: 10px;
  height: calc(100% - 14px);
  background: linear-gradient(rgba(243, 238, 226, 0.5), rgba(243, 238, 226, 0.5)), #ddcfae;
}
.hp-desk-cabinet {
  width: 30px;
  border-radius: 4px;
  background: #6d7156;
  box-shadow: 2px 3px 5px rgba(60, 50, 35, 0.35);
}
.hp-desk-cards {
  flex: 1;
  display: flex;
  align-items: center;
}
.hp-desk-cards i {
  width: 34px;
  height: 52px;
  margin-right: -6px;
  border-radius: 3px;
  background: #f8f3e6;
  border: 1px solid #d6cdbf;
  box-shadow: 3px 4px 6px rgba(60, 50, 35, 0.3);
}
.hp-desk-cards i:nth-child(2) {
  transform: rotate(2deg);
}
.hp-desk-cards i:nth-child(3) {
  transform: rotate(-2deg);
}
.hp-cls-body {
  display: flex;
  gap: 10px;
  padding: 12px;
  height: 100%;
}
.hp-cls-side {
  width: 34px;
  border-radius: 5px;
  background: #7a7e61;
}
.hp-cls-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.hp-cls-title {
  width: 60%;
  height: 12px;
  border-radius: 2px;
  background: #b8ad97;
}
.hp-cls-window {
  flex: 1;
  display: flex;
  gap: 5px;
  align-items: center;
  padding: 6px;
  border-radius: 5px;
  background: #fbf7ee;
  border: 1px solid #d6cdbf;
}
.hp-cls-window i {
  flex: 1;
  height: 70%;
  border-radius: 3px;
  background: #e5ddcb;
  border: 1px solid #d6cdbf;
}

.mode-row {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
}

/* 案头布景下：纯色/明暗不可用 */
.group-disabled {
  opacity: 0.45;
  pointer-events: none;
  filter: saturate(0.6);
}
.group-hint {
  font-size: 13px;
  color: var(--color-text-2);
  margin: 4px 0 8px;
}
.mode-chip {
  border: 1px solid var(--color-line);
  background: transparent;
  color: var(--color-text-2);
  padding: 8px 24px;
  font-size: 14px;
  border-radius: 2px;
  font-family: var(--font-body);
}
.mode-chip.active {
  background: var(--color-accent);
  border-color: var(--color-accent);
  color: var(--color-photo-white);
}

/* 通用设置行 */
.setting-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 32px;
  padding: 20px 0;
  border-bottom: 1px dashed var(--color-line);
  font-size: 15px;
}
.select {
  border: 1px solid var(--color-line);
  background: transparent;
  color: var(--color-text);
  padding: 8px 12px;
  font-family: var(--font-body);
  border-radius: 2px;
  outline: none;
}
.text-input {
  width: 320px;
  border: none;
  border-bottom: 1px solid var(--color-line);
  background: transparent;
  padding: 8px 2px;
  font-size: 15px;
  color: var(--color-text);
  outline: none;
  font-family: var(--font-body);
  text-align: right;
}
.text-input:focus {
  border-bottom-color: var(--color-accent);
}
.number-input {
  width: 80px;
  border: none;
  border-bottom: 1px solid var(--color-line);
  background: transparent;
  padding: 8px 2px;
  font-size: 15px;
  color: var(--color-text);
  outline: none;
  text-align: center;
}
.password-row {
  display: flex;
  gap: 12px;
  align-items: center;
}
.hint {
  font-size: 13px;
  color: var(--color-text-2);
  padding-top: 16px;
}

/* 备份 */
.backup-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 32px;
  padding: 20px 0;
  border-bottom: 1px dashed var(--color-line);
}
.backup-title {
  font-size: 15px;
  margin-bottom: 6px;
}
.backup-desc {
  font-size: 13px;
  color: var(--color-text-2);
}
.import-result {
  font-size: 12px;
  color: var(--cat-life);
  margin-top: 8px;
}
.btn-secondary {
  border: 1px solid var(--color-text-2);
  border-radius: 8px;
  background: transparent;
  color: var(--color-text);
  padding: 10px 24px;
  font-size: 14px;
  flex-shrink: 0;
  cursor: pointer;
}
.btn-secondary:hover {
  background: var(--color-bg-deep);
}
.btn-secondary:disabled {
  opacity: 0.5;
}
.upload-label {
  display: inline-block;
}
.about-version {
  padding-top: 32px;
}

/* 提示条 */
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

@media (max-width: 1024px) {
  .settings-page {
    grid-template-columns: minmax(0, 1fr);
    gap: 24px;
  }
  .settings-menu {
    position: static;
    flex-direction: row;
    overflow-x: auto;
    gap: 4px;
    padding-bottom: 6px;
  }
  .menu-item {
    flex-shrink: 0;
  }
  .theme-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 14px;
  }
}

@media (max-width: 480px) {
  .theme-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
