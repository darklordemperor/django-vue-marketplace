import type { UserRole } from '../../domain/entities/user'

export interface RegisterCustomerRequestDto {
  email: string
  full_name: string
  password: string
}

export interface LoginRequestDto {
  email: string
  password: string
}

export interface ChangePasswordRequestDto {
  current_password: string
  new_password: string
}

export interface UserProfileResponseDto {
  id: string
  email: string
  full_name: string
  role: UserRole
  is_active: boolean
  created_at: string
  is_email_verified: boolean
}

export interface AuthTokensResponseDto {
  access_token: string
  refresh_token: string
}

export interface AuthSessionResponseDto {
  user: UserProfileResponseDto
  tokens: AuthTokensResponseDto
}
