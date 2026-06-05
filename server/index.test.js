import { describe, expect, it } from 'vitest'

const API_URL = globalThis.__TEST_API_URL__

describe('API /api/leads/draft', () => {
  it('возвращает 204 если нет контактных данных', async () => {
    const response = await fetch(`${API_URL}/api/leads/draft`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: 'Тест',
        phone: '',
        email: '',
        sessionId: `session-${Date.now()}`,
      }),
    })
    expect(response.status).toBe(204)
  })

  it('создаёт брошенную заявку с email', async () => {
    const sessionId = `test-create-${Date.now()}`
    const email = `create-${Date.now()}@example.com`

    const response = await fetch(`${API_URL}/api/leads/draft`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: 'Тест Создание',
        phone: '',
        email: email,
        message: '',
        contactMethod: 'phone',
        sessionId: sessionId,
        reason: 'autosave',
      }),
    })

    expect(response.status).toBe(202)
    const data = await response.json()
    expect(data.status).toBe('draft_saved')
    expect(data.sessionId).toBe(sessionId)
    expect(data.leadId).toBeDefined()
    expect(typeof data.leadId).toBe('number')
  })

  it(
    'обновляет существующую заявку при повторном запросе с той же сессией',
    { timeout: 15000 },
    async () => {
      const sessionId = `test-update-${Date.now()}`
      const email = `update-${Date.now()}@example.com`

      // Первый запрос — создание
      const res1 = await fetch(`${API_URL}/api/leads/draft`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: 'Первый',
          email: email,
          phone: '',
          sessionId: sessionId,
          reason: 'autosave',
        }),
      })
      const data1 = await res1.json()
      const firstLeadId = data1.leadId

      // Второй запрос — обновление (та же сессия)
      const res2 = await fetch(`${API_URL}/api/leads/draft`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: 'Обновлённый',
          email: email,
          phone: '+79991234567',
          sessionId: sessionId,
          reason: 'autosave',
        }),
      })

      expect(res2.status).toBe(202)
      const data2 = await res2.json()
      expect(data2.leadId).toBe(firstLeadId) // та же сделка
    },
  )
})

describe('API /api/leads', () => {
  it('возвращает 400 если нет контактных данных', async () => {
    const response = await fetch(`${API_URL}/api/leads`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: 'Тест',
        phone: '',
        email: '',
        sessionId: `no-contact-${Date.now()}`,
      }),
    })
    expect(response.status).toBe(400)
    const data = await response.json()
    expect(data.message).toContain('телефон')
  })

  it('отправляет финальную заявку', { timeout: 15000 }, async () => {
    const sessionId = `test-final-${Date.now()}`
    const email = `final-${Date.now()}@example.com`

    const response = await fetch(`${API_URL}/api/leads`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: 'Финальная заявка',
        phone: '+79998887766',
        email: email,
        message: 'Тестовое сообщение',
        contactMethod: 'telegram',
        sessionId: sessionId,
      }),
    })

    expect(response.status).toBe(200)
    const data = await response.json()
    expect(data.ok).toBe(true)
    expect(data.leadId).toBeDefined()
    expect(typeof data.leadId).toBe('number')
  })
})

describe('Поиск по контакту', () => {
  it(
    'находит существующую сделку по email в этапе "Брошенная заявка"',
    { timeout: 20000 },
    async () => {
      const email = `find-${Date.now()}@example.com`
      const sessionId1 = `find-session1-${Date.now()}`
      const sessionId2 = `find-session2-${Date.now()}`

      // Создаём первую заявку
      const res1 = await fetch(`${API_URL}/api/leads/draft`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: 'Первая',
          email: email,
          phone: '',
          sessionId: sessionId1,
          reason: 'autosave',
        }),
      })
      const data1 = await res1.json()
      const firstLeadId = data1.leadId

      // Пауза для индексации в amoCRM
      await new Promise((r) => setTimeout(r, 2000))

      // Новая сессия, но тот же email — должна найти существующую сделку
      const res2 = await fetch(`${API_URL}/api/leads/draft`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: 'Повторное обращение',
          email: email,
          phone: '',
          sessionId: sessionId2,
          reason: 'autosave',
        }),
      })

      expect(res2.status).toBe(202)
      const data2 = await res2.json()
      expect(data2.leadId).toBe(firstLeadId)
    },
  )
})

describe('Обработка удалённой сделки', () => {
  it('создаёт новую сделку если указанная не найдена', { timeout: 15000 }, async () => {
    const sessionId = `deleted-${Date.now()}`
    const email = `deleted-${Date.now()}@example.com`

    const response = await fetch(`${API_URL}/api/leads/draft`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: 'Тест удалённой',
        email: email,
        phone: '',
        sessionId: sessionId,
        leadId: 99999999, // несуществующий ID
        reason: 'autosave',
      }),
    })

    expect(response.status).toBe(202)
    const data = await response.json()
    expect(data.leadId).toBeDefined()
    expect(data.leadId).not.toBe(99999999) // создана новая
  })
})
