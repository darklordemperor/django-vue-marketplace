import { expect, test } from '@playwright/test'

test('A seller edits a product, and an edit from an old page is refused', async ({ context }) => {
  await context.addInitScript(() => sessionStorage.setItem('dvm_manual_logout', '1'))
  const page = await context.newPage()
  await page.goto('/auth/login')
  await page.getByLabel('Email address').fill('seller2@marketplace.local')
  await page.getByLabel('Password').fill('Password123!')
  await page.locator('form').getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByRole('button', { name: 'Sign out' })).toBeVisible()

  await page.goto('/seller')
  const oldTab = await context.newPage()
  await oldTab.goto('/seller')
  const name = `Edited ${Date.now()}`
  for (const tab of [page, oldTab]) {
    await tab.getByRole('button', { name: 'Edit', exact: true }).first().click()
    await tab.getByRole('form').getByLabel('Product title').fill(name)
  }

  await page.getByRole('button', { name: 'Save changes' }).click()
  await expect(page.getByText(name).first()).toBeVisible()
  await expect(page.getByRole('button', { name: 'Save changes' })).toHaveCount(0)

  await oldTab.getByRole('button', { name: 'Save changes' }).click()
  await expect(oldTab.getByRole('alert')).toContainText('Someone else changed this product')
  await oldTab.getByRole('button', { name: 'Load the latest version' }).click()
  await expect(oldTab.getByRole('form').getByLabel('Product title')).toHaveValue(name)
})
