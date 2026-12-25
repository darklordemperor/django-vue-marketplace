import type { TokenStorage } from '@/core/http/token-storage'
import type { AuthSession, User } from '../../domain/entities/user'
import type {
  AuthRepository,
  ChangePasswordInput,
  LoginInput,
  RegisterCustomerInput,
} from '../../domain/repositories/auth-repository'
import type { AuthApiDataSource } from '../datasources/auth-api.datasource'
import { AuthMapper } from '../mappers/auth.mapper'

export class AuthRepositoryImpl implements AuthRepository {
  private readonly api: AuthApiDataSource
  private readonly tokenStorage: TokenStorage

  constructor(api: AuthApiDataSource, tokenStorage: TokenStorage) {
    this.api = api
    this.tokenStorage = tokenStorage
  }

  async registerCustomer(input: RegisterCustomerInput): Promise<AuthSession> {
    const dto = await this.api.register({
      email: input.email,
      full_name: input.fullName,
      password: input.password,
    })
    const session = AuthMapper.toAuthSession(dto)
    this.tokenStorage.setTokens({
      accessToken: session.accessToken,
      refreshToken: session.refreshToken,
    })
    return session
  }

  async login(input: LoginInput): Promise<AuthSession> {
    const dto = await this.api.login({
      email: input.email,
      password: input.password,
    })
    const session = AuthMapper.toAuthSession(dto)
    this.tokenStorage.setTokens({
      accessToken: session.accessToken,
      refreshToken: session.refreshToken,
    })
    return session
  }

  async logout(): Promise<void> {
    const refreshToken = this.tokenStorage.getRefreshToken()
    try {
      if (refreshToken) {
        await this.api.logout(refreshToken)
      }
    } finally {
      this.tokenStorage.clear()
    }
  }

  async changePassword(input: ChangePasswordInput): Promise<void> {
    const tokens = await this.api.changePassword({
      current_password: input.currentPassword,
      new_password: input.newPassword,
    })
    this.tokenStorage.setTokens({
      accessToken: tokens.access_token,
      refreshToken: tokens.refresh_token,
    })
  }

  async getCurrentUser(): Promise<User> {
    const dto = await this.api.fetchMe()
    return AuthMapper.toUserEntity(dto)
  }

  hasStoredSession(): boolean {
    return Boolean(this.tokenStorage.getAccessToken() || this.tokenStorage.getRefreshToken())
  }

  clearLocalSession(): void {
    this.tokenStorage.clear()
  }
}
