import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createAppDependencies, setContainerForTests } from '@/core/di/container'
import type { ProductImportJob } from '@/features/catalog/domain/entities/catalog'
import type { CatalogRepository } from '@/features/catalog/domain/repositories/catalog-repository'
import SellerCsvToolsPanel from './SellerCsvToolsPanel.vue'

function job(status: string, importedCount: number, failedCount = 0): ProductImportJob {
  return {
    id: 'job-1',
    filename: 'studio-paste.csv',
    status,
    totalRows: 3,
    importedCount,
    failedCount,
    rowErrors: failedCount ? [{ rowNumber: 4, skuCode: 'BAD', error: 'Unknown category' }] : [],
    createdAt: '2026-12-25T00:00:00Z',
  }
}

const importSellerCsv = vi.fn<CatalogRepository['importSellerCsv']>()
const listSellerImportJobs = vi.fn<CatalogRepository['listSellerImportJobs']>()

describe('SellerCsvToolsPanel', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    importSellerCsv.mockReset()
    listSellerImportJobs.mockReset()
    setContainerForTests(
      createAppDependencies({
        catalogRepository: { importSellerCsv, listSellerImportJobs } as unknown as CatalogRepository,
      }),
    )
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('follows a background import and reloads the studio only when it is finished', async () => {
    importSellerCsv.mockResolvedValue(job('pending', 0))
    listSellerImportJobs.mockResolvedValueOnce([job('running', 1)])
    listSellerImportJobs.mockResolvedValueOnce([job('completed', 2, 1)])
    const wrapper = mount(SellerCsvToolsPanel, { props: { jobs: [] } })

    const run = wrapper.findAll('button').find((b) => b.text().includes('Run CSV Import'))
    await run?.trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('Importing 0 of 3')

    await vi.advanceTimersByTimeAsync(1500)
    expect(wrapper.text()).toContain('Importing 1 of 3')
    expect(wrapper.emitted('imported')).toBeUndefined()

    await vi.advanceTimersByTimeAsync(1500)
    expect(wrapper.text()).toContain('2 imported / 1 failed')
    expect(wrapper.emitted('imported')).toHaveLength(1)
  })

  it('stops asking once the seller leaves the page', async () => {
    const wrapper = mount(SellerCsvToolsPanel, { props: { jobs: [job('running', 1)] } })
    wrapper.unmount()
    await vi.advanceTimersByTimeAsync(5000)
    expect(listSellerImportJobs).not.toHaveBeenCalled()
  })

  it('still shows the row errors of the newest job after the studio reloads', () => {
    const wrapper = mount(SellerCsvToolsPanel, { props: { jobs: [job('completed', 2, 1)] } })
    expect(wrapper.text()).toContain('Row 4 (BAD): Unknown category')
  })
})
