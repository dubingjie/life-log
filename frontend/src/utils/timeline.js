// 时间线轨道布局计算（纯函数，不依赖 DOM）
// 日粒度卡片 220px，月 140px，年 90px；间距 40；跨年插入齿孔分隔条

export const GAP = 40
export const SEP_W = 160

export const GRAIN_CONFIG = {
  day: { width: 220, height: 300 },
  month: { width: 140, height: 190 },
  year: { width: 90, height: 120 },
}

// 把记录（时间倒序）按粒度分组
// day → 每条记录一格；month → 每天一格；year → 每月一格
export function groupRecords(records, granularity) {
  if (granularity === 'day') {
    return records.map((r) => ({
      width: GRAIN_CONFIG.day.width,
      date: r.created_at.slice(0, 10),
      label: r.created_at.slice(5, 10).replace('-', '.'),
      records: [r],
      cover: r.cover,
      title: r.title || r.excerpt,
      category: r.category,
      count: 1,
    }))
  }
  const keyLen = granularity === 'month' ? 10 : 7
  const groups = []
  let current = null
  for (const r of records) {
    const key = r.created_at.slice(0, keyLen)
    if (!current || current.key !== key) {
      current = {
        key,
        width: GRAIN_CONFIG[granularity].width,
        date: r.created_at.slice(0, 10),
        label: granularity === 'month' ? r.created_at.slice(8, 10) + '日' : r.created_at.slice(5, 7) + '月',
        records: [],
        cover: null,
        title: '',
        count: 0,
      }
      groups.push(current)
    }
    current.records.push(r)
    current.count += 1
    if (!current.cover && r.cover) current.cover = r.cover
    if (!current.title && (r.title || r.excerpt)) current.title = r.title || r.excerpt
  }
  return groups
}

// 把分组铺成轨道节点，返回 { nodes, totalWidth }
export function buildTrack(groups) {
  const nodes = []
  let x = 0
  let prevYear = null
  for (const group of groups) {
    const year = group.date.slice(0, 4)
    if (prevYear !== null && year !== prevYear) {
      nodes.push({ x, w: SEP_W, type: 'sep', yearLabel: year })
      x += SEP_W + GAP
    }
    nodes.push({ x, w: group.width, type: 'card', group })
    x += group.width + GAP
    prevYear = year
  }
  return { nodes, totalWidth: Math.max(x - GAP, 0) }
}

// 视口 ±screens 屏内需要渲染的节点下标
export function visibleRange(nodes, offset, viewportW, screens = 3) {
  const from = Math.max(offset - screens * viewportW, 0)
  const to = offset + (screens + 1) * viewportW
  let start = 0
  let end = nodes.length - 1
  while (start < nodes.length && nodes[start].x + nodes[start].w < from) start += 1
  while (end > start && nodes[end].x > to) end -= 1
  return [start, end]
}

// 边界阻尼：超出时按 1/3 阻力拉伸
export function rubberBand(offset, min, max) {
  if (offset < min) return min + (offset - min) / 3
  if (offset > max) return max + (offset - max) / 3
  return offset
}

export function clamp(value, min, max) {
  return Math.min(Math.max(value, min), max)
}
