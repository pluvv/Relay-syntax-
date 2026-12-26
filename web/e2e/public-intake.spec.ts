import { expect, test } from '@playwright/test'

test('public intake submits an observation and shows a reference', async ({ page }) => {
  await page.route('**/api/reports', async route => {
    await route.fulfill({
      status: 201,
      contentType: 'application/json',
      body: JSON.stringify({
        id: '7d2c8f1a-5b6e-4a1f-9c3d-123456789abc',
        created_at: '2026-12-26T08:00:00Z',
      }),
    })
  })

  await page.goto('/report')
  await expect(page.getByRole('heading', { name: /tell us what you noticed/i })).toBeVisible()
  await page.getByLabel('WHAT HAPPENED?').fill('Water near the north stairwell')
  await page.getByLabel('WHAT DID YOU OBSERVE?').fill('A wet patch is visible beside the north stairwell landing.')
  await page.getByLabel('WHERE DID IT HAPPEN?').fill('North block, level two')
  await page.getByRole('button', { name: /submit report/i }).click()

  await expect(page.getByText('REPORT RECEIVED')).toBeVisible()
  await expect(page.getByText('7D2C8F1A')).toBeVisible()
})

test('public intake presents a clear rate-limit response', async ({ page }) => {
  await page.route('**/api/reports', async route => {
    await route.fulfill({
      status: 429,
      contentType: 'application/json',
      headers: { 'Retry-After': '30' },
      body: JSON.stringify({ detail: 'Too many reports submitted. Please wait before trying again.' }),
    })
  })

  await page.goto('/report')
  await page.getByLabel('WHAT HAPPENED?').fill('Water near the north stairwell')
  await page.getByLabel('WHAT DID YOU OBSERVE?').fill('A wet patch is visible beside the north stairwell landing.')
  await page.getByLabel('WHERE DID IT HAPPEN?').fill('North block, level two')
  await page.getByRole('button', { name: /submit report/i }).click()

  await expect(page.getByRole('alert')).toContainText('Too many reports submitted')
})
