export const CONTACT_METHOD_LABELS = {
  phone: 'Звонок',
  whatsapp: 'WhatsApp',
  telegram: 'Telegram',
}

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
  message: '',
}

export const STORAGE_KEYS = {
  draft: 'leadDraft',
  session: 'leadSession',
}
