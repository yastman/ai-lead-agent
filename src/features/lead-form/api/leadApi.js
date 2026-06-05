const API_ENDPOINTS = {
  submit: '/api/leads',
  draft: '/api/leads/draft',
}

const postLead = async (endpoint, payload, { keepalive = false } = {}) => {
  const response = await fetch(endpoint, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
    keepalive,
  })

  const responseBody = await response.json().catch(() => null)
  if (!response.ok) {
    const detail = responseBody?.message || responseBody?.detail || 'Запрос отклонён сервером.'
    const error = new Error(detail)
    error.response = { status: response.status, body: responseBody }
    throw error
  }

  return responseBody
}

export const submitLead = (payload) => postLead(API_ENDPOINTS.submit, payload)

export const saveDraftLead = (payload, options) => postLead(API_ENDPOINTS.draft, payload, options)

export const sendDraftBeacon = (payload) => {
  const bodyString = JSON.stringify(payload)
  const blob = new Blob([bodyString], { type: 'application/json' })
  return navigator.sendBeacon(API_ENDPOINTS.draft, blob)
}
