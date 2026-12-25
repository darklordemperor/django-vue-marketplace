import { expect, test } from '@playwright/test'

test.describe('DVM Marketplace Full-Stack E2E Journey', () => {
  test('Browse -> JSONB Filter -> Public Storefront -> Add to Cart -> Checkout -> Pay -> Notifications', async ({
    page,
  }) => {
    // 1. Load Storefront (auto-logged in as buyer1@marketplace.local in dev mode)
    await page.goto('/')
    await expect(page.getByText('Discover Verified Stores')).toBeVisible()

    // 2. Toggle UUIDv7 Infinite Scroll cursor mode and verify products load
    await page.getByRole('button', { name: 'UUIDv7 Infinite Scroll' }).click()
    await expect(page.getByRole('button', { name: /Load More/i })).toBeVisible()

    // Switch back to Pages mode and verify real-time search + clear button
    await page.getByRole('button', { name: 'Pages' }).click()
    const searchInput = page.getByLabel('Search products')
    await searchInput.fill('OLED')
    await expect(page).toHaveURL(/q=OLED/)
    await page.getByLabel('Clear search').click()
    await expect(searchInput).toHaveValue('')

    // 3. Visit Public Vendor Storefront via product card vendor link
    const firstStoreLink = page.locator('a[href^="/stores/"]').first()
    await firstStoreLink.click()
    await expect(page).toHaveURL(/\/stores\//)
    await expect(page.getByText('Verified Storefront')).toBeVisible()

    // 4. Open first product detail, verify Reviews section, and add item to cart
    await page.locator('a[href^="/products/"]').first().click()
    await expect(page.getByText('Verified Buyer Reviews')).toBeVisible()
    // The first variant of a seeded product can be sold out
    await page.getByRole('button', { name: /\d+ left/ }).first().click()
    await page.getByRole('button', { name: 'Add to Cart' }).click()
    await expect(page.getByText('Added to cart!')).toBeVisible()

    // 5. Navigate to Cart -> Checkout -> Place Order -> Mock Pay
    await page.locator('a[href="/cart"]').first().click()
    await expect(page).toHaveURL(/\/cart/)
    await page.getByRole('button', { name: /Proceed to Checkout/i }).click()
    await expect(page).toHaveURL(/\/checkout/)

    const addressInput = page.locator('#chk-address')
    if ((await addressInput.inputValue()).trim() === '') {
      await addressInput.fill('88 Silom Road, Bang Rak')
    }
    await page.getByRole('button', { name: /Reserve Stock & Place Order/i }).click()
    await expect(page).toHaveURL(/\/orders\//)

    // 6. Pay order & verify Notification Bell updates with confirmed payment notification
    await page.getByRole('button', { name: /Pay Now/i }).click()
    await expect(page.getByText('paid', { exact: true })).toBeVisible()
    await page.getByLabel('Notifications').click()
    await expect(page.getByText(/Payment confirmed/i).first()).toBeVisible()
  })
})
