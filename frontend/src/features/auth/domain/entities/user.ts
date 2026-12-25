export type UserRole = 'customer' | 'seller' | 'staff' | 'admin'

export interface User {
  readonly id: string
  readonly email: string
  readonly fullName: string
  readonly role: UserRole
  readonly isActive: boolean
  readonly createdAt: string
  readonly isEmailVerified: boolean
}

export interface AuthSession {
  readonly user: User
  readonly accessToken: string
  readonly refreshToken: string
}
