import { expect, test, type APIRequestContext } from '@playwright/test'

async function signIn(request: APIRequestContext, email: string): Promise<Record<string, string>> {
  const res = await request.post('/api/v1/auth/login/', {
    data: { email, password: 'Password123!' },
  })
  return { Authorization: `Bearer ${(await res.json()).tokens.access_token}` }
}

test('A buyer pays for shipping, confirms the parcel, and the seller can withdraw', async ({
  context,
  request,
}) => {
  await context.addInitScript(() => sessionStorage.setItem('dvm_manual_logout', '1'))
  const page = await context.newPage()
  const openAs = async (email: string, path: string): Promise<void> => {
    await context.clearCookies()
    await page.goto('/auth/login')
    await page.evaluate(() => localStorage.clear())
    await page.reload()
    await page.getByLabel('Email address').fill(email)
    await page.getByLabel('Password').fill('Password123!')
    await page.locator('form').getByRole('button', { name: 'Sign in' }).click()
    await expect(page.getByRole('button', { name: 'Sign out' })).toBeVisible()
    await page.goto(path)
  }
  const seller = await signIn(request, 'seller3@marketplace.local')
  const buyer = await signIn(request, 'buyer3@marketplace.local')

  // The seller asks 50 baht for shipping
  await openAs('seller3@marketplace.local', '/seller')
  await page.getByLabel('Shipping fee per order (THB)').fill('50')
  await page.getByLabel('Free shipping from (THB, optional)').fill('')
  await page.getByRole('button', { name: 'Save shop details' }).click()
  await expect(page.getByText('Your shop details were saved.')).toBeVisible()

  // The buyer has one product of that shop in the cart
  const cart = await (await request.get('/api/v1/cart/', { headers: buyer })).json()
  for (const item of cart.items) {
    await request.put('/api/v1/cart/items/', {
      headers: buyer,
      data: { sku_id: item.sku_id, quantity: 0 },
    })
  }
  const stock = await (
    await request.get('/api/v1/inventory/seller/items/', { headers: seller })
  ).json()
  for (const { sku_id } of stock.filter((s: { available_qty: number }) => s.available_qty > 0)) {
    const added = await request.put('/api/v1/cart/items/', {
      headers: buyer,
      data: { sku_id, quantity: 1 },
    })
    if (added.ok()) break
  }

  await openAs('buyer3@marketplace.local', '/checkout')
  await expect(page.getByText('฿50.00').first()).toBeVisible()
  const address = page.locator('#chk-address')
  if ((await address.inputValue()).trim() === '') await address.fill('88 Silom Road, Bang Rak')
  await page.getByRole('button', { name: /Reserve Stock & Place Order/ }).click()
  await expect(page).toHaveURL(/\/orders\/.+/)
  await expect(page.getByText('Includes ฿50.00 shipping')).toBeVisible()
  await page.getByRole('button', { name: /Pay Now/ }).click()
  await expect(page.getByText('paid', { exact: true })).toBeVisible()

  // The seller ships it
  const orderId = new URL(page.url()).pathname.split('/').pop()
  const order = await (await request.get(`/api/v1/orders/${orderId}/`, { headers: buyer })).json()
  for (const target_status of ['packed', 'shipped']) {
    const res = await request.post(
      `/api/v1/orders/seller/sub-orders/${order.sub_orders[0].id}/fulfillment/`,
      { headers: seller, data: { target_status, tracking_number: 'TH-E2E-1' } },
    )
    expect(res.ok()).toBe(true)
  }
  const available = async (): Promise<number> => {
    const res = await request.get('/api/v1/payouts/seller/wallet/', { headers: seller })
    return (await res.json()).available_balance_satang
  }
  const before = await available()

  await page.reload()
  await page.getByRole('button', { name: 'I Received It' }).click()
  await page.getByRole('button', { name: 'Yes, It Is Fine' }).click()
  await expect(page.getByText('delivered', { exact: true })).toBeVisible()
  await expect(page.getByRole('button', { name: 'I Received It' })).toHaveCount(0)
  expect(await available()).toBeGreaterThan(before)
})
