import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it } from 'vitest'
import { createAppDependencies, setContainerForTests } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import type { AuthSession, User, UserRole } from '../../domain/entities/user'
import type {
  AuthRepository,
  LoginInput,
  RegisterCustomerInput,
} from '../../domain/repositories/auth-repository'
import { useAuthStore } from './auth.store'

class FakeAuthRepository implements AuthRepository {
  public storedUser: User | null = null
  public failNextWith: AppError | null = null

  async registerCustomer(input: RegisterCustomerInput): Promise<AuthSession> {
    if (this.failNextWith) {
      const err = this.failNextWith
      this.failNextWith = null
      throw err
    }
    const user: User = {
      id: '0195b8e0-0000-7000-8000-000000000001',
      email: input.email,
      fullName: input.fullName,
      role: 'customer',
      isActive: true,
      createdAt: '2026-12-23T05:00:00Z',
      isEmailVerified: true,
    }
    this.storedUser = user
    return { user, accessToken: 'access-1', refreshToken: 'refresh-1' }
  }

  async login(input: LoginInput): Promise<AuthSession> {
    if (this.failNextWith) {
      const err = this.failNextWith
      this.failNextWith = null
      throw err
    }
    const role: UserRole = input.email.startsWith('seller') ? 'seller' : 'customer'
    const user: User = {
      id: '0195b8e0-0000-7000-8000-000000000002',
      email: input.email,
      fullName: 'Test Actor',
      role,
      isActive: true,
      createdAt: '2026-12-23T05:00:00Z',
      isEmailVerified: true,
    }
    this.storedUser = user
    return { user, accessToken: 'access-2', refreshToken: 'refresh-2' }
  }

  async logout(): Promise<void> {
    this.storedUser = null
  }

  async changePassword(): Promise<void> {}

  async getCurrentUser(): Promise<User> {
    if (!this.storedUser) {
      throw new AppError({ code: 'http_401', message: 'Unauthorized', status: 401 })
    }
    return this.storedUser
  }

  hasStoredSession(): boolean {
    return this.storedUser !== null
  }

  clearLocalSession(): void {
    this.storedUser = null
  }
}

describe('useAuthStore (Clean Architecture Presentation -> UseCase -> RepoPort)', () => {
  let fakeRepo: FakeAuthRepository

  beforeEach(() => {
    setActivePinia(createPinia())
    fakeRepo = new FakeAuthRepository()
    setContainerForTests(createAppDependencies({ authRepository: fakeRepo }))
  })

  it('normalizes email via RegisterCustomerUseCase and populates currentUser', async () => {
    const store = useAuthStore()
    const ok = await store.register({
      email: '  NewBuyer@Shop.Local ',
      fullName: '  Nattapong Buyer ',
      password: 'Password123!',
    })

    expect(ok).toBe(true)
    expect(store.isAuthenticated).toBe(true)
    expect(store.currentUser?.email).toBe('newbuyer@shop.local')
    expect(store.currentUser?.fullName).toBe('Nattapong Buyer')
    expect(store.userRole).toBe('customer')
  })

  it('captures structured AppError message and fieldErrors on duplicate registration', async () => {
    const store = useAuthStore()
    fakeRepo.failNextWith = new AppError({
      status: 409,
      code: 'email_already_registered',
      message: 'An account with this email already exists.',
      fieldErrors: { email: ['Email already registered'] },
    })

    const ok = await store.register({
      email: 'dup@shop.local',
      fullName: 'Dup User',
      password: 'Password123!',
    })

    expect(ok).toBe(false)
    expect(store.isAuthenticated).toBe(false)
    expect(store.errorMessage).toBe('An account with this email already exists.')
    expect(store.fieldErrors.email?.[0]).toBe('Email already registered')
  })

  it('clears session state on logout', async () => {
    const store = useAuthStore()
    await store.login({ email: 'seller@shop.local', password: 'Password123!' })
    expect(store.hasRole(['seller'])).toBe(true)

    await store.logout()
    expect(store.isAuthenticated).toBe(false)
    expect(store.currentUser).toBeNull()
  })
})
