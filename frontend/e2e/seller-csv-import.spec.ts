import { expect, test } from '@playwright/test'

test('A seller imports a CSV in the background and sees the result', async ({ page }) => {
  const code = `E2E-${Date.now()}`
  await page.addInitScript(() => sessionStorage.setItem('dvm_manual_logout', '1'))
  await page.goto('/auth/login')
  await page.getByLabel('Email address').fill('seller1@marketplace.local')
  await page.getByLabel('Password').fill('Password123!')
  await page.locator('form').getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByRole('button', { name: 'Sign out' })).toBeVisible()

  await page.goto('/seller')
  await page
    .getByLabel('Paste CSV Rows or Upload .csv File')
    .fill(
      'name,category_slug,sku_code,price_thb,initial_stock,description,attributes\n' +
        `Import ${code},mechanical-keyboards,${code},1290.00,25,,\n` +
        `Broken ${code},no-such-category,${code}-X,10.00,1,,`,
    )
  await page.getByRole('button', { name: 'Run CSV Import' }).click()

  await expect(page.getByText('1 imported / 1 failed')).toBeVisible({ timeout: 15_000 })
  await expect(page.getByText(`Row 3 (${code}-X)`)).toBeVisible()
  await expect(page.getByText(`Import ${code}`).first()).toBeVisible()
})
