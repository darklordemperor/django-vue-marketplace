import type { AuthSession, User } from '../../domain/entities/user'
import type { AuthSessionResponseDto, UserProfileResponseDto } from '../dto/auth.dto'

export const AuthMapper = {
  toUserEntity(dto: UserProfileResponseDto): User {
    return {
      id: dto.id,
      email: dto.email,
      fullName: dto.full_name,
      role: dto.role,
      isActive: dto.is_active,
      createdAt: dto.created_at,
      isEmailVerified: dto.is_email_verified,
    }
  },

  toAuthSession(dto: AuthSessionResponseDto): AuthSession {
    return {
      user: AuthMapper.toUserEntity(dto.user),
      accessToken: dto.tokens.access_token,
      refreshToken: dto.tokens.refresh_token,
    }
  },
}
