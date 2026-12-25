import { expect, test } from '@playwright/test'

test('a shopper switches to Thai, keeps it after a reload and switches back', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByText('Discover Verified Stores')).toBeVisible()

  await page.getByRole('button', { name: 'เปลี่ยนเป็นภาษาไทย' }).click()
  await expect(page.getByText('ค้นพบร้านค้าที่ผ่านการตรวจสอบ')).toBeVisible()
  await expect(page.locator('html')).toHaveAttribute('lang', 'th')

  // Development builds sign a buyer in on their own
  await page.getByRole('button', { name: 'ออกจากระบบ' }).click()
  await page.reload()
  await page.locator('header').getByRole('link', { name: 'เข้าสู่ระบบ' }).click()
  await expect(page.getByRole('heading', { name: 'เข้าสู่ระบบมาร์เก็ตเพลส' })).toBeVisible()
  await page.getByLabel('อีเมล').fill('nobody@example.com')
  await page.getByLabel('รหัสผ่าน').fill('not-the-password')
  await page.locator('main').getByRole('button', { name: 'เข้าสู่ระบบ' }).click()
  // The server answers in English; the page shows its Thai version
  await expect(page.getByText('อีเมลหรือรหัสผ่านไม่ถูกต้อง')).toBeVisible()

  await page.getByRole('button', { name: 'Switch to English' }).click()
  await expect(page.getByRole('heading', { name: 'Sign in to Marketplace' })).toBeVisible()
})
