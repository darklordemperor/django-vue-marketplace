import type { NavigationGuardWithThis, Router } from 'vue-router'
import type { UserRole } from '@/features/auth/domain/entities/user'
import { useAuthStore } from '@/features/auth/presentation/stores/auth.store'

declare module 'vue-router' {
  interface RouteMeta {
    requiresAuth?: boolean
    guestOnly?: boolean
    roles?: readonly UserRole[]
  }
}

export function registerAuthGuards(router: Router): void {
  let pendingPopState = false

  if (typeof window !== 'undefined') {
    window.addEventListener('popstate', () => {
      pendingPopState = true
    })
  }

  const guard: NavigationGuardWithThis<undefined> = async (to) => {
    const isHistoryPop = pendingPopState
    pendingPopState = false

    const authStore = useAuthStore()
    if (!authStore.isInitialized) {
      await authStore.initializeSession()
    }

    if (to.meta.guestOnly && authStore.isAuthenticated) {
      return { path: '/', replace: true }
    }

    const requiredRoles = to.meta.roles
    const needsAuth = Boolean(to.meta.requiresAuth || (requiredRoles && requiredRoles.length > 0))

    if (needsAuth && !authStore.isAuthenticated) {
      return {
        path: '/auth/login',
        query: { redirect: to.fullPath },
        replace: isHistoryPop,
      }
    }

    if (requiredRoles && requiredRoles.length > 0 && !authStore.hasRole(requiredRoles)) {
      // If user pressed Browser Back/Forward onto a portal from an earlier role session,
      // land them cleanly on Storefront Home instead of trapping Back history on 403.
      if (isHistoryPop) {
        return { path: '/', replace: true }
      }
      return {
        path: '/forbidden',
        query: { attempted: to.path },
        replace: true,
      }
    }

    return true
  }

  router.beforeEach(guard)
}
