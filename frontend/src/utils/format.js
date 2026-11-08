import DOMPurify from 'dompurify'
import MarkdownIt from 'markdown-it'

const md = new MarkdownIt({
  html: false,
  linkify: true,
  breaks: true,
})

// Markdown 渲染统一入口：markdown-it 渲染 + DOMPurify 清洗
export function renderMarkdown(source) {
  return DOMPurify.sanitize(md.render(source || ''))
}

const WEEKDAYS = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']

// "2026-11-08 16:20:00" -> "2026.11.08 周六"
export function formatDateLabel(value) {
  if (!value) return ''
  const d = new Date(value.replace(' ', 'T'))
  if (Number.isNaN(d.getTime())) return value
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}.${pad(d.getMonth() + 1)}.${pad(d.getDate())} ${WEEKDAYS[d.getDay()]}`
}

// "16:20"
export function formatTime(value) {
  if (!value) return ''
  const d = new Date(value.replace(' ', 'T'))
  if (Number.isNaN(d.getTime())) return ''
  const pad = (n) => String(n).padStart(2, '0')
  return `${pad(d.getHours())}:${pad(d.getMinutes())}`
}

// 本地时间转 "YYYY-MM-DD HH:mm:ss"
export function toDateTimeString(d = new Date()) {
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}
