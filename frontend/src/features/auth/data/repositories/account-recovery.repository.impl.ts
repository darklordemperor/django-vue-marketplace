import type { HttpClient } from '@/core/http/http-client'
import type { AccountRecoveryRepository } from '../../domain/repositories/account-recovery-repository'

export class AccountRecoveryRepositoryImpl implements AccountRecoveryRepository {
  private readonly http: HttpClient

  constructor(http: HttpClient) {
    this.http = http
  }

  async requestPasswordReset(email: string): Promise<void> {
    await this.http.request<void>('/auth/password-reset/', {
      method: 'POST',
      body: { email },
      skipAuth: true,
    })
  }

  async resetPassword(token: string, newPassword: string): Promise<void> {
    await this.http.request<void>('/auth/password-reset/confirm/', {
      method: 'POST',
      body: { token, new_password: newPassword },
      skipAuth: true,
    })
  }

  async verifyEmail(token: string): Promise<void> {
    await this.http.request<void>('/auth/email/verify/', {
      method: 'POST',
      body: { token },
      skipAuth: true,
    })
  }

  async resendVerificationEmail(): Promise<void> {
    await this.http.request<void>('/auth/email/resend/', { method: 'POST' })
  }
}
