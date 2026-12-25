import type {
  ApplyVendorInput,
  EditStoreInput,
  PublicVendorStore,
  VendorReviewAction,
  VendorStatus,
  VendorStore,
} from '../entities/vendor'

export interface VendorRepository {
  applyForStore(input: ApplyVendorInput): Promise<VendorStore>
  getMyStore(): Promise<VendorStore | null>
  editMyStore(input: EditStoreInput): Promise<VendorStore>
  getPublicStoreBySlug(slug: string): Promise<PublicVendorStore>
  listAdminStores(status?: VendorStatus): Promise<readonly VendorStore[]>
  reviewStore(
    storeId: string,
    action: VendorReviewAction,
    reason?: string,
  ): Promise<VendorStore>
}
