import type { HttpClient } from '@/core/http/http-client'
import type {
  AuthSessionResponseDto,
  AuthTokensResponseDto,
  ChangePasswordRequestDto,
  LoginRequestDto,
  RegisterCustomerRequestDto,
  UserProfileResponseDto,
} from '../dto/auth.dto'

export class AuthApiDataSource {
  private readonly http: HttpClient

  constructor(http: HttpClient) {
    this.http = http
  }

  register(payload: RegisterCustomerRequestDto): Promise<AuthSessionResponseDto> {
    return this.http.request<AuthSessionResponseDto>('/auth/register/', {
      method: 'POST',
      body: payload,
      skipAuth: true,
    })
  }

  login(payload: LoginRequestDto): Promise<AuthSessionResponseDto> {
    return this.http.request<AuthSessionResponseDto>('/auth/login/', {
      method: 'POST',
      body: payload,
      skipAuth: true,
    })
  }

  logout(refreshToken: string): Promise<void> {
    return this.http.request<void>('/auth/logout/', {
      method: 'POST',
      body: { refresh_token: refreshToken },
    })
  }

  changePassword(payload: ChangePasswordRequestDto): Promise<AuthTokensResponseDto> {
    return this.http.request<AuthTokensResponseDto>('/auth/password/change/', {
      method: 'POST',
      body: payload,
    })
  }

  fetchMe(): Promise<UserProfileResponseDto> {
    return this.http.request<UserProfileResponseDto>('/auth/me/')
  }
}
