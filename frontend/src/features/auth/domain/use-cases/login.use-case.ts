import type { AuthSession } from '../entities/user'
import type { AuthRepository, LoginInput } from '../repositories/auth-repository'

export class LoginUseCase {
  private readonly authRepo: AuthRepository

  constructor(authRepo: AuthRepository) {
    this.authRepo = authRepo
  }

  async execute(input: LoginInput): Promise<AuthSession> {
    return this.authRepo.login({
      email: input.email.trim().toLowerCase(),
      password: input.password,
    })
  }
}
