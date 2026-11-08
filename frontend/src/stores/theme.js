import { defineStore } from 'pinia'

const THEMES = ['archive', 'cream', 'minimal', 'geometric']
const MODES = ['light', 'dark', 'auto']

function resolveMode(mode) {
  if (mode !== 'auto') return mode
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

export const useThemeStore = defineStore('theme', {
  state: () => ({
    theme: localStorage.getItem('theme') || 'archive',
    mode: localStorage.getItem('dark_mode') || 'auto',
  }),
  actions: {
    apply() {
      const theme = THEMES.includes(this.theme) ? this.theme : 'archive'
      const mode = MODES.includes(this.mode) ? this.mode : 'auto'
      document.documentElement.dataset.theme = theme
      document.documentElement.dataset.mode = resolveMode(mode)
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
    init() {
      this.apply()
      window
        .matchMedia('(prefers-color-scheme: dark)')
        .addEventListener('change', () => this.mode === 'auto' && this.apply())
    },
  },
})
