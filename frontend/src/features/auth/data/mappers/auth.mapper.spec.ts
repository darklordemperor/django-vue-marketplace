import { describe, expect, it } from 'vitest'
import { AuthMapper } from './auth.mapper'

describe('AuthMapper', () => {
  it('maps snake_case DRF session DTOs into camelCase Domain Entities', () => {
    const session = AuthMapper.toAuthSession({
      user: {
        id: '0195b8e0-1234-7000-8000-000000000001',
        email: 'seller@shop.local',
        full_name: 'Apirat Seller',
        role: 'seller',
        is_active: true,
        created_at: '2026-12-23T04:00:00Z',
        is_email_verified: true,
      },
      tokens: {
        access_token: 'jwt-access',
        refresh_token: 'jwt-refresh',
      },
    })

    expect(session).toEqual({
      user: {
        id: '0195b8e0-1234-7000-8000-000000000001',
        email: 'seller@shop.local',
        fullName: 'Apirat Seller',
        role: 'seller',
        isActive: true,
        createdAt: '2026-12-23T04:00:00Z',
        isEmailVerified: true,
      },
      accessToken: 'jwt-access',
      refreshToken: 'jwt-refresh',
    })
  })
})
