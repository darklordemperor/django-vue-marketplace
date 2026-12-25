import { expect, test } from '@playwright/test'

test('A buyer pays on the provider page, comes back, and gets a refund', async ({ page }) => {
  test.skip(
    process.env.E2E_PAYMENT_PROVIDER !== 'stripe',
    'Needs PAYMENT_PROVIDER=stripe and backend/tests/wave6/fake_stripe.py',
  )
  await page.goto('/')
  await page.locator('a[href^="/products/"]').first().click()
  // The first variant of a seeded product can be sold out
  await page.getByRole('button', { name: /\d+ left/ }).first().click()
  await page.getByRole('button', { name: 'Add to Cart' }).click()
  await expect(page.getByText('Added to cart!')).toBeVisible()
  await page.goto('/checkout')
  const address = page.locator('#chk-address')
  await expect(address).toBeVisible()
  if ((await address.inputValue()).trim() === '') await address.fill('88 Silom Road, Bang Rak')
  await page.getByRole('button', { name: /Reserve Stock & Place Order/i }).click()
  await expect(page).toHaveURL(/\/orders\//)

  await expect(page.getByRole('button', { name: /Mock/ })).toHaveCount(0)
  await page.getByRole('button', { name: 'Pay by Card' }).click()

  await expect(page.getByText('paid', { exact: true })).toBeVisible()
  await expect(page).not.toHaveURL(/checkout_id/)
  await expect(page.getByText(/^pi_/)).toBeVisible()

  await page.getByRole('button', { name: /Refund Full Order/ }).click()
  await expect(page.getByText('refunded', { exact: true }).first()).toBeVisible()
})
