import { PHONE_COUNTRY } from './constants'

// Простая, но практичная проверка формата e-mail для фронтенда (BUG-07).
// Точную валидацию всё равно должен делать бэкенд; здесь отсекаем явный мусор.
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export const isValidEmail = (email) => EMAIL_PATTERN.test(String(email).trim())

/**
 * Собирает телефон в формат E.164, подставляя код страны бренда (BUG-02/05).
 * - пустой ввод → пустая строка (контакт может быть указан через e-mail);
 * - если пользователь уже ввёл номер с "+" — оставляем как есть (только чистим разделители);
 * - "00359..." трактуем как международный префикс и заменяем на "+";
 * - локальный номер дополняем кодом страны, ведущий 0 отбрасываем.
 */
export const buildE164Phone = (rawPhone, dialCode = PHONE_COUNTRY.dialCode) => {
  const raw = String(rawPhone ?? '').trim()
  if (!raw) return ''

  if (raw.startsWith('+')) {
    return `+${raw.slice(1).replace(/\D/g, '')}`
  }

  let digits = raw.replace(/\D/g, '')
  if (!digits) return ''

  if (digits.startsWith('00')) {
    return `+${digits.slice(2)}`
  }

  const codeDigits = dialCode.replace(/\D/g, '')
  if (digits.startsWith(codeDigits)) {
    return `+${digits}`
  }

  digits = digits.replace(/^0+/, '')
  return `${dialCode}${digits}`
}
