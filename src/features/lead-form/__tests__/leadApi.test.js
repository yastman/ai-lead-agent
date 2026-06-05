/**
 * Unit tests for leadApi.js
 *
 * The jsdom environment has no real base URL, so fetch with relative paths like
 * "/api/leads" throws ERR_INVALID_URL. We mock fetch entirely and just verify
 * the arguments it's called with.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

// Mock fetch BEFORE importing the module so it picks up our stub.
const mockFetch = vi.fn()
vi.stubGlobal('fetch', mockFetch)

// Dynamically import after stubbing so import.meta.env reads the stub
const { submitLead, saveDraftLead } = await import('../api/leadApi')

const makeOkResponse = (body = {}) => ({
  ok: true,
  status: 200,
  json: () => Promise.resolve(body),
})

beforeEach(() => {
  mockFetch.mockReset()
  mockFetch.mockResolvedValue(makeOkResponse({ lead_id: 'uuid-1', session_id: 'sess-1' }))
})

afterEach(() => {
  vi.unstubAllEnvs()
})

describe('submitLead', () => {
  it('POSTs to /api/leads', async () => {
    await submitLead({ phone: '+359888123456' })
    const [url] = mockFetch.mock.calls[0]
    expect(url).toBe('/api/leads')
  })

  it('includes Content-Type application/json', async () => {
    await submitLead({ phone: '+359888123456' })
    const [, init] = mockFetch.mock.calls[0]
    expect(init.headers['Content-Type']).toBe('application/json')
  })

  it('returns the parsed response body', async () => {
    const result = await submitLead({ phone: '+359888123456' })
    expect(result).toEqual({ lead_id: 'uuid-1', session_id: 'sess-1' })
  })

  it('throws on non-ok response with detail message', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: false,
      status: 401,
      json: () => Promise.resolve({ detail: 'Invalid or missing API key.' }),
    })
    await expect(submitLead({ phone: '+359888123456' })).rejects.toThrow(
      'Invalid or missing API key.',
    )
  })

  it('serialises the payload as JSON in the body', async () => {
    const payload = { phone: '+359888123456', name: 'Ivan' }
    await submitLead(payload)
    const [, init] = mockFetch.mock.calls[0]
    expect(JSON.parse(init.body)).toMatchObject(payload)
  })
})

describe('saveDraftLead', () => {
  it('POSTs to /api/leads/draft', async () => {
    await saveDraftLead({ phone: '+359888123456' })
    const [url] = mockFetch.mock.calls[0]
    expect(url).toBe('/api/leads/draft')
  })

  it('does NOT send X-API-Key header (beacon-compatible, no auth on draft)', async () => {
    await saveDraftLead({ phone: '+359888123456' })
    const [, init] = mockFetch.mock.calls[0]
    expect(init.headers['X-API-Key']).toBeUndefined()
  })

  it('returns null when response has no JSON body (204)', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      status: 204,
      json: () => Promise.reject(new Error('no body')),
    })
    const result = await saveDraftLead({ phone: '' })
    expect(result).toBeNull()
  })
})
