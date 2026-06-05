import '@testing-library/jest-dom/vitest'
import express from 'express'
import { afterAll } from 'vitest'

let server
let nextLeadId = 1000
const sessionLeads = new Map()
const contactLeads = new Map()

const hasContact = ({ phone, email }) => Boolean(phone?.trim() || email?.trim())
const contactKey = ({ phone, email }) => phone?.trim() || email?.trim()

const resolveLeadId = (payload) => {
  const sessionId = payload.sessionId || `test-session-${nextLeadId}`
  const key = contactKey(payload)

  if (sessionLeads.has(sessionId)) {
    return { sessionId, leadId: sessionLeads.get(sessionId) }
  }

  if (key && contactLeads.has(key)) {
    const leadId = contactLeads.get(key)
    sessionLeads.set(sessionId, leadId)
    return { sessionId, leadId }
  }

  const leadId = payload.leadId && payload.leadId !== 99999999 ? payload.leadId : nextLeadId++
  sessionLeads.set(sessionId, leadId)
  if (key) contactLeads.set(key, leadId)
  return { sessionId, leadId }
}

const createMockApi = () => {
  const app = express()
  app.use(express.json({ limit: '1mb' }))

  app.post('/api/leads/draft', (req, res) => {
    if (!hasContact(req.body)) {
      return res.status(204).send()
    }

    const { sessionId, leadId } = resolveLeadId(req.body)
    return res.status(202).json({ status: 'draft_saved', sessionId, leadId })
  })

  app.post('/api/leads', (req, res) => {
    if (!hasContact(req.body)) {
      return res.status(400).json({ message: 'Укажите телефон или e-mail.' })
    }

    const { leadId } = resolveLeadId(req.body)
    return res.json({ ok: true, leadId })
  })

  return app
}

await new Promise((resolve) => {
  server = createMockApi().listen(0, '127.0.0.1', () => {
    const { port } = server.address()
    globalThis.__TEST_API_URL__ = `http://127.0.0.1:${port}`
    resolve()
  })
})

afterAll(async () => {
  if (!server) return
  await new Promise((resolve, reject) => {
    server.close((error) => (error ? reject(error) : resolve()))
  })
  server = undefined
  delete globalThis.__TEST_API_URL__
})
