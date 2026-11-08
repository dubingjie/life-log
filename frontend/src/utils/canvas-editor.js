// 美化工坊 Canvas 渲染引擎
// 无状态渲染：给定图片 + 参数 + 输出尺寸，画出完整合成结果
// 主画布、模板缩略图、最终导出共用同一份渲染逻辑

export const TEMPLATE_TABS = [
  { key: 'polaroid', label: '拍立得' },
  { key: 'film', label: '胶片' },
  { key: 'paper', label: '卡纸手账' },
  { key: 'stamp', label: '印章文字' },
  { key: 'sticker', label: '贴纸' },
  { key: 'geometric', label: '几何' },
]

export const FRAME_PRESETS = {
  polaroid: [
    { name: '经典拍立得', params: { border: 0.06, bottom: 0.22, dateStamp: true } },
    { name: '窄边拍立得', params: { border: 0.035, bottom: 0.14, dateStamp: true } },
    { name: '宽边留白', params: { border: 0.1, bottom: 0.3, dateStamp: false } },
  ],
  film: [
    { name: '复古胶片', params: { grain: 0.5, vignette: 0.4, sprocket: 'classic', rollNo: '21A' } },
    { name: '浓颗粒', params: { grain: 0.85, vignette: 0.55, sprocket: 'classic', rollNo: 'No.21' } },
    { name: '轻胶片', params: { grain: 0.25, vignette: 0.2, sprocket: 'classic', rollNo: '' } },
  ],
  paper: [
    { name: '米卡纸', params: { texture: 'plain', shadow: 0.5 } },
    { name: '稿纸格线', params: { texture: 'lined', shadow: 0.4 } },
    { name: '厚卡投影', params: { texture: 'plain', shadow: 0.85 } },
  ],
  stamp: [
    { name: '砖红印章', params: { text: '廿一', color: '#A65C41', rotation: -6, opacity: 0.85 } },
    { name: '墨黑印章', params: { text: '记', color: '#3A3229', rotation: 4, opacity: 0.8 } },
    { name: '靛蓝印章', params: { text: '存', color: '#3E5C76', rotation: -3, opacity: 0.85 } },
  ],
  sticker: [
    { name: '小猫', sticker: 'cat' },
    { name: '咖啡', sticker: 'coffee' },
    { name: '星星', sticker: 'star' },
    { name: '胶带', sticker: 'tape' },
    { name: '便签', sticker: 'note' },
  ],
  geometric: [
    { name: '细线框', params: { width: 0.012, radius: 0, color: '#3E6E8E' } },
    { name: '圆角框', params: { width: 0.016, radius: 24, color: '#626C59' } },
    { name: '角标框', params: { width: 0.02, radius: 0, color: '#B8913C', corners: true } },
  ],
}

export function defaultParams(dateText = '') {
  return {
    frame: null, // 'polaroid' | 'film' | 'paper' | 'geometric' | null
    polaroid: { border: 0.06, bottom: 0.22, dateStamp: true, dateText },
    film: { grain: 0.5, vignette: 0.4, sprocket: 'classic', rollNo: '21A' },
    paper: { texture: 'plain', shadow: 0.5 },
    geometric: { width: 0.012, radius: 0, color: '#3E6E8E', corners: false },
    filter: { grain: 0, vignette: 0, warmth: 0 },
    stamp: { enabled: false, text: '廿一', color: '#A65C41', rotation: -6, opacity: 0.85, x: 0.82, y: 0.82 },
    stickers: [],
  }
}

// 计算输出尺寸与图片绘制区
export function computeLayout(imgW, imgH, params) {
  if (params.frame === 'polaroid') {
    const b = Math.round(imgW * params.polaroid.border)
    const bottom = Math.round(imgH * params.polaroid.bottom)
    return {
      outW: imgW + b * 2,
      outH: imgH + b * 2 + bottom,
      imgX: b,
      imgY: b,
      imgW,
      imgH,
    }
  }
  return { outW: imgW, outH: imgH, imgX: 0, imgY: 0, imgW, imgH }
}

let noiseCanvas = null
function getNoise() {
  if (noiseCanvas) return noiseCanvas
  const c = document.createElement('canvas')
  c.width = 256
  c.height = 256
  const nctx = c.getContext('2d')
  const data = nctx.createImageData(256, 256)
  for (let i = 0; i < data.data.length; i += 4) {
    const v = Math.floor(Math.random() * 255)
    data.data[i] = v
    data.data[i + 1] = v
    data.data[i + 2] = v
    data.data[i + 3] = 255
  }
  nctx.putImageData(data, 0, 0)
  noiseCanvas = c
  return c
}

function fillNoise(ctx, x, y, w, h, alpha) {
  if (alpha <= 0) return
  const pattern = ctx.createPattern(getNoise(), 'repeat')
  ctx.save()
  ctx.globalAlpha = Math.min(alpha, 1)
  ctx.fillStyle = pattern
  ctx.fillRect(x, y, w, h)
  ctx.restore()
}

function drawVignette(ctx, x, y, w, h, strength) {
  if (strength <= 0) return
  const g = ctx.createRadialGradient(
    x + w / 2, y + h / 2, Math.min(w, h) * 0.45,
    x + w / 2, y + h / 2, Math.max(w, h) * 0.75,
  )
  g.addColorStop(0, 'rgba(30,22,14,0)')
  g.addColorStop(1, `rgba(30,22,14,${0.55 * strength})`)
  ctx.save()
  ctx.fillStyle = g
  ctx.fillRect(x, y, w, h)
  ctx.restore()
}

// ---------- 贴纸（矢量手绘风） ----------
export const STICKER_SIZE = 96

export function drawSticker(ctx, sticker, x, y, size) {
  ctx.save()
  ctx.translate(x, y)
  ctx.scale(size / STICKER_SIZE, size / STICKER_SIZE)
  ctx.lineWidth = 3
  ctx.strokeStyle = '#5A4A3A'
  ctx.fillStyle = '#5A4A3A'
  ctx.lineCap = 'round'
  ctx.lineJoin = 'round'

  const s = STICKER_SIZE
  switch (sticker) {
    case 'cat':
      // 猫头：圆脸 + 三角耳 + 眼鼻
      ctx.beginPath()
      ctx.arc(s / 2, s * 0.58, s * 0.3, 0, Math.PI * 2)
      ctx.stroke()
      ctx.beginPath()
      ctx.moveTo(s * 0.28, s * 0.42)
      ctx.lineTo(s * 0.24, s * 0.18)
      ctx.lineTo(s * 0.42, s * 0.32)
      ctx.moveTo(s * 0.72, s * 0.42)
      ctx.lineTo(s * 0.76, s * 0.18)
      ctx.lineTo(s * 0.58, s * 0.32)
      ctx.stroke()
      ctx.beginPath()
      ctx.arc(s * 0.42, s * 0.56, 2.5, 0, Math.PI * 2)
      ctx.arc(s * 0.58, s * 0.56, 2.5, 0, Math.PI * 2)
      ctx.fill()
      ctx.beginPath()
      ctx.moveTo(s * 0.5, s * 0.62)
      ctx.lineTo(s * 0.47, s * 0.66)
      ctx.lineTo(s * 0.53, s * 0.66)
      ctx.closePath()
      ctx.fill()
      break
    case 'coffee':
      ctx.beginPath()
      ctx.moveTo(s * 0.28, s * 0.34)
      ctx.lineTo(s * 0.32, s * 0.78)
      ctx.quadraticCurveTo(s * 0.34, s * 0.84, s * 0.4, s * 0.84)
      ctx.lineTo(s * 0.6, s * 0.84)
      ctx.quadraticCurveTo(s * 0.66, s * 0.84, s * 0.68, s * 0.78)
      ctx.lineTo(s * 0.72, s * 0.34)
      ctx.closePath()
      ctx.stroke()
      ctx.beginPath()
      ctx.moveTo(s * 0.72, s * 0.44)
      ctx.quadraticCurveTo(s * 0.86, s * 0.46, s * 0.82, s * 0.58)
      ctx.quadraticCurveTo(s * 0.78, s * 0.66, s * 0.7, s * 0.62)
      ctx.stroke()
      ctx.beginPath()
      ctx.moveTo(s * 0.42, s * 0.24)
      ctx.quadraticCurveTo(s * 0.4, s * 0.18, s * 0.44, s * 0.12)
      ctx.moveTo(s * 0.54, s * 0.24)
      ctx.quadraticCurveTo(s * 0.52, s * 0.18, s * 0.56, s * 0.12)
      ctx.stroke()
      break
    case 'star':
      ctx.beginPath()
      for (let i = 0; i < 5; i++) {
        const outer = (Math.PI * 2 * i) / 5 - Math.PI / 2
        const inner = outer + Math.PI / 5
        const r1 = s * 0.34
        const r2 = s * 0.15
        ctx[i ? 'lineTo' : 'moveTo'](s / 2 + Math.cos(outer) * r1, s / 2 + Math.sin(outer) * r1)
        ctx.lineTo(s / 2 + Math.cos(inner) * r2, s / 2 + Math.sin(inner) * r2)
      }
      ctx.closePath()
      ctx.stroke()
      break
    case 'tape':
      ctx.save()
      ctx.globalAlpha = 0.55
      ctx.fillStyle = '#E8DFC8'
      ctx.fillRect(s * 0.1, s * 0.36, s * 0.8, s * 0.28)
      ctx.restore()
      ctx.strokeRect(s * 0.1, s * 0.36, s * 0.8, s * 0.28)
      break
    case 'note':
      ctx.fillStyle = '#FFFDF8'
      ctx.strokeRect(s * 0.2, s * 0.16, s * 0.6, s * 0.68)
      ctx.fillRect(s * 0.2, s * 0.16, s * 0.6, s * 0.68)
      ctx.strokeRect(s * 0.2, s * 0.16, s * 0.6, s * 0.68)
      ctx.beginPath()
      for (let i = 0; i < 4; i++) {
        const yy = s * (0.3 + i * 0.13)
        ctx.moveTo(s * 0.3, yy)
        ctx.lineTo(s * 0.7, yy)
      }
      ctx.stroke()
      break
    default:
      break
  }
  ctx.restore()
}

// 贴纸命中测试（忽略旋转，按包围盒）
export function hitSticker(st, px, py, canvasW, canvasH) {
  const size = STICKER_SIZE * st.scale * (canvasW / 1200)
  const cx = st.x * canvasW
  const cy = st.y * canvasH
  return Math.abs(px - cx) <= size / 2 && Math.abs(py - cy) <= size / 2
}

// ---------- 主渲染 ----------
export function renderComposition(canvas, img, params, outScale = 1) {
  const layout = computeLayout(img.naturalWidth, img.naturalHeight, params)
  const W = Math.round(layout.outW * outScale)
  const H = Math.round(layout.outH * outScale)
  canvas.width = W
  canvas.height = H
  const ctx = canvas.getContext('2d')
  const k = outScale // 尺寸缩放系数

  // 底
  if (params.frame === 'film') {
    ctx.fillStyle = '#221C15'
  } else if (params.frame === 'geometric') {
    ctx.fillStyle = '#F4F6F7'
  } else {
    ctx.fillStyle = '#FFFDF8'
  }
  ctx.fillRect(0, 0, W, H)

  // 卡纸纹理
  if (params.frame === 'paper' && params.paper.texture === 'lined') {
    ctx.save()
    ctx.strokeStyle = 'rgba(122,107,92,0.18)'
    ctx.lineWidth = 1
    const step = Math.round(28 * k)
    for (let y = step; y < H; y += step) {
      ctx.beginPath()
      ctx.moveTo(0, y)
      ctx.lineTo(W, y)
      ctx.stroke()
    }
    ctx.restore()
  }

  // 卡纸投影
  if (params.frame === 'paper' && params.paper.shadow > 0) {
    ctx.save()
    ctx.shadowColor = `rgba(58,50,41,${0.3 * params.paper.shadow})`
    ctx.shadowBlur = 24 * k
    ctx.shadowOffsetY = 10 * k
    ctx.fillStyle = '#FFFDF8'
    ctx.fillRect(layout.imgX * k - 2, layout.imgY * k - 2, layout.imgW * k + 4, layout.imgH * k + 4)
    ctx.restore()
  }

  // 图片
  ctx.drawImage(img, layout.imgX * k, layout.imgY * k, layout.imgW * k, layout.imgH * k)

  const ix = layout.imgX * k
  const iy = layout.imgY * k
  const iw = layout.imgW * k
  const ih = layout.imgH * k

  // 滤镜
  if (params.filter.warmth > 0) {
    ctx.save()
    ctx.globalAlpha = params.filter.warmth * 0.25
    ctx.fillStyle = '#C98A4B'
    ctx.globalCompositeOperation = 'overlay'
    ctx.fillRect(ix, iy, iw, ih)
    ctx.restore()
  }
  const grainAlpha = params.frame === 'film' ? params.film.grain * 0.35 : params.filter.grain * 0.35
  fillNoise(ctx, ix, iy, iw, ih, grainAlpha)
  const vig = params.frame === 'film' ? params.film.vignette : params.filter.vignette
  drawVignette(ctx, ix, iy, iw, ih, vig)

  // 拍立得
  if (params.frame === 'polaroid' && params.polaroid.dateStamp && params.polaroid.dateText) {
    ctx.save()
    ctx.fillStyle = '#7A6B5C'
    ctx.font = `${Math.round(layout.outW * 0.032 * k)}px "JetBrains Mono", monospace`
    ctx.textBaseline = 'middle'
    ctx.fillText(
      params.polaroid.dateText,
      ix + layout.outW * 0.02 * k,
      iy + ih + (layout.outH * k - iy - ih) * 0.55,
    )
    ctx.restore()
  }

  // 胶片齿孔 + 卷号
  if (params.frame === 'film' && params.film.sprocket !== 'none') {
    const barH = Math.round(H * 0.055)
    ctx.save()
    ctx.fillStyle = '#221C15'
    ctx.fillRect(0, 0, W, barH)
    ctx.fillRect(0, H - barH, W, barH)
    ctx.fillStyle = '#F2EDE4'
    const hole = Math.round(barH * 0.5)
    const step = hole * 3
    for (let x = hole; x < W - hole; x += step) {
      ctx.fillRect(x, barH * 0.25, hole, barH * 0.5)
      ctx.fillRect(x, H - barH * 0.75, hole, barH * 0.5)
    }
    if (params.film.rollNo) {
      ctx.fillStyle = '#B8913C'
      ctx.font = `${Math.round(barH * 0.6)}px "JetBrains Mono", monospace`
      ctx.textBaseline = 'middle'
      ctx.fillText(params.film.rollNo, W - ctx.measureText(params.film.rollNo).width - hole, barH / 2)
    }
    ctx.restore()
  }

  // 几何框
  if (params.frame === 'geometric') {
    const lw = Math.max(Math.round(W * params.geometric.width), 2)
    ctx.save()
    ctx.strokeStyle = params.geometric.color
    ctx.lineWidth = lw
    const inset = lw
    if (params.geometric.corners) {
      const c = W * 0.06
      ctx.beginPath()
      // 四角
      ctx.moveTo(inset, inset + c); ctx.lineTo(inset, inset); ctx.lineTo(inset + c, inset)
      ctx.moveTo(W - inset - c, inset); ctx.lineTo(W - inset, inset); ctx.lineTo(W - inset, inset + c)
      ctx.moveTo(W - inset, H - inset - c); ctx.lineTo(W - inset, H - inset); ctx.lineTo(W - inset - c, H - inset)
      ctx.moveTo(inset + c, H - inset); ctx.lineTo(inset, H - inset); ctx.lineTo(inset, H - inset - c)
      ctx.stroke()
    } else {
      const r = params.geometric.radius * k
      ctx.beginPath()
      ctx.roundRect(inset, inset, W - inset * 2, H - inset * 2, r)
      ctx.stroke()
    }
    ctx.restore()
  }

  // 印章
  if (params.stamp.enabled && params.stamp.text) {
    ctx.save()
    const size = W * 0.12
    const cx = params.stamp.x * W
    const cy = params.stamp.y * H
    ctx.translate(cx, cy)
    ctx.rotate((params.stamp.rotation * Math.PI) / 180)
    ctx.globalAlpha = params.stamp.opacity
    ctx.strokeStyle = params.stamp.color
    ctx.fillStyle = params.stamp.color
    ctx.lineWidth = Math.max(size * 0.035, 2)
    ctx.strokeRect(-size / 2, -size / 2, size, size)
    ctx.strokeRect(-size / 2 + size * 0.08, -size / 2 + size * 0.08, size * 0.84, size * 0.84)
    ctx.font = `${Math.round(size * 0.5)}px "Noto Serif SC", "Songti SC", serif`
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    ctx.fillText(params.stamp.text.slice(0, 2), 0, size * 0.02)
    ctx.restore()
  }

  // 贴纸
  for (const st of params.stickers) {
    const drawSize = STICKER_SIZE * st.scale * (W / 1200)
    ctx.save()
    ctx.translate(st.x * W, st.y * H)
    ctx.rotate(((st.rotation || 0) * Math.PI) / 180)
    drawSticker(ctx, st.type, -drawSize / 2, -drawSize / 2, drawSize)
    ctx.restore()
  }

  return { width: W, height: H }
}

// 导出：按原图分辨率（长边限 4000）渲染并转 Blob
export function exportBlob(img, params, maxEdge = 4000) {
  const scale = Math.min(1, maxEdge / Math.max(img.naturalWidth, img.naturalHeight))
  const canvas = document.createElement('canvas')
  renderComposition(canvas, img, params, scale)
  return new Promise((resolve) => canvas.toBlob(resolve, 'image/png'))
}
