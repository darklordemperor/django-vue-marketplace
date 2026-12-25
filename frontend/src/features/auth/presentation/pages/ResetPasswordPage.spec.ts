import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { createAppDependencies, setContainerForTests } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import type { AccountRecoveryRepository } from '../../domain/repositories/account-recovery-repository'
import ResetPasswordPage from './ResetPasswordPage.vue'

const resetPassword = vi.fn<AccountRecoveryRepository['resetPassword']>()

async function openLink(url: string): Promise<VueWrapper> {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/:any(.*)', component: { template: '<div />' } }],
  })
  await router.push(url)
  return mount(ResetPasswordPage, { global: { plugins: [router] } })
}

async function submit(wrapper: VueWrapper, password: string): Promise<void> {
  await wrapper.get('input').setValue(password)
  await wrapper.get('form').trigger('submit')
  await flushPromises()
}

describe('ResetPasswordPage', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    resetPassword.mockReset()
    resetPassword.mockResolvedValue()
    setContainerForTests(
      createAppDependencies({
        accountRecoveryRepository: { resetPassword } as unknown as AccountRecoveryRepository,
      }),
    )
  })

  it('sends the token from the link and then offers sign-in', async () => {
    const wrapper = await openLink('/auth/reset-password#token=abc-123')
    await submit(wrapper, 'Second-Password-2026')

    expect(resetPassword).toHaveBeenCalledWith('abc-123', 'Second-Password-2026')
    expect(wrapper.get('[role="status"]').text()).toContain('password has been changed')
  })

  it('shows a weak-password error on the field and lets the user try again', async () => {
    resetPassword.mockRejectedValueOnce(
      new AppError({
        message: 'This password is too common.',
        fieldErrors: { password: ['This password is too common.'] },
      }),
    )
    const wrapper = await openLink('/auth/reset-password#token=abc-123')
    await submit(wrapper, 'password')
    expect(wrapper.get('#reset-password-error').text()).toBe('This password is too common.')

    await submit(wrapper, 'Second-Password-2026')
    expect(wrapper.find('[role="status"]').exists()).toBe(true)
  })

  it('does not submit a link without a token', async () => {
    const wrapper = await openLink('/auth/reset-password')
    expect(wrapper.get('[role="alert"]').text()).toContain('incomplete')
    expect(wrapper.get('button[type="submit"]').attributes('disabled')).toBeDefined()
  })
})
