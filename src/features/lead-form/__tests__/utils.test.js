import { describe, expect, it } from 'vitest'
import { buildE164Phone, isValidEmail } from '../utils'

describe('buildE164Phone', () => {
  it('prefixes a local Ukrainian number with +380 (BUG-02/05)', () => {
    expect(buildE164Phone('888123456')).toBe('+380888123456')
  })

  it('drops a leading zero before adding the country code', () => {
    expect(buildE164Phone('0888123456')).toBe('+380888123456')
  })

  it('strips separators typed by the user', () => {
    expect(buildE164Phone('88 (812) 34-56')).toBe('+380888123456')
  })

  it('keeps an already international number that starts with +', () => {
    expect(buildE164Phone('+380 888 123 456')).toBe('+380888123456')
  })

  it('treats a 00 prefix as an international call prefix', () => {
    expect(buildE164Phone('00380888123456')).toBe('+380888123456')
  })

  it('does not double the country code if already present', () => {
    expect(buildE164Phone('380888123456')).toBe('+380888123456')
  })

  it('returns an empty string for empty input', () => {
    expect(buildE164Phone('')).toBe('')
    expect(buildE164Phone('   ')).toBe('')
  })
})

describe('isValidEmail', () => {
  it('accepts a well-formed address', () => {
    expect(isValidEmail('name@example.com')).toBe(true)
  })

  it('rejects garbage input (BUG-07)', () => {
    expect(isValidEmail('aaa')).toBe(false)
    expect(isValidEmail('a@b')).toBe(false)
    expect(isValidEmail('')).toBe(false)
  })
})
