import type { AuthSession } from '../entities/user'
import type { AuthRepository, RegisterCustomerInput } from '../repositories/auth-repository'

export class RegisterCustomerUseCase {
  private readonly authRepo: AuthRepository

  constructor(authRepo: AuthRepository) {
    this.authRepo = authRepo
  }

  async execute(input: RegisterCustomerInput): Promise<AuthSession> {
    return this.authRepo.registerCustomer({
      email: input.email.trim().toLowerCase(),
      fullName: input.fullName.trim(),
      password: input.password,
    })
  }
}
