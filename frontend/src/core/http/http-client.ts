import { AppError } from '@/core/error/app-error'
import type { TokenStorage } from '@/core/http/token-storage'

interface DjangoErrorEnvelope {
  error?: {
    code?: string
    message?: string
    details?: Record<string, unknown>
  }
}

interface RefreshResponseWire {
  access_token: string
  refresh_token: string
}

export interface HttpRequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  skipAuth?: boolean
}

/**
 * Typed HTTP transport client with automatic Bearer injection and
 * single-flight 401 refresh-token rotation.
 */
export class HttpClient {
  private refreshPromise: Promise<boolean> | null = null
  private readonly baseUrl: string
  private readonly tokenStorage: TokenStorage

  constructor(params: { baseUrl: string; tokenStorage: TokenStorage }) {
    this.baseUrl = params.baseUrl.replace(/\/+$/, '')
    this.tokenStorage = params.tokenStorage
  }

  async request<TDto>(path: string, options: HttpRequestOptions = {}): Promise<TDto> {
    return this.executeRequest<TDto>(path, options, true)
  }

  /**
   * Reads server-sent events until the server ends the stream or `signal` stops it.
   * Resolves to true when at least one event came, so false means "no live updates here".
   */
  async listen(path: string, onEvent: () => void, signal: AbortSignal): Promise<boolean> {
    const open = () =>
      fetch(`${this.baseUrl}${path}`, {
        headers: {
          Accept: 'text/event-stream',
          Authorization: `Bearer ${this.tokenStorage.getAccessToken() ?? ''}`,
        },
        signal,
      })
    let response = await open()
    if (response.status === 401 && (await this.tryRefreshOnce())) {
      response = await open()
    }
    if (response.status !== 200 || !response.body) return false

    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let unfinishedLine = ''
    let hasEvents = false
    for (;;) {
      const { done, value } = await reader.read()
      if (done) return hasEvents
      const lines = (unfinishedLine + decoder.decode(value, { stream: true })).split('\n')
      unfinishedLine = lines.pop() ?? ''
      // Lines that start with ":" only keep the connection alive
      if (lines.some((line) => line.startsWith('data:'))) {
        hasEvents = true
        onEvent()
      }
    }
  }

  private async executeRequest<TDto>(
    path: string,
    options: HttpRequestOptions,
    allowRefreshRetry: boolean,
  ): Promise<TDto> {
    const isFormData = typeof FormData !== 'undefined' && options.body instanceof FormData
    const headers: Record<string, string> = {
      Accept: 'application/json',
    }
    if (options.body !== undefined && !isFormData) {
      headers['Content-Type'] = 'application/json'
    }
    if (!options.skipAuth) {
      const access = this.tokenStorage.getAccessToken()
      if (access) {
        headers.Authorization = `Bearer ${access}`
      }
    }

    const normalizedPath = path.startsWith('/') ? path : `/${path}`
    let response: Response
    try {
      response = await fetch(`${this.baseUrl}${normalizedPath}`, {
        method: options.method ?? 'GET',
        headers,
        body:
          options.body === undefined
            ? undefined
            : isFormData
              ? (options.body as FormData)
              : JSON.stringify(options.body),
      })
    } catch {
      throw new AppError({
        code: 'network_error',
        message: 'Unable to reach the marketplace API server.',
        status: 0,
      })
    }

    if (response.status === 401 && !options.skipAuth && allowRefreshRetry) {
      const refreshed = await this.tryRefreshOnce()
      if (refreshed) {
        return this.executeRequest<TDto>(path, options, false)
      }
      this.tokenStorage.clear()
    }

    if (response.status === 204) {
      return undefined as TDto
    }

    const rawBody: unknown = await response.json().catch(() => null)
    if (!response.ok) {
      throw this.toAppError(response.status, rawBody)
    }

    return rawBody as TDto
  }

  private async tryRefreshOnce(): Promise<boolean> {
    const refreshToken = this.tokenStorage.getRefreshToken()
    if (!refreshToken) {
      return false
    }
    if (!this.refreshPromise) {
      this.refreshPromise = this.performRefresh(refreshToken).finally(() => {
        this.refreshPromise = null
      })
    }
    return this.refreshPromise
  }

  private async performRefresh(refreshToken: string): Promise<boolean> {
    try {
      const res = await fetch(`${this.baseUrl}/auth/refresh/`, {
        method: 'POST',
        headers: {
          Accept: 'application/json',
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ refresh_token: refreshToken }),
      })
      if (!res.ok) {
        return false
      }
      const data = (await res.json()) as RefreshResponseWire
      this.tokenStorage.setTokens({
        accessToken: data.access_token,
        refreshToken: data.refresh_token,
      })
      return true
    } catch {
      return false
    }
  }

  private toAppError(status: number, rawBody: unknown): AppError {
    const envelope = (rawBody ?? {}) as DjangoErrorEnvelope
    const errNode = envelope.error
    const fieldErrors: Record<string, readonly string[]> = {}

    if (errNode?.details && typeof errNode.details === 'object') {
      for (const [key, val] of Object.entries(errNode.details)) {
        if (Array.isArray(val)) {
          fieldErrors[key] = val.map((item) => String(item))
        } else if (typeof val === 'string') {
          fieldErrors[key] = [val]
        }
      }
    }

    return new AppError({
      status,
      code: errNode?.code ?? `http_${status}`,
      message: errNode?.message ?? `Request failed with status ${status}.`,
      fieldErrors,
    })
  }
}
