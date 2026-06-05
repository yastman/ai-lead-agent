import express from 'express'
import { createLeadRouter } from './modules/leads/lead.routes.js'

export const createApp = ({ leadService }) => {
  const app = express()

  app.use(express.json({ limit: '1mb' }))
  app.use((req, _res, next) => {
    console.log(`[${new Date().toISOString()}] ${req.method} ${req.path}`)
    if (req.body && Object.keys(req.body).length) {
      console.log('Body:', JSON.stringify(req.body, null, 2))
    }
    next()
  })

  app.use('/api', createLeadRouter({ leadService }))

  app.use((error, _req, res, _next) => {
    console.error('Ошибка обработки заявки', error)
    res.status(502).json({ message: error.message || 'Не удалось обработать заявку.' })
  })

  return app
}
