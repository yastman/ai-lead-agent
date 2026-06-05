import express from 'express'
import { hasContact } from './lead.service.js'

export const createLeadRouter = ({ leadService }) => {
  const router = express.Router()

  router.post('/leads', async (req, res) => {
    if (!hasContact(req.body)) {
      return res
        .status(400)
        .json({ message: 'Укажите телефон или e-mail, чтобы отправить заявку.' })
    }

    const result = await leadService.submit(req.body)
    return res.json(result)
  })

  router.post('/leads/draft', async (req, res) => {
    if (!hasContact(req.body)) {
      return res.status(204).send()
    }

    const result = await leadService.saveDraft(req.body)
    return res.status(202).json(result)
  })

  return router
}
