export interface TokenPairSnapshot {
  readonly accessToken: string
  readonly refreshToken: string
}

export interface TokenStorage {
  getAccessToken(): string | null
  getRefreshToken(): string | null
  setTokens(tokens: TokenPairSnapshot): void
  clear(): void
}

const ACCESS_KEY = 'dvm_access_token'
const REFRESH_KEY = 'dvm_refresh_token'

export class BrowserTokenStorage implements TokenStorage {
  getAccessToken(): string | null {
    return localStorage.getItem(ACCESS_KEY)
  }

  getRefreshToken(): string | null {
    return localStorage.getItem(REFRESH_KEY)
  }

  setTokens(tokens: TokenPairSnapshot): void {
    localStorage.setItem(ACCESS_KEY, tokens.accessToken)
    localStorage.setItem(REFRESH_KEY, tokens.refreshToken)
  }

  clear(): void {
    localStorage.removeItem(ACCESS_KEY)
    localStorage.removeItem(REFRESH_KEY)
  }
}
