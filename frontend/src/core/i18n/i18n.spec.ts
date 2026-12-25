import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { initLocaleFromPreference, t, tLabel, tMessage, useLocale } from '.'
import { serverMessages, th } from './th'

const placeholders = (text: string) => [...text.matchAll(/\{\w+\}/g)].map(String).sort()

describe('Thai / English switch', () => {
  beforeEach(() => localStorage.clear())
  afterEach(() => useLocale().setLocale('en'))

  it('starts in English, switches to Thai and remembers it', () => {
    expect(initLocaleFromPreference()).toBe('en')
    expect(t('Add to Cart')).toBe('Add to Cart')

    useLocale().toggleLocale()
    expect(t('Add to Cart')).toBe('เพิ่มลงตะกร้า')
    expect(document.documentElement.lang).toBe('th')

    expect(initLocaleFromPreference()).toBe('th')
  })

  it('fills values into the text', () => {
    expect(t('Only {availableQty} left in stock', { availableQty: 2 })).toBe('Only 2 left in stock')
    useLocale().setLocale('th')
    expect(t('Only {availableQty} left in stock', { availableQty: 2 })).toBe('เหลือเพียง 2 ชิ้น')
  })

  it('translates server sentences and codes, and leaves unknown ones as they came', () => {
    expect(tMessage("Coupon 'SAVE10' has expired.")).toBe("Coupon 'SAVE10' has expired.")
    expect(tLabel('pending_payment')).toBe('pending payment')

    useLocale().setLocale('th')
    expect(tMessage("Coupon 'SAVE10' has expired.")).toBe("คูปอง 'SAVE10' หมดอายุแล้ว")
    expect(tMessage("Cannot cancel order in status 'refunded'.")).toContain('คืนเงินแล้ว')
    expect(tMessage('Studio One: ORD-1 is shipped')).toBe('Studio One: ORD-1 กำลังจัดส่ง')
    expect(tMessage('Something new.')).toBe('Something new.')
    expect(tLabel('brand_new_status')).toBe('brand new status')
  })

  it('keeps every value in every translation', () => {
    const broken = [...Object.entries(th), ...Object.entries(serverMessages)]
      .filter(([english]) => english !== 'The password is too similar to the {field}.')
      .filter(([english, thai]) => String(placeholders(english)) !== String(placeholders(thai)))
    expect(broken).toEqual([])
  })
})
