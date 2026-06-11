// Код страны по умолчанию для сборки телефона в E.164 и подписи в UI.
// Текущий рынок — Украина (+380); подтверждено тестами LeadForm/utils.
export const PHONE_COUNTRY = {
  iso: 'UA',
  dialCode: '+380',
}

// Реальный адрес политики конфиденциальности вместо заглушки "#" (BUG-10).
export const PRIVACY_POLICY_URL = '/privacy-policy'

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
  object_type: '',
  area: '',
  interest: [],
  message: '',
}

export const STORAGE_KEYS = {
  draft: 'leadDraft',
  session: 'leadSession',
}
