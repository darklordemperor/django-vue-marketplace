import type { CreateSavedAddressInput, SavedShippingAddress } from '../entities/address'

export interface AddressRepository {
  listAddresses(): Promise<readonly SavedShippingAddress[]>
  createAddress(input: CreateSavedAddressInput): Promise<SavedShippingAddress>
  setDefaultAddress(addressId: string): Promise<SavedShippingAddress>
  deleteAddress(addressId: string): Promise<void>
}
