// UX regressions from the design review: layout and affordance fixes that
// are easy to undo by a CSS reorder or a refactor. API routes are stubbed
// in-browser where the outcome depends on data (offline devices, empty job
// lists, missing media), so the spec runs the same against any backend.

import { expect, test, type Page } from '@playwright/test'

const fulfillJson = (body: unknown, status = 200) => ({
  status,
  contentType: 'application/json',
  body: JSON.stringify(body),
})

const PROFILE = { id: 'p13', name: 'Inky Impression 13.3" Spectra 6', width: 1600, height: 1200 }
const DAY_MS = 24 * 3600 * 1000

function device(overrides: Record<string, unknown>) {
  return {
    id: 'd1',
    device_id: 'kitchen-display',
    room: 'Kitchen',
    device_profile_id: PROFILE.id,
    display_orientation: 'landscape',
    is_online: false,
    current_image_id: null,
    claimed_by_grid_id: null,
    displayed_since: null,
    scheduled_next_at: new Date(Date.now() - 3 * DAY_MS).toISOString(),
    last_seen: new Date(Date.now() - 4 * DAY_MS).toISOString(),
    last_refresh_ok: true,
    last_error: null,
    last_error_at: null,
    refresh_state: 'ok',
    refresh_interval_seconds: null,
    is_pinned: false,
    current_image: null,
    ...overrides,
  }
}

// A page of library images whose files are all missing: exercises the
// gallery layout and the broken-image fallback without seeding storage.
async function stubImageLibrary(page: Page, count = 6) {
  const items = Array.from({ length: count }, (_, i) => ({
    id: `img-${i}`,
    title: `Stub image ${i}`,
    storage_path: `missing/stub-${i}.jpg`,
    source_name: 'manual',
    excluded_from_rotation: false,
    group_id: null,
    original_width: 800,
    original_height: 600,
  }))
  await page.route(/\/api\/images(\?|$)/, (route) =>
    route.fulfill({ ...fulfillJson(items), headers: { 'X-Total-Count': String(count) } }),
  )
  await page.route('**/media/**', (route) => route.fulfill({ status: 404, body: '' }))
}

async function stubDisplays(page: Page) {
  await page.route('**/api/devices', (route) => route.fulfill(fulfillJson([device({})])))
  await page.route('**/api/device-profiles', (route) => route.fulfill(fulfillJson([PROFILE])))
  await page.route('**/api/app-settings', (route) =>
    route.fulfill(
      fulfillJson({
        default_refresh_seconds: 3600,
        quiet_hours: { enabled: false, start: '22:00', end: '07:00', timezone: 'UTC' },
        stagger_rotation: true,
      }),
    ),
  )
  await page.route('**/api/schedule/upcoming*', (route) =>
    route.fulfill(
      fulfillJson([
        {
          kind: 'device',
          id: 'd1',
          name: 'kitchen-display',
          scheduled_next_at: new Date(Date.now() - 3 * DAY_MS).toISOString(),
          effective_interval_seconds: 3600,
        },
      ]),
    ),
  )
}

test('mobile menu toggle only shows on narrow screens', async ({ page }) => {
  await page.goto('/', { waitUntil: 'networkidle' })
  // Regression: .ink-btn's display rule used to override the hide rule.
  await expect(page.getByRole('button', { name: 'Open menu' })).toBeHidden()
  await expect(page.locator('.ink-nav-links')).toBeVisible()

  await page.setViewportSize({ width: 390, height: 844 })
  await expect(page.getByRole('button', { name: 'Open menu' })).toBeVisible()
  await expect(page.locator('.ink-nav-links')).toBeHidden()
})

test('missing media renders a placeholder instead of a broken image', async ({ page }) => {
  await stubImageLibrary(page)
  await page.goto('/images', { waitUntil: 'networkidle' })
  const thumbs = page.locator('.ink-gallery .ink-thumb')

  await expect(thumbs.first().locator('.ink-img-fallback')).toBeVisible()
  await expect(thumbs.first().locator('img')).toHaveCount(0)
  // The placeholder keeps the square tile shape rather than collapsing.
  const box = await thumbs.first().locator('.ink-img-fallback').boundingBox()
  expect(box && Math.abs(box.width - box.height)).toBeLessThan(2)
})

test('images page: upload lives in the header, no floating button over the gallery', async ({ page }) => {
  await page.goto('/images', { waitUntil: 'networkidle' })
  await expect(page.locator('.ink-fab')).toHaveCount(0)
  await page.getByRole('button', { name: 'Upload', exact: true }).click()
  await expect(page).toHaveURL(/\/images\/new$/)
})

test('gallery shows two columns on phones', async ({ page }) => {
  await stubImageLibrary(page)
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/images', { waitUntil: 'networkidle' })
  const columns = await page
    .locator('.ink-gallery')
    .evaluate((el) => getComputedStyle(el).gridTemplateColumns.split(' ').length)
  expect(columns).toBe(2)
})

test('displays page leads with devices and explains offline/overdue state', async ({ page }) => {
  await stubDisplays(page)
  await page.goto('/displays', { waitUntil: 'networkidle' })

  const headings = await page.getByRole('heading', { level: 2 }).allTextContents()
  expect(headings.indexOf('Devices')).toBeLessThan(headings.indexOf('Schedule'))

  // Overdue schedule entries are flagged, not shown as a bold "3d ago".
  await expect(page.locator('.ink-row-link').getByText('Overdue')).toBeVisible()

  // Disabled controls say why, and the default interval is spelled out.
  await expect(page.getByRole('button', { name: 'Next' })).toBeDisabled()
  await expect(page.getByText('Offline — Next and Clear need a connected device.')).toBeVisible()
  await expect(page.getByText('Refreshes every 1h (default)')).toBeVisible()
  await expect(page.getByText(/Refresh overdue — was due 3d ago; it runs once the device reconnects/)).toBeVisible()

  // The 13.3" half-screen hint moved from a page footnote onto the card.
  await expect(page.getByRole('note').first()).toHaveAttribute('title', /only one half of the screen/)
})

test('empty job tab offers a create action and worker status sits in the header', async ({ page }) => {
  for (const path of ['sync-jobs', 'gemini-jobs', 'display-jobs', 'calibre-jobs']) {
    await page.route(`**/api/${path}`, (route) => route.fulfill(fulfillJson([])))
  }
  await page.route('**/api/sync-runs*', (route) => route.fulfill(fulfillJson([])))
  await page.route('**/api/schedule/worker-status', (route) => route.fulfill(fulfillJson({ online: false })))

  await page.goto('/jobs', { waitUntil: 'networkidle' })
  await expect(page.getByText('Worker offline')).toBeVisible()
  // Nothing else to report, so no near-empty "Overview" card.
  await expect(page.getByRole('heading', { name: 'Overview' })).toHaveCount(0)
  await page.getByRole('button', { name: 'Create the first one' }).click()
  await expect(page).toHaveURL(/\/sync-jobs\/new$/)
})

test('settings save buttons enable only after an edit', async ({ page }) => {
  await page.goto('/settings', { waitUntil: 'networkidle' })
  const intervalCard = page.locator('.ink-card', { has: page.getByRole('heading', { name: 'Default refresh interval' }) })
  const save = intervalCard.getByRole('button', { name: 'Save' })
  await expect(save).toBeDisabled()
  const minutes = intervalCard.getByLabel('Minutes')
  const original = await minutes.inputValue()
  await minutes.fill(original === '30' ? '15' : '30')
  await expect(save).toBeEnabled()
  // Staggered rotation saves on toggle; no separate button.
  const staggerCard = page.locator('.ink-card', { has: page.getByRole('heading', { name: 'Staggered rotation' }) })
  await expect(staggerCard.getByRole('button')).toHaveCount(0)
})

test('dark-mode primary buttons keep AA contrast under white text', async ({ page }) => {
  await page.goto('/', { waitUntil: 'networkidle' })
  await page.evaluate(() => document.documentElement.setAttribute('data-theme', 'dark'))
  const background = await page
    .getByRole('link', { name: 'Open device wall' })
    .evaluate((el) => getComputedStyle(el).backgroundColor)
  const [r, g, b] = background.match(/\d+/g)!.map(Number)
  const lum = [r, g, b]
    .map((v) => v / 255)
    .map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
  const luminance = 0.2126 * lum[0] + 0.7152 * lum[1] + 0.0722 * lum[2]
  expect(1.05 / (luminance + 0.05)).toBeGreaterThanOrEqual(4.5)
})

test('clickable cards and buttons show a keyboard focus ring', async ({ page }) => {
  await page.goto('/', { waitUntil: 'networkidle' })
  const link = page.getByRole('link', { name: 'Open device wall' })
  await link.focus()
  await page.keyboard.press('Shift+Tab')
  await page.keyboard.press('Tab')
  expect(await link.evaluate((el) => getComputedStyle(el).outlineStyle)).toBe('solid')
})
