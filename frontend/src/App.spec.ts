import { flushPromises, mount } from '@vue/test-utils'
import { expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import App from './App.vue'

it('shows a skeleton until the router has opened the first page', async () => {
  let finishDownload!: () => void
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      {
        path: '/',
        component: () =>
          new Promise<{ template: string }>((resolve) => {
            finishDownload = () => resolve({ template: '<h1>Storefront</h1>' })
          }),
      },
    ],
  })
  const app = mount(App, { global: { plugins: [router] } })
  await flushPromises()
  expect(app.get('[role="status"]').text()).toBe('Loading page...')

  finishDownload()
  await flushPromises()
  expect(app.find('[role="status"]').exists()).toBe(false)
  expect(app.text()).toBe('Storefront')
})
