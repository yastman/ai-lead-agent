import { randomUUID } from 'node:crypto'

export const hasContact = ({ phone, email }) => Boolean(phone?.trim() || email?.trim())

export const createLeadService = ({ amoCrmClient, sessionStore }) => {
  const processLeadRequest = async ({ payload, isDraft }) => {
    const sessionId = payload.sessionId?.trim() || randomUUID()
    const stored = sessionStore.get(sessionId)

    let leadId = stored.leadId || payload.leadId
    let contactId = stored.contactId

    if (!leadId) {
      const existing = await amoCrmClient.findExistingContact(payload)
      if (existing) {
        leadId = existing.leadId
        contactId = existing.contactId
        console.log(
          `Найден существующий контакт: ${contactId}, сделка: ${leadId || 'нет открытых'}`,
        )
      }
    }

    if (!leadId) {
      const created = await amoCrmClient.createLead(payload, isDraft)
      leadId = created.leadId
      contactId = created.contactId
    } else {
      const updated = await amoCrmClient.updateLead({ leadId, payload, isDraft })
      if (!updated) {
        const existing = await amoCrmClient.findExistingContact(payload)
        if (existing?.leadId) {
          leadId = existing.leadId
          contactId = existing.contactId
          console.log(`Найдена сделка по контакту: ${leadId}`)
          await amoCrmClient.updateLead({ leadId, payload, isDraft })
        } else {
          const created = await amoCrmClient.createLead(payload, isDraft)
          leadId = created.leadId
          contactId = created.contactId
        }
      }
    }

    if (contactId) {
      await amoCrmClient.updateContact({ contactId, payload })
    }

    await amoCrmClient.addNote({ leadId, payload, isDraft })
    sessionStore.set(sessionId, { leadId, contactId })

    return { sessionId, leadId, contactId }
  }

  const submit = async (payload) => {
    const result = await processLeadRequest({ payload, isDraft: false })
    sessionStore.delete(result.sessionId)
    return { ok: true, leadId: result.leadId }
  }

  const saveDraft = async (payload) => {
    const result = await processLeadRequest({ payload, isDraft: true })
    return {
      status: 'draft_saved',
      leadId: result.leadId,
      sessionId: result.sessionId,
    }
  }

  return {
    submit,
    saveDraft,
  }
}
