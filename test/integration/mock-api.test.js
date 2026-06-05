import { describe, expect, it } from 'vitest'

const SERVER_URL = globalThis.__TEST_API_URL__

describe('Mock Lead Server', () => {
  it('accepts lead submission and returns ok', async () => {
    const response = await fetch(`${SERVER_URL}/api/leads`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: 'Test User',
        phone: '+79161234567',
        email: 'test@example.com',
        message: 'Test message',
        contactMethod: 'phone',
        requestPurpose: 'consultation',
        sessionId: 'test-session-1',
      }),
    })

    const body = await response.json()
    expect(response.ok).toBe(true)
    expect(body.ok).toBe(true)
    expect(body.leadId).toBeTruthy()
  })

  it('accepts draft submission and returns draft_saved', async () => {
    const response = await fetch(`${SERVER_URL}/api/leads/draft`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        phone: '+79161234567',
        email: '',
        sessionId: 'test-session-2',
      }),
    })

    const body = await response.json()
    expect(response.ok).toBe(true)
    expect(body.status).toBe('draft_saved')
    expect(body.leadId).toBeTruthy()
  })

  it('rejects submission without any contact info', async () => {
    const response = await fetch(`${SERVER_URL}/api/leads`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: '',
        phone: '',
        email: '',
        message: '',
      }),
    })

    expect(response.status).toBe(400)
    const body = await response.json()
    expect(body.message).toBeTruthy()
  })
})
