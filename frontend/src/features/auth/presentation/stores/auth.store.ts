import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import type { User, UserRole } from '../../domain/entities/user'
import type { LoginInput, RegisterCustomerInput } from '../../domain/repositories/auth-repository'

const MANUAL_LOGOUT_SESSION_KEY = 'dvm_manual_logout'

export const useAuthStore = defineStore('auth', () => {
  const currentUser = ref<User | null>(null)
  const isInitialized = ref(false)
  const isLoading = ref(false)
  const errorMessage = ref<string | null>(null)
  const fieldErrors = ref<Record<string, readonly string[]>>({})

  const isAuthenticated = computed(() => currentUser.value !== null)
  const userRole = computed<UserRole | null>(() => currentUser.value?.role ?? null)

  function hasRole(allowedRoles: readonly UserRole[]): boolean {
    if (!currentUser.value) {
      return false
    }
    return allowedRoles.includes(currentUser.value.role)
  }

  function clearErrors(): void {
    errorMessage.value = null
    fieldErrors.value = {}
  }

  function captureError(err: unknown): void {
    if (err instanceof AppError) {
      errorMessage.value = err.message
      fieldErrors.value = err.fieldErrors
    } else {
      errorMessage.value = 'An unexpected error occurred.'
      fieldErrors.value = {}
    }
  }

  async function initializeSession(): Promise<void> {
    if (isInitialized.value) {
      return
    }
    isLoading.value = true
    try {
      const { restoreSessionUseCase, loginUseCase } = getContainer()
      let restored = await restoreSessionUseCase.execute()

      const autoEmail = import.meta.env.VITE_DEV_AUTO_LOGIN_EMAIL as string | undefined
      const autoPassword = import.meta.env.VITE_DEV_AUTO_LOGIN_PASSWORD as string | undefined
      const wasManuallyLoggedOut =
        typeof sessionStorage !== 'undefined' &&
        sessionStorage.getItem(MANUAL_LOGOUT_SESSION_KEY) === '1'

      if (
        !restored &&
        import.meta.env.DEV &&
        import.meta.env.MODE !== 'test' &&
        !wasManuallyLoggedOut &&
        autoEmail &&
        autoPassword
      ) {
        try {
          const autoSession = await loginUseCase.execute({
            email: autoEmail,
            password: autoPassword,
          })
          restored = autoSession.user
        } catch {
          // Leave as guest if demo user is not seeded yet
        }
      }

      currentUser.value = restored
    } finally {
      isInitialized.value = true
      isLoading.value = false
    }
  }

  /** Reloads the profile after something outside the store changed it. */
  async function refreshCurrentUser(): Promise<void> {
    currentUser.value = await getContainer().restoreSessionUseCase.execute()
  }

  async function register(input: RegisterCustomerInput): Promise<boolean> {
    isLoading.value = true
    clearErrors()
    try {
      const { registerCustomerUseCase } = getContainer()
      const session = await registerCustomerUseCase.execute(input)
      if (typeof sessionStorage !== 'undefined') {
        sessionStorage.removeItem(MANUAL_LOGOUT_SESSION_KEY)
      }
      currentUser.value = session.user
      isInitialized.value = true
      return true
    } catch (err) {
      captureError(err)
      return false
    } finally {
      isLoading.value = false
    }
  }

  async function login(input: LoginInput): Promise<boolean> {
    isLoading.value = true
    clearErrors()
    try {
      const { loginUseCase } = getContainer()
      const session = await loginUseCase.execute(input)
      if (typeof sessionStorage !== 'undefined') {
        sessionStorage.removeItem(MANUAL_LOGOUT_SESSION_KEY)
      }
      currentUser.value = session.user
      isInitialized.value = true
      return true
    } catch (err) {
      captureError(err)
      return false
    } finally {
      isLoading.value = false
    }
  }

  async function logout(): Promise<void> {
    isLoading.value = true
    clearErrors()
    try {
      if (typeof sessionStorage !== 'undefined') {
        sessionStorage.setItem(MANUAL_LOGOUT_SESSION_KEY, '1')
      }
      const { logoutUseCase } = getContainer()
      await logoutUseCase.execute()
    } finally {
      currentUser.value = null
      isLoading.value = false
    }
  }

  return {
    currentUser,
    isInitialized,
    isLoading,
    errorMessage,
    fieldErrors,
    isAuthenticated,
    userRole,
    hasRole,
    clearErrors,
    initializeSession,
    refreshCurrentUser,
    register,
    login,
    logout,
  }
})
