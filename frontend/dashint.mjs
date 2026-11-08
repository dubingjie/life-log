import { chromium } from 'playwright'
const browser = await chromium.launch()
const ctx = await browser.newContext({ viewport: { width: 1600, height: 900 } })
const page = await ctx.newPage()
await page.request.post('http://127.0.0.1:5173/api/auth/login', {
  data: { username: 'admin', password: 'admin123' }, headers: { 'X-Requested-With': 'XMLHttpRequest' },
})
await page.goto('http://127.0.0.1:5173/', { waitUntil: 'networkidle' })
await page.waitForTimeout(700)

const trackTransform = () => page.locator('.carousel-track').evaluate((el) => el.style.transform)

// 1. › 按钮翻页
const before = await trackTransform()
await page.locator('.win-bottom .nav-btn').last().click()
await page.waitForTimeout(300)
const after = await trackTransform()
console.log('翻页按钮:', before, '->', after, before !== after ? 'OK' : 'FAIL')

// 2. 拖拽
await page.locator('.carousel').hover()
await page.mouse.down()
await page.mouse.move(900, 500, { steps: 10 })
await page.mouse.up()
await page.waitForTimeout(600)
const afterDrag = await trackTransform()
console.log('拖拽:', afterDrag, afterDrag !== after ? 'OK' : 'FAIL')

// 3. 点卡片（未拖动时）跳详情
await page.locator('.carousel .card').first().click()
await page.waitForTimeout(800)
console.log('卡片点击跳转:', page.url().includes('/records/') ? 'OK ' + page.url() : 'FAIL ' + page.url())

// 4. 回首页，× 合上胶卷盒
await page.goto('http://127.0.0.1:5173/', { waitUntil: 'networkidle' })
await page.waitForTimeout(500)
await page.locator('.chrome-x').click()
await page.waitForTimeout(400)
console.log('合上胶卷盒:', await page.locator('.film-folded').count() ? 'OK' : 'FAIL')
await page.screenshot({ path: '/tmp/shots/dash-folded.png' })
// 再点开
await page.locator('.film-folded').click()
await page.waitForTimeout(400)
console.log('重新展开:', await page.locator('.film-window').count() ? 'OK' : 'FAIL')

// 5. 档案柜统计格跳转
await page.locator('.cab-panel .cell').nth(1).click()
await page.waitForTimeout(600)
console.log('柜上统计跳转:', page.url().includes('/timeline') ? 'OK' : 'FAIL ' + page.url())

// 6. 暗色态
await page.addInitScript(() => { localStorage.setItem('dark_mode', 'dark') })
await page.goto('http://127.0.0.1:5173/', { waitUntil: 'networkidle' })
await page.waitForTimeout(700)
await page.screenshot({ path: '/tmp/shots/dash-dark.png' })
await browser.close()
console.log('done')
