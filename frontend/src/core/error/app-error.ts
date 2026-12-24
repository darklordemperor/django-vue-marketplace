/**
 * Pure domain-safe error structure shared across features.
 * Data-layer adapters translate raw HTTP envelopes into AppError before propagating upward.
 */
export class AppError extends Error {
  public readonly code: string
  public readonly status: number
  public readonly fieldErrors: Readonly<Record<string, readonly string[]>>

  constructor(params: {
    message: string
    code?: string
    status?: number
    fieldErrors?: Record<string, readonly string[]>
  }) {
    super(params.message)
    this.name = 'AppError'
    this.code = params.code ?? 'unknown_error'
    this.status = params.status ?? 0
    this.fieldErrors = params.fieldErrors ?? {}
  }
}
