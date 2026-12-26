import { expect, test } from '@playwright/test'

test('live public intake persists a report visible in the staff operations desk', async ({ page }) => {
  const title = 'LIVE TEST — West block water leak'
  await page.goto('/report')
  await expect(page.getByRole('heading', { name: /tell us what you noticed/i })).toBeVisible()
  await page.getByLabel('WHAT HAPPENED?').fill(title)
  await page.getByLabel('WHAT DID YOU OBSERVE?').fill('Water is collecting below a pipe joint in the west block corridor.')
  await page.getByLabel('WHERE DID IT HAPPEN?').fill('West block, ground floor')
  await page.getByRole('button', { name: /submit report/i }).click()

  await expect(page.getByText('REPORT RECEIVED')).toBeVisible()
  await page.goto('/')
  await expect(page.getByText(title).first()).toBeVisible()
  await expect(page.getByText('West block, ground floor').first()).toBeVisible()
})


test('development admin can download the minimal case register from the live API', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByText('API CONNECTED')).toBeVisible()
  const exportButton = page.getByRole('button', { name: /export register/i })
  await expect(exportButton).toBeVisible()
  const downloadPromise = page.waitForEvent('download')
  await exportButton.click()
  const download = await downloadPromise
  expect(download.suggestedFilename()).toBe('relay-case-register.csv')
})
