import request from './request'

// 记录
export const recordApi = {
  list: (params) => request.get('/records', { params }),
  drafts: () => request.get('/records/drafts'),
  detail: (id) => request.get(`/records/${id}`),
  create: (data) => request.post('/records', data),
  update: (id, data) => request.put(`/records/${id}`, data),
  remove: (id) => request.delete(`/records/${id}`),
  autosave: (data) => request.post('/records/autosave', data),
}

// 图片
export const photoApi = {
  upload: (file, recordId) => {
    const form = new FormData()
    form.append('file', file)
    if (recordId) form.append('record_id', recordId)
    return request.post('/photos', form)
  },
  list: (params) => request.get('/photos', { params }),
  detail: (id) => request.get(`/photos/${id}`),
  patch: (id, data) => request.patch(`/photos/${id}`, data),
  uploadRendered: (id, blob) => {
    const form = new FormData()
    form.append('file', blob, `rendered-${Date.now()}.jpg`)
    return request.post(`/photos/${id}/rendered`, form)
  },
  remove: (id) => request.delete(`/photos/${id}`),
}

// 分类与标签
export const metaApi = {
  categories: () => request.get('/categories'),
  tags: () => request.get('/tags'),
  tagCloud: (limit = 50) => request.get('/tags/cloud', { params: { limit } }),
}

// 工作台统计
export const dashboardApi = {
  summary: () => request.get('/dashboard/summary'),
  density: (year) => request.get('/dashboard/density', { params: { year } }),
  years: () => request.get('/dashboard/years'),
}

// 美化模板
export const templateApi = {
  list: () => request.get('/templates'),
  create: (data) => request.post('/templates', data),
  update: (id, data) => request.put(`/templates/${id}`, data),
  remove: (id) => request.delete(`/templates/${id}`),
}

// 作品集
export const workApi = {
  list: (params) => request.get('/works', { params }),
  detail: (id) => request.get(`/works/${id}`),
  create: (data) => request.post('/works', data),
  update: (id, data) => request.put(`/works/${id}`, data),
  remove: (id) => request.delete(`/works/${id}`),
  sort: (items) => request.patch('/works/sort', { items }),
}

// 收藏馆与摘抄
export const mediaApi = {
  list: (params) => request.get('/media', { params }),
  create: (data) => request.post('/media', data),
  update: (id, data) => request.put(`/media/${id}`, data),
  remove: (id) => request.delete(`/media/${id}`),
}
export const quoteApi = {
  list: (params) => request.get('/quotes', { params }),
  create: (data) => request.post('/quotes', data),
  remove: (id) => request.delete(`/quotes/${id}`),
}

// 目标与成长
export const goalApi = {
  wishes: (status) => request.get('/wishes', { params: { status } }),
  createWish: (data) => request.post('/wishes', data),
  updateWish: (id, data) => request.put(`/wishes/${id}`, data),
  removeWish: (id) => request.delete(`/wishes/${id}`),
  achievements: () => request.get('/achievements'),
  createAchievement: (data) => request.post('/achievements', data),
  updateAchievement: (id, data) => request.put(`/achievements/${id}`, data),
  removeAchievement: (id) => request.delete(`/achievements/${id}`),
  checkEmotion: (data) => request.post('/emotions', data),
  emotions: (params) => request.get('/emotions', { params }),
  emotionSummary: (year) => request.get('/emotions/summary', { params: { year } }),
}

// 搜索
export const searchApi = {
  search: (params) => request.get('/search', { params }),
}

// 回收站
export const recycleApi = {
  list: (params) => request.get('/recycle', { params }),
  restore: (id, type) => request.post(`/recycle/${id}/restore`, null, { params: { type } }),
  hardDelete: (id, type) => request.delete(`/recycle/${id}`, { params: { type } }),
}

// 设置与备份
export const settingsApi = {
  get: () => request.get('/settings'),
  update: (data) => request.put('/settings', data),
  exportJsonUrl: '/api/settings/export',
  exportMarkdownUrl: '/api/settings/export/markdown',
  importBackup: (file, mode = 'merge') => {
    const form = new FormData()
    form.append('file', file)
    form.append('mode', mode)
    return request.post('/settings/import', form)
  },
}
