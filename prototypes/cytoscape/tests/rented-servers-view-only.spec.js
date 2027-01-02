// The rented servers on the page: shown, explained, never acted on (ESACP#783).
// Made-up servers and answers, so it needs only the page (npm run dev), no backend and no server:
//   npx playwright test rented-servers-view-only
import { test, expect } from '@playwright/test'

test.use({ headless: true })
test.describe.configure({ mode: 'parallel' })   // nothing shared, unlike the lab's tests

const row = (id, zone, state, more = {}) => ({ id, hostname: id, name: id, line: 'somewhere', zone, state, kind: 'server', x: 540, y: 570,
  view_only: true, vm_role: 'unspecified', about: [`About ${id}.`], links: [], address: null, ...more })
const ROWS = [
  row('watcher', 'console', 'up', { x: 330, y: 310, links: [{ to: 'prod', label: 'watches' }] }),
  row('idea', 'development', 'planned', { x: 540, y: 200, kind: 'container' }),
  row('trial', 'staging', 'unknown', { x: 240, y: 490 }),
  row('prod', 'production', 'up', { vm_role: 'master', address: 'https://example.com', about: ['<b id="sneaked">bold</b>'] }),
  row('copy', 'production', 'down', { x: 745, vm_role: 'slave' }),
]
const answer = (hosts, more = {}) => ({ hosts, suggestions: {}, view_only: true, problem: '', ...more })

async function open(page, reply) {
  const actions = []
  await page.route('**/api/**', route => {
    const request = route.request()
    if (request.method() !== 'GET') actions.push(`${request.method()} ${request.url()}`)
    if (request.url().endsWith('/api/hosts')) return reply.down ? route.abort() : route.fulfill({ json: reply.hosts })
    if (request.url().endsWith('/api/jobs')) return route.fulfill({ json: {} })
    return route.fulfill({ status: 409, json: { detail: 'paused' } })
  })
  await page.goto('/')
  await expect.poll(() => page.evaluate(() => document.querySelector('#panel-console')?.style.width ?? '')).not.toBe('')   // drawn
  return actions
}
const label = (page, id) => page.evaluate(i => document.querySelector('#cy')._cyreg.cy.getElementById(i).data('label'), id)
const place = (page, id) => page.evaluate(i => {
  const box = document.querySelector('#cy').getBoundingClientRect(), p = document.querySelector('#cy')._cyreg.cy.getElementById(i).renderedPosition()
  return { x: box.x + p.x, y: box.y + p.y }
}, id)

test('every server is in its quadrant with its state, and no lab machine is made up', async ({ page }) => {
  await open(page, { hosts: answer(ROWS) })
  const zones = { watcher: 'console', idea: 'dev', trial: 'staging', prod: 'production', copy: 'production' }
  for (const [id, zone] of Object.entries(zones)) {
    const at = await place(page, id), panel = await page.locator(`#panel-${zone}`).boundingBox()
    expect(at.x > panel.x && at.x < panel.x + panel.width && at.y > panel.y && at.y < panel.y + panel.height, `${id} in ${zone}`).toBe(true)
  }
  expect(await label(page, 'copy')).toContain('[down]')
  expect(await label(page, 'trial')).toContain('[no reading]')
  expect(await label(page, 'prod')).not.toContain('[')
  expect(await label(page, 'saconsole')).toBeUndefined()
})

test('a click explains a server and offers no action', async ({ page }) => {
  const actions = await open(page, { hosts: answer(ROWS) })
  for (const [id, says] of [['copy', 'DOWN'], ['trial', 'there is no reading'], ['idea', 'does not exist yet'], ['watcher', 'About watcher.']]) {
    const at = await place(page, id)
    await page.mouse.click(at.x, at.y)
    await expect(page.locator('#info-panel')).toContainText(says)
    await expect(page.locator('#info-panel button, #info-panel input')).toHaveCount(0)
  }
  const at = await place(page, 'prod')
  await page.mouse.click(at.x, at.y)
  await expect(page.locator('#info-panel a')).toHaveAttribute('href', 'https://example.com')
  await expect(page.locator('#sneaked')).toHaveCount(0)   // text from the file is never taken as HTML
  await expect(page.locator('#btn-promote')).toBeHidden()
  await expect(page.locator('#page-state')).toContainText('only shows')
  expect(actions).toEqual([])
})

test('a click on an arrow explains it', async ({ page }) => {
  await open(page, { hosts: answer(ROWS) })
  const a = await place(page, 'watcher'), b = await place(page, 'prod')
  await page.mouse.click(a.x + (b.x - a.x) * 0.3, a.y + (b.y - a.y) * 0.3)   // the middle is under the quadrants' handle
  await expect(page.locator('#info-panel')).toContainText('watches')
})

test('a server dragged to another quadrant goes back', async ({ page }) => {
  const actions = await open(page, { hosts: answer(ROWS) })
  const before = await place(page, 'prod'), target = await place(page, 'trial')
  await page.mouse.move(before.x, before.y)
  await page.mouse.down()
  await page.mouse.move(target.x + 60, target.y + 40, { steps: 8 })
  await page.mouse.up()
  await expect(page.locator('#info-panel')).toContainText('cannot be moved')
  const after = await place(page, 'prod')
  expect(Math.hypot(after.x - before.x, after.y - before.y)).toBeLessThan(3)
  expect(actions).toEqual([])
})

test('a new state arrives by itself; a silent backend is said, not hidden', async ({ page }) => {
  await page.clock.install()   // 30 seconds pass at once
  const reply = { hosts: answer(ROWS) }
  await open(page, reply)
  reply.hosts = answer([...ROWS.map(r => r.id === 'prod' ? { ...r, state: 'down' } : r), row('newcomer', 'development', 'up', { x: 740, y: 200 })],
    { problem: 'the monitoring server did not answer' })
  await page.clock.runFor(31_000)
  await expect.poll(() => label(page, 'prod')).toContain('[down]')
  expect(await label(page, 'newcomer')).toContain('newcomer')
  await expect(page.locator('#page-state')).toContainText('did not answer')
  reply.down = true
  await page.clock.runFor(31_000)
  await expect(page.locator('#page-state')).toContainText('no news')
  expect(await label(page, 'watcher')).toContain('[no reading]')   // it was up
})
