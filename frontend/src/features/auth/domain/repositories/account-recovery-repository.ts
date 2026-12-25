export interface AccountRecoveryRepository {
  /** Succeeds whether or not the account exists, so the page must not claim an email was sent. */
  requestPasswordReset(email: string): Promise<void>
  resetPassword(token: string, newPassword: string): Promise<void>
  verifyEmail(token: string): Promise<void>
  resendVerificationEmail(): Promise<void>
}
