import type { AuthSession, User } from '../entities/user'

export interface RegisterCustomerInput {
  readonly email: string
  readonly fullName: string
  readonly password: string
}

export interface LoginInput {
  readonly email: string
  readonly password: string
}

export interface ChangePasswordInput {
  readonly currentPassword: string
  readonly newPassword: string
}

export interface AuthRepository {
  registerCustomer(input: RegisterCustomerInput): Promise<AuthSession>
  login(input: LoginInput): Promise<AuthSession>
  logout(): Promise<void>
  /** Signs out every other device; this one stays signed in. */
  changePassword(input: ChangePasswordInput): Promise<void>
  getCurrentUser(): Promise<User>
  hasStoredSession(): boolean
  clearLocalSession(): void
}
