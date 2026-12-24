import type { User } from '../entities/user'
import type { AuthRepository } from '../repositories/auth-repository'

export class RestoreSessionUseCase {
  private readonly authRepo: AuthRepository

  constructor(authRepo: AuthRepository) {
    this.authRepo = authRepo
  }

  async execute(): Promise<User | null> {
    if (!this.authRepo.hasStoredSession()) {
      return null
    }
    try {
      return await this.authRepo.getCurrentUser()
    } catch {
      this.authRepo.clearLocalSession()
      return null
    }
  }
}
