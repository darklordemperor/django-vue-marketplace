import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createAppDependencies, setContainerForTests } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import type { ProductDetail } from '@/features/catalog/domain/entities/catalog'
import type { CatalogRepository } from '@/features/catalog/domain/repositories/catalog-repository'
import SellerProductEditor from './SellerProductEditor.vue'

const product = {
  id: 'p-1',
  name: 'Old name',
  description: 'Old text',
  categoryId: 'c-1',
  version: 3,
  skus: [{ id: 's-1', skuCode: 'SKU-1', priceSatang: 129050 }],
} as unknown as ProductDetail

const editSellerProduct = vi.fn<CatalogRepository['editSellerProduct']>()

function open() {
  return mount(SellerProductEditor, {
    props: { product, categories: [{ id: 'c-1', name: 'Audio' }] as never },
  })
}

describe('SellerProductEditor', () => {
  beforeEach(() => {
    editSellerProduct.mockReset()
    setContainerForTests(
      createAppDependencies({
        catalogRepository: { editSellerProduct } as unknown as CatalogRepository,
      }),
    )
  })

  it('sends the edit with the version it is based on', async () => {
    editSellerProduct.mockResolvedValue(product)
    const wrapper = open()
    await wrapper.get('#edit-name-p-1').setValue(' New name ')
    await wrapper.get('#edit-price-s-1').setValue('1300.25')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(editSellerProduct).toHaveBeenCalledWith({
      productId: 'p-1',
      version: 3,
      name: 'New name',
      description: 'Old text',
      categoryId: 'c-1',
      skus: [{ id: 's-1', priceSatang: 130025 }],
    })
    expect(wrapper.emitted('saved')).toHaveLength(1)
  })

  it('offers the latest version when someone else changed the product', async () => {
    editSellerProduct.mockRejectedValue(
      new AppError({ message: 'Someone else changed this product.', code: 'product_changed' }),
    )
    const wrapper = open()
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(wrapper.get('[role=alert]').text()).toContain('Someone else changed this product.')
    expect(wrapper.emitted('saved')).toBeUndefined()
    await wrapper.get('[role=alert] button').trigger('click')
    expect(wrapper.emitted('reload')).toHaveLength(1)
  })
})
