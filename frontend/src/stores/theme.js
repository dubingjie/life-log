import { defineStore } from 'pinia'

const THEMES = ['archive', 'cream', 'minimal', 'geometric']
const MODES = ['light', 'dark', 'auto']
const HOME_STYLES = ['desk', 'classic']

function resolveMode(mode) {
  if (mode !== 'auto') return mode
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

export const useThemeStore = defineStore('theme', {
  state: () => ({
    theme: localStorage.getItem('theme') || 'archive',
    mode: localStorage.getItem('dark_mode') || 'auto',
    homeStyle: localStorage.getItem('home_style') || 'desk',
  }),
  actions: {
    apply() {
      const theme = THEMES.includes(this.theme) ? this.theme : 'archive'
      const mode = MODES.includes(this.mode) ? this.mode : 'auto'
      document.documentElement.dataset.theme = theme
      document.documentElement.dataset.mode = resolveMode(mode)
      // 布景（整套界面设计）：desk = 案头场景（当前全套界面），classic = 册页版
      // 全局 data-ui 供各页面按布景区分样式，册页版配套页面后续改造时以 [data-ui='desk'] 保留现设计
      document.documentElement.dataset.ui = HOME_STYLES.includes(this.homeStyle)
        ? this.homeStyle
        : 'desk'
    },
    setTheme(theme) {
      this.theme = theme
      localStorage.setItem('theme', theme)
      this.apply()
    },
    setMode(mode) {
      this.mode = mode
      localStorage.setItem('dark_mode', mode)
      this.apply()
    },
    setHomeStyle(style) {
      this.homeStyle = HOME_STYLES.includes(style) ? style : 'desk'
      localStorage.setItem('home_style', this.homeStyle)
      this.apply()
    },
    init() {
      this.apply()
      window
        .matchMedia('(prefers-color-scheme: dark)')
        .addEventListener('change', () => this.mode === 'auto' && this.apply())
    },
  },
})
