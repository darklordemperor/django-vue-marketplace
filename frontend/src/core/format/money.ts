/**
 * Pure monetary formatting helpers converting integer satang <-> THB display strings.
 */
export function formatSatangToThb(amountSatang: number): string {
  const baht = amountSatang / 100
  return new Intl.NumberFormat('th-TH', {
    style: 'currency',
    currency: 'THB',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(baht)
}

export function parseThbToSatang(bahtValue: string | number): number {
  const numeric = typeof bahtValue === 'number' ? bahtValue : Number.parseFloat(bahtValue)
  if (!Number.isFinite(numeric) || numeric <= 0) {
    return 0
  }
  return Math.round(numeric * 100)
}
