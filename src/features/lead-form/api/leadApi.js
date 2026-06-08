const API_ENDPOINTS = {
  submit: '/api/leads',
  draft: '/api/leads/draft',
}

// X-API-Key is required for POST /leads (not for /leads/draft — beacon-compatible).
// In local dev the key is proxied through Vite; in production set VITE_FORM_API_KEY.
const getApiKey = () => import.meta.env?.VITE_FORM_API_KEY || ''

const postLead = async (endpoint, payload, { keepalive = false, withApiKey = false } = {}) => {
  const headers = { 'Content-Type': 'application/json' }
  if (withApiKey) {
    const key = getApiKey()
    if (key) headers['X-API-Key'] = key
  }

  const response = await fetch(endpoint, {
    method: 'POST',
    headers,
    body: JSON.stringify(payload),
    keepalive,
  })

  const responseBody = await response.json().catch(() => null)
  if (!response.ok) {
    const detail =
      responseBody?.message ||
      (Array.isArray(responseBody?.detail)
        ? responseBody.detail.map((e) => e.msg).join(', ')
        : responseBody?.detail) ||
      'Запрос отклонён сервером.'
    const error = new Error(detail)
    error.response = { status: response.status, body: responseBody }
    throw error
  }

  return responseBody
}

export const submitLead = (payload) => postLead(API_ENDPOINTS.submit, payload, { withApiKey: true })

export const saveDraftLead = (payload, options) => postLead(API_ENDPOINTS.draft, payload, options)

export const sendDraftBeacon = (payload) => {
  const bodyString = JSON.stringify(payload)
  const blob = new Blob([bodyString], { type: 'application/json' })
  return navigator.sendBeacon(API_ENDPOINTS.draft, blob)
}
