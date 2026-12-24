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

export interface AuthRepository {
  registerCustomer(input: RegisterCustomerInput): Promise<AuthSession>
  login(input: LoginInput): Promise<AuthSession>
  logout(): Promise<void>
  getCurrentUser(): Promise<User>
  hasStoredSession(): boolean
  clearLocalSession(): void
}
