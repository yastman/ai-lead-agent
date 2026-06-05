import { createApp } from './app.js'
import { loadConfig } from './config/env.js'
import { createAmoCrmClient } from './modules/leads/amocrm.client.js'
import { createLeadService } from './modules/leads/lead.service.js'
import { createSessionStore } from './modules/leads/session-store.js'

const start = () => {
  const config = loadConfig()
  const amoCrmClient = createAmoCrmClient(config.amo)
  const sessionStore = createSessionStore()
  const leadService = createLeadService({ amoCrmClient, sessionStore })
  const app = createApp({ leadService })

  app.listen(config.port, () => {
    console.log(`AmoCRM proxy server listening on http://localhost:${config.port}`)
  })
}

try {
  start()
} catch (error) {
  console.error(
    'Ошибка конфигурации: задайте AMO_BASE_URL, AMO_TOKEN и AMO_RESPONSIBLE_ID в .env перед запуском.',
  )
  console.error(error.message)
  process.exit(1)
}
