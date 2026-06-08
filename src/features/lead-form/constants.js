export const CONTACT_METHOD_LABELS = {
  phone: 'Звонок',
  whatsapp: 'WhatsApp',
  telegram: 'Telegram',
}

// Бренд «Болгарский дом» → код страны Болгарии. Используется и как подпись
// в UI, и как источник префикса при сборке номера в E.164 (см. BUG-02/05).
export const PHONE_COUNTRY = {
  iso: 'UA',
  dialCode: '+380',
}

// Реальный адрес политики конфиденциальности вместо заглушки "#" (BUG-10).
export const PRIVACY_POLICY_URL = '/privacy-policy'

export const REQUEST_PURPOSE_LABELS = {
  viewing: 'Просмотр апартаментов',
  consultation: 'Консультация',
  buy: 'Покупка',
  sell: 'Продажа',
  other: 'Другое',
}

export const REQUEST_PURPOSE_OPTIONS = Object.entries(REQUEST_PURPOSE_LABELS).map(
  ([id, label]) => ({ id, label }),
)

export const FORM_COLORS = {
  modalBg: '#151e2f',
  borderLight: '#2a3446',
  inputBorder: '#3e4a5d',
  gold: '#d4b465',
  greenStatus: '#4ade80',
  error: '#ff6b6b',
}

export const EMPTY_FORM_DATA = {
  name: '',
  phone: '',
  email: '',
  company: '',
  budget: '',
  message: '',
}

export const STORAGE_KEYS = {
  draft: 'leadDraft',
  session: 'leadSession',
}
