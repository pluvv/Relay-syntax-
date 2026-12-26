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


test('coordinator creates a work order assigned to a configured operator', async ({ page }) => {
  const report = {
    id: '11111111-2222-4333-8444-555555555555',
    title: 'Water ingress near north stairwell',
    description: 'A damp patch is spreading along the landing wall.',
    category: 'Facilities',
    location_label: 'North block · Level 2',
    status: 'accepted',
    created_at: '2026-12-26T08:00:00Z',
  }
  const staff = [
    { staff_id: 'coord-01', actor: 'Campus Coordinator', role: 'coordinator', assignable: true, demo: false },
    { staff_id: 'ops-01', actor: 'Morgan Lee', role: 'operator', assignable: true, demo: false },
  ]
  let orders: any[] = []

  await page.addInitScript(() => localStorage.setItem('relay_staff_token', 'playwright-test-staff-token'))
  await page.route('http://127.0.0.1:8000/api/**', async route => {
    const request = route.request()
    const path = new URL(request.url()).pathname
    const method = request.method()
    const json = (body: unknown, status = 200) => route.fulfill({
      status, contentType: 'application/json', body: JSON.stringify(body),
    })

    if (path === '/api/reports' && method === 'GET') return json([report])
    if (path === '/api/session') return json({ staff_id: 'coord-01', actor: 'Campus Coordinator', role: 'coordinator', demo: false })
    if (path === '/api/staff') return json(staff)
    if (path === '/api/staff/workload') return json({ staff: staff.map(person => ({ ...person, active_work_orders: 0, blocked_work_orders: 0, overdue_work_orders: 0 })), unassigned_active_work_orders: 0 })
    if (path === '/api/locations') return json([])
    if (path === '/api/locations/proximity') return json({ pairs: [] })
    if (path === '/api/work-orders') return json(orders.map(order => ({ ...order, report_title: report.title, location_label: report.location_label })))
    if (path === '/api/notifications') return json({ items: [], unread_count: 0 })
    if (path === '/api/operations/attention') return json({ generated_at: '2026-12-26T08:10:00Z', stale_active_reports: 1, overdue_active_work_orders: 1, stale_reports: [{ report_id: report.id, title: report.title, status: 'under_review', hours_since_update: 80 }], overdue_work_orders: [{ work_order_id: 'bbbbbbbb-cccc-4ddd-8eee-ffffffffffff', report_id: report.id, title: 'Replace damaged valve', report_title: report.title, location_label: report.location_label, hours_overdue: 4 }], notice: 'Attention signals are not contractual SLA breaches.' })
    if (path === '/api/reports/' + report.id + '/related') return json({ suggestions: [] })
    if (path === '/api/reports/' + report.id + '/investigation') return json({ summary: 'No additional leads.', leads: [], notice: 'Human review required.' })
    if (path === '/api/reports/' + report.id + '/relationships') return json([])
    if (path === '/api/work-orders/aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee' && method === 'PATCH') {
      const payload = request.postDataJSON()
      orders = orders.map(order => order.id === 'aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee'
        ? {...order, assignee_id: payload.assignee_id, assignee: staff.find(person => person.staff_id === payload.assignee_id)?.actor ?? null}
        : order)
      return json(orders[0])
    }
    if (path === '/api/work-orders/aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee/assignment-suggestions') {
      return json({
        work_order_id: 'aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee',
        suggestions: [{staff_id:'ops-01',actor:'Morgan Lee',role:'operator',active_work_orders:0,blocked_work_orders:0,overdue_work_orders:0,reason:'0 active assignments, 0 blocked, 0 overdue. Workload indicators only; confirm skills, availability and location.'}],
        notice: 'Suggestions are workload-based prompts, not capacity or competence assessments. A coordinator must confirm suitability and assign manually.'
      })
    }
    if (path === '/api/reports/' + report.id + '/work-orders') {
      if (method === 'POST') {
        const payload = request.postDataJSON()
        const order = {
          id: 'aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee',
          report_id: report.id,
          title: payload.title,
          description: payload.description,
          assignee_id: payload.assignee_id,
          assignee: staff.find(person => person.staff_id === payload.assignee_id)?.actor ?? null,
          due_at: payload.due_at,
          status: 'open',
          created_at: '2026-12-26T08:05:00Z',
          updated_at: '2026-12-26T08:05:00Z',
        }
        orders = [order]
        return json(order, 201)
      }
      return json(orders)
    }
    if (path === '/api/reports/' + report.id + '/evidence') return json([])
    if (path === '/api/reports/' + report.id + '/audit') return json([])
    return json({ detail: 'Not mocked in this browser test' }, 404)
  })

  await page.goto('/')
  await page.getByRole('button', { name: /enter operations/i }).click()
  await expect(page.getByText('CASES WITHOUT RECENT UPDATE')).toBeVisible()
  await expect(page.getByText('OVERDUE ACTIVE ACTIONS')).toBeVisible()
  await expect(page.getByText('Replace damaged valve')).toBeVisible()
  await page.getByText(report.title).first().click()
  await page.getByLabel('WORK ITEM').fill('Inspect the north stairwell')
  await page.getByLabel('INSTRUCTIONS').fill('Inspect the landing and record the repair findings.')
  await page.getByLabel('ASSIGN TO STAFF').selectOption('ops-01')
  await page.getByRole('button', { name: /create work order/i }).click()

  await expect(page.getByText('OWNER / Morgan Lee', { exact: true })).toBeVisible()
  await expect(page.getByText('Inspect the north stairwell').first()).toBeVisible()
  await page.getByRole('button', { name: /suggest an owner/i }).click()
  await expect(page.getByText('WORKLOAD SIGNALS / COORDINATOR DECISION REQUIRED')).toBeVisible()
  await expect(page.locator('.assignment-suggestions').getByText('0 active · 0 blocked · 0 overdue')).toBeVisible()
  await page.getByRole('button', { name: 'ASSIGN', exact: true }).click()
  await expect(page.getByText('OWNER / Morgan Lee', { exact: true })).toBeVisible()
})


test('public intake supports skip navigation by keyboard', async ({ page }) => {
  await page.goto('/report')
  const skip = page.getByRole('link', { name: 'Skip to report form' })
  await page.keyboard.press('Tab')
  await expect(skip).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(page.locator('#public-main')).toBeFocused()
  await expect(page.getByLabel('WHAT HAPPENED?')).toBeVisible()
})
