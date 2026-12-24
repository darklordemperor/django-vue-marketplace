export interface SavedShippingAddress {
  readonly id: string
  readonly label: string
  readonly recipientName: string
  readonly phone: string
  readonly addressLine: string
  readonly district: string
  readonly province: string
  readonly postalCode: string
  readonly isDefault: boolean
  readonly createdAt: string
  readonly updatedAt: string
}

export interface CreateSavedAddressInput {
  readonly label: string
  readonly recipientName: string
  readonly phone: string
  readonly addressLine: string
  readonly district?: string
  readonly province: string
  readonly postalCode: string
  readonly isDefault?: boolean
}
