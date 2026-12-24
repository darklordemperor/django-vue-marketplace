import type { ApplyVendorInput, VendorReviewAction, VendorStore } from '../entities/vendor'
import type { VendorRepository } from '../repositories/vendor-repository'

export class ApplyVendorStoreUseCase {
  private readonly repo: VendorRepository

  constructor(repo: VendorRepository) {
    this.repo = repo
  }

  execute(input: ApplyVendorInput): Promise<VendorStore> {
    return this.repo.applyForStore({
      storeName: input.storeName.trim(),
      slug: input.slug?.trim() || undefined,
      description: input.description.trim(),
    })
  }
}

export class ReviewVendorStoreUseCase {
  private readonly repo: VendorRepository

  constructor(repo: VendorRepository) {
    this.repo = repo
  }

  execute(storeId: string, action: VendorReviewAction, reason = ''): Promise<VendorStore> {
    return this.repo.reviewStore(storeId, action, reason.trim())
  }
}
