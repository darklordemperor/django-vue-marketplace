/** Emailed links carry their token after "#", so it is never sent to a server by accident. */
export function readLinkToken(hash: string): string {
  return new URLSearchParams(hash.replace(/^#/, '')).get('token') ?? ''
}
