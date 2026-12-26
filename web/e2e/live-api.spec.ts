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


test('coordinator can download the minimal case register from the operations desk', async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('relay_staff_token', 'coordinator-test-token'))
  await page.route('**/api/**', async route => {
    const path = new URL(route.request().url()).pathname
    const json = (body: unknown) => route.fulfill({
      status: 200,
      contentType: 'application/json',
      headers: { 'access-control-allow-origin': '*' },
      body: JSON.stringify(body),
    })
    if (path === '/api/session') return json({ staff_id: 'coord-01', actor: 'Coordinator', role: 'coordinator' })
    if (path === '/api/staff/workload') return json({ staff: [], unassigned_active_work_orders: 0, legacy_labelled_active_work_orders: 0 })
    if (path === '/api/notifications') return json({ items: [], unread_count: 0 })
    if (path === '/api/operations/attention') return json({ stale_active_reports: 0, overdue_active_work_orders: 0, stale_reports: [], overdue_work_orders: [], notice: '' })
    if (path === '/api/locations/proximity') return json({ pairs: [] })
    if (path === '/api/reports') return json([])
    if (path === '/api/locations' || path === '/api/staff' || path === '/api/work-orders') return json([])
    if (path === '/api/exports/reports.csv') return route.fulfill({
      status: 200,
      contentType: 'text/csv; charset=utf-8',
      headers: { 'access-control-allow-origin': '*' },
      body: 'report_id,title\\r\\ncase-1,Test case\\r\\n',
    })
    return json({})
  })

  await page.goto('/')
  await expect(page.getByText('API CONNECTED')).toBeVisible()
  const exportButton = page.getByRole('button', { name: /export register/i })
  await expect(exportButton).toBeVisible()
  const downloadPromise = page.waitForEvent('download')
  await exportButton.click()
  const download = await downloadPromise
  expect(download.suggestedFilename()).toBe('relay-case-register.csv')
})
