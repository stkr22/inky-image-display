// Friendly device names: set, shown in place of the id, rejected when taken,
// and cleared again. The devices API is stubbed with in-browser state so the
// spec never renames a real panel and runs the same against any backend.

import { expect, test, type Page } from '@playwright/test'

const json = (body: unknown, status = 200) => ({ status, contentType: 'application/json', body: JSON.stringify(body) })

const PROFILE = { id: 'p7', name: 'Inky Impression 7.3" Spectra 6', width: 800, height: 480 }

// The help tip's text mentions "name" too, so match the textbox by role.
const nameField = (page: Page) => page.getByRole('dialog').getByRole('textbox', { name: /^Name/ })

async function stubDevices(page: Page) {
  const device = {
    id: 'd1',
    device_id: 'inky-a1b2',
    name: null as string | null,
    room: 'Hallway',
    device_profile_id: PROFILE.id,
    display_orientation: 'landscape',
    is_online: true,
    current_image_id: null,
    claimed_by_grid_id: null,
    displayed_since: null,
    scheduled_next_at: new Date(Date.now() + 3600_000).toISOString(),
    last_seen: new Date().toISOString(),
    last_refresh_ok: true,
    last_error: null,
    last_error_at: null,
    refresh_state: 'ok',
    refresh_interval_seconds: null,
    is_pinned: false,
    current_image: null,
  }
  const patches: Record<string, unknown>[] = []
  await page.route('**/api/devices', (route) => route.fulfill(json([device])))
  await page.route('**/api/devices/inky-a1b2', (route) => {
    const body = route.request().postDataJSON() as { name?: string; clear_name?: boolean }
    patches.push(body)
    if (body.name?.toLowerCase() === 'kitchen') {
      return route.fulfill(json({ detail: "'kitchen' is already used by device inky-c3d4" }, 409))
    }
    device.name = body.clear_name ? null : (body.name ?? device.name)
    return route.fulfill(json(device))
  })
  await page.route('**/api/device-profiles', (route) => route.fulfill(json([PROFILE])))
  await page.route('**/api/schedule/upcoming*', (route) => route.fulfill(json([])))
  return patches
}

test('a device can be renamed, refuses a taken name, and falls back to its id', async ({ page }) => {
  const patches = await stubDevices(page)
  await page.goto('/displays', { waitUntil: 'networkidle' })
  const card = page.locator('.ink-card', { has: page.getByRole('heading', { name: 'inky-a1b2' }) })
  await expect(card.getByText('ID inky-a1b2')).toHaveCount(0)

  await card.getByRole('button', { name: 'Rename' }).click()
  await nameField(page).fill('Frame 1')
  await page.getByRole('button', { name: 'Save' }).click()

  await expect(page.getByRole('heading', { name: 'Frame 1', level: 3 })).toBeVisible()
  await expect(page.getByText('ID inky-a1b2')).toBeVisible()

  // A taken name keeps the dialog open and surfaces the API's reason.
  await page.getByRole('button', { name: 'Rename' }).click()
  await nameField(page).fill('Kitchen')
  await page.getByRole('button', { name: 'Save' }).click()
  await expect(page.getByText(/already used by device inky-c3d4/)).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Frame 1', level: 3 })).toBeVisible()

  // Emptying the field removes the name instead of sending a blank one.
  await nameField(page).fill('')
  await page.getByRole('button', { name: 'Save' }).click()
  await expect(page.getByRole('heading', { name: 'inky-a1b2', level: 3 })).toBeVisible()
  expect(patches.at(-1)).toEqual({ clear_name: true })
})
