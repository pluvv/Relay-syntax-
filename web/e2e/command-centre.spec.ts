import { expect, test } from '@playwright/test'

test('command centre is the home screen and exposes the original still presence', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: /complex systems/i })).toBeVisible()
  await expect(page.getByRole('region', { name: /sentinel intelligence presence/i })).toBeVisible()
  await expect(page.getByText('STANDING BY')).toBeVisible()
  await expect(page.getByLabel('SENTINEL', { exact: false })).toBeVisible()
  await expect(page.getByRole('button', { name: /VOICE ON/i })).toBeVisible()
  await expect(page.getByRole('button', { name: /SPEAK A COMMAND/i })).toBeVisible()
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

test('text command routes to the map and provides a spoken-ready response', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('textbox').fill('show me the map')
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

test('command console can open public intake without entering the staff desk', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('textbox').fill('open public intake')
  await page.getByRole('button', { name: 'Send command' }).click()
  await expect(page.getByRole('heading', { name: /tell us what you noticed/i })).toBeVisible()
})

test('notifications remains a navigable module when the inbox is empty', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: /explore/i }).click()
  await page.getByRole('dialog', { name: /relay sections/i }).getByRole('button', { name: /^08 Notifications/i }).click()
  await expect(page.getByText('STAFF INBOX / HAND-OFFS')).toBeVisible()
})

test('navigation keeps keyboard focus inside the pop-up and returns it on close', async ({ page }) => {
  await page.goto('/')
  const trigger = page.getByRole('button', { name: /explore/i })
  await trigger.click()
  const menu = page.getByRole('dialog', { name: /relay sections/i })
  const first = menu.getByRole('button', { name: /operations desk/i })
  const last = menu.getByRole('button', { name: /^08 Notifications/i })
  await expect(first).toBeFocused()
  await page.keyboard.press('Shift+Tab')
  await expect(last).toBeFocused()
  await page.keyboard.press('Tab')
  await expect(first).toBeFocused()
  await page.keyboard.press('Escape')
  await expect(menu).toBeHidden()
  await expect(trigger).toBeFocused()
})

test('command input is bounded and explains its navigation role', async ({ page }) => {
  await page.goto('/')
  const input = page.getByRole('textbox')
  await expect(input).toHaveAttribute('maxlength', '180')
  await expect(page.getByText(/navigation shortcut/i)).toBeVisible()
})


test('voice output can be switched off and quick actions are interactive', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: /VOICE ON/i }).click()
  await expect(page.getByRole('button', { name: /VOICE OFF/i })).toHaveAttribute('aria-pressed', 'false')
  await page.getByRole('button', { name: /Show the map/i }).click()
  await expect(page.getByRole('heading', { name: /mapped locations/i })).toBeVisible()
})


test('free-form SENTINEL messages reach the conversational API and report missing configuration honestly', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('textbox').fill('What can you help me with?')
  await page.getByRole('button', { name: 'Send command' }).click()
  await expect(page.getByText(/conversational service is not configured/i)).toBeVisible()
})
