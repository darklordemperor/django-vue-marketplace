import { readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'

const mailDir = process.env.E2E_MAIL_DIR ?? ''

/** Finds the newest link to `page` that Django emailed to `recipient`. */
function findEmailedLink(recipient: string, page: string): string | undefined {
  const links = readdirSync(mailDir)
    .sort()
    .flatMap((file) => readFileSync(join(mailDir, file), 'utf8').split(/^-{70,}$/m))
    // Long lines are wrapped with "=" in quoted-printable emails
    .map((message) => message.replace(/=\r?\n/g, '').replace(/=3D/g, '='))
    .filter((message) => message.includes(`To: ${recipient}`))
    .map((message) => message.match(new RegExp(`http\\S+/auth/${page}#token=\\S+`))?.[0])
    .filter((link) => link !== undefined)
  return links.at(-1)
}

async function waitForLink(recipient: string, page: string): Promise<string> {
  await expect.poll(() => findEmailedLink(recipient, page)).toBeTruthy()
  return findEmailedLink(recipient, page)!
}

test('Sign up -> confirm email -> forgot password -> reset -> sign in', async ({ page }) => {
  test.skip(!mailDir, 'Set E2E_MAIL_DIR to the folder in EMAIL_FILE_PATH')
  const email = `mali-${Date.now()}@example.com`
  // Stops the dev server's automatic sign-in as buyer1
  await page.addInitScript(() => sessionStorage.setItem('dvm_manual_logout', '1'))

  await page.goto('/auth/register')
  await page.getByLabel('Full name').fill('Mali Dee')
  await page.getByLabel('Email address').fill(email)
  await page.getByLabel('Password').fill('First-Password-2026')
  await page.getByRole('button', { name: 'Create customer account' }).click()
  await expect(page.getByText('Please confirm your email address')).toBeVisible()

  await page.goto(await waitForLink(email, 'verify-email'))
  await expect(page.getByText('Your email address is confirmed.')).toBeVisible()
  await expect(page.getByText('Please confirm your email address')).toBeHidden()
  await page.getByRole('button', { name: 'Sign out' }).click()

  await page.getByRole('link', { name: 'Forgot your password?' }).click()
  await expect(page.getByRole('heading', { name: 'Reset your password' })).toBeVisible()
  await page.getByLabel('Email address').fill(email)
  await page.getByRole('button', { name: 'Send reset link' }).click()
  await expect(page.getByText('a reset link is on its way')).toBeVisible()

  await page.goto(await waitForLink(email, 'reset-password'))
  await page.getByLabel('New password').fill('Second-Password-2026')
  await page.getByRole('button', { name: 'Change password' }).click()
  await expect(page.getByText('Your password has been changed.')).toBeVisible()
  await page.getByRole('main').getByRole('button', { name: 'Sign in' }).click()

  await page.getByLabel('Email address').fill(email)
  await page.getByLabel('Password').fill('Second-Password-2026')
  await page.locator('form').getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByRole('button', { name: 'Sign out' })).toBeVisible()
})
