import { expect, test } from '@playwright/test'

test('command centre is the home screen and exposes the original animated presence', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: /complex systems/i })).toBeVisible()
  await expect(page.getByRole('region', { name: /relay intelligence presence/i })).toBeVisible()
  await expect(page.getByText('STANDING BY')).toBeVisible()
  await expect(page.getByLabel('COMMAND CONSOLE')).toBeVisible()
  await expect(page.getByText(/TEXT ROUTING \/ VOICE OFFLINE/)).toBeVisible()
})

test('pop-up navigation opens the selected operations module', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: /explore/i }).click()
  const menu = page.getByRole('dialog', { name: /relay sections/i })
  await expect(menu).toBeVisible()
  await menu.getByRole('button', { name: /geographic intelligence/i }).click()
  await expect(page.getByRole('heading', { name: /mapped locations/i })).toBeVisible()
  await expect(page.getByRole('button', { name: /command centre/i })).toBeVisible()
})

test('text command animates the presence and routes to the map without claiming AI or voice', async ({ page }) => {
  await page.goto('/')
  await page.getByLabel('COMMAND CONSOLE').locator('..').getByRole('textbox').fill('show me the map')
  await page.getByRole('button', { name: 'Send command' }).click()
  await expect(page.getByText('RESPONSE READY')).toBeVisible()
  await expect(page.getByText(/Opening geographic intelligence/i)).toBeVisible()
  await expect(page.getByRole('heading', { name: /mapped locations/i })).toBeVisible()
})

test('command centre fits a narrow mobile viewport without horizontal overflow', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/')
  const widths = await page.evaluate(() => ({ body: document.body.scrollWidth, viewport: window.innerWidth }))
  expect(widths.body).toBeLessThanOrEqual(widths.viewport)
  await page.getByRole('button', { name: /explore/i }).click()
  await expect(page.getByRole('dialog', { name: /relay sections/i })).toBeVisible()
})
