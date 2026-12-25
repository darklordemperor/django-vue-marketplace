import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { createAppDependencies, setContainerForTests } from '@/core/di/container'
import { appRoutes } from '@/core/router'
import { registerAuthGuards } from '@/core/router/guards'
import type { User } from '@/features/auth/domain/entities/user'
import type { AuthRepository } from '@/features/auth/domain/repositories/auth-repository'

function buildStubRepo(activeUser: User | null): AuthRepository {
  return {
    registerCustomer: async () => {
      throw new Error('not used')
    },
    login: async () => {
      throw new Error('not used')
    },
    logout: async () => {},
    changePassword: async () => {},
    getCurrentUser: async () => {
      if (!activeUser) {
        throw new Error('unauthenticated')
      }
      return activeUser
    },
    hasStoredSession: () => activeUser !== null,
    clearLocalSession: () => {},
  }
}

describe('RBAC Router Navigation Guards', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
  })

  it('redirects unauthenticated visitors from /seller to /auth/login with redirect query', async () => {
    setContainerForTests(createAppDependencies({ authRepository: buildStubRepo(null) }))
    const router = createRouter({ history: createMemoryHistory(), routes: appRoutes })
    registerAuthGuards(router)

    await router.push('/seller')
    expect(router.currentRoute.value.path).toBe('/auth/login')
    expect(router.currentRoute.value.query.redirect).toBe('/seller')
  })

  it('redirects authenticated customer away from /seller to /forbidden', async () => {
    setContainerForTests(
      createAppDependencies({
        authRepository: buildStubRepo({
          id: '1',
          email: 'buyer@shop.local',
          fullName: 'Buyer',
          role: 'customer',
          isActive: true,
          createdAt: '2026-12-23T05:00:00Z',
          isEmailVerified: true,
        }),
      }),
    )
    const router = createRouter({ history: createMemoryHistory(), routes: appRoutes })
    registerAuthGuards(router)

    await router.push('/seller')
    expect(router.currentRoute.value.path).toBe('/forbidden')
  })

  it('allows authenticated seller into /seller and blocks /admin', async () => {
    setContainerForTests(
      createAppDependencies({
        authRepository: buildStubRepo({
          id: '2',
          email: 'seller@shop.local',
          fullName: 'Seller',
          role: 'seller',
          isActive: true,
          createdAt: '2026-12-23T05:00:00Z',
          isEmailVerified: true,
        }),
      }),
    )
    const router = createRouter({ history: createMemoryHistory(), routes: appRoutes })
    registerAuthGuards(router)

    await router.push('/seller')
    expect(router.currentRoute.value.path).toBe('/seller')

    await router.push('/admin')
    expect(router.currentRoute.value.path).toBe('/forbidden')
  })

  it('gracefully redirects browser popstate (rollback URL) after role switch to / instead of 403', async () => {
    setContainerForTests(
      createAppDependencies({
        authRepository: buildStubRepo({
          id: '3',
          email: 'admin@shop.local',
          fullName: 'Platform Admin',
          role: 'admin',
          isActive: true,
          createdAt: '2026-12-23T05:00:00Z',
          isEmailVerified: true,
        }),
      }),
    )
    const router = createRouter({ history: createMemoryHistory(), routes: appRoutes })
    registerAuthGuards(router)

    await router.push('/admin')
    expect(router.currentRoute.value.path).toBe('/admin')

    // Simulate browser Back/popstate rolling back onto a previous session's /seller URL
    window.dispatchEvent(new PopStateEvent('popstate'))
    await router.push('/seller')

    expect(router.currentRoute.value.path).toBe('/')
  })
})
