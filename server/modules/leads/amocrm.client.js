import fetch from 'node-fetch'
import {
  CONTACT_METHOD_LABELS,
  PIPELINE_ID,
  REQUEST_PURPOSE_LABELS,
  STATUS_DRAFT,
  STATUS_SUBMITTED,
} from './constants.js'

const buildContactFields = ({ phone, email }) => {
  const fields = []
  if (phone?.trim()) {
    fields.push({
      field_code: 'PHONE',
      values: [{ value: phone.trim(), enum_code: 'WORK' }],
    })
  }
  if (email?.trim()) {
    fields.push({
      field_code: 'EMAIL',
      values: [{ value: email.trim(), enum_code: 'WORK' }],
    })
  }
  return fields
}

const buildLeadName = (payload, isDraft) =>
  `${isDraft ? 'Брошенная заявка' : 'Заявка с сайта'}: ${payload.name?.trim() || 'Без имени'}`

const buildTags = (payload, isDraft) => [
  { name: isDraft ? 'Брошенная заявка' : 'Лид с формы' },
  { name: `Связь: ${CONTACT_METHOD_LABELS[payload.contactMethod] || 'Не выбран'}` },
]

export const createAmoCrmClient = ({ baseUrl, token, responsibleUserId }) => {
  const headers = {
    Authorization: `Bearer ${token}`,
    'Content-Type': 'application/json',
  }

  const request = async (url, options) => {
    const response = await fetch(url, options)
    const json = await response.json().catch(() => ({}))
    if (!response.ok) {
      const embeddedErrors = Array.isArray(json?._embedded?.errors)
        ? json._embedded.errors.map((err) => err.detail || err.title).filter(Boolean)
        : []
      const errorDetail =
        json?.detail ||
        embeddedErrors.join('; ') ||
        json?.message ||
        json?.title ||
        options?.errorMessage ||
        'Запрос к amoCRM завершился ошибкой.'
      const error = new Error(errorDetail)
      error.response = json
      throw error
    }
    return json
  }

  const findExistingContact = async (payload) => {
    const query = payload.phone?.trim() || payload.email?.trim()
    if (!query) return null

    try {
      const contactUrl = `${baseUrl}/api/v4/contacts?query=${encodeURIComponent(query)}`
      const contactResponse = await fetch(contactUrl, {
        method: 'GET',
        headers: { Authorization: `Bearer ${token}` },
      })

      if (contactResponse.status === 204 || !contactResponse.ok) {
        return null
      }

      const contactJson = await contactResponse.json().catch(() => ({}))
      const contact = contactJson?._embedded?.contacts?.[0]
      if (!contact) return null

      const leadsUrl = `${baseUrl}/api/v4/leads?filter[statuses][0][status_id]=${STATUS_DRAFT}&filter[statuses][0][pipeline_id]=${PIPELINE_ID}&with=contacts`
      const leadsResponse = await fetch(leadsUrl, {
        method: 'GET',
        headers: { Authorization: `Bearer ${token}` },
      })

      if (leadsResponse.status === 204 || !leadsResponse.ok) {
        console.log(`Найден контакт: ${contact.id}, сделок в "Брошенная заявка" нет`)
        return { contactId: contact.id, leadId: null }
      }

      const leadsJson = await leadsResponse.json().catch(() => ({}))
      const leads = leadsJson?._embedded?.leads || []
      const leadForContact = leads.find((lead) =>
        lead._embedded?.contacts?.some((candidate) => candidate.id === contact.id),
      )

      console.log(
        `Найден контакт: ${contact.id}, сделка в "Брошенная заявка": ${leadForContact?.id || 'нет'}`,
      )

      return {
        contactId: contact.id,
        leadId: leadForContact?.id || null,
      }
    } catch (error) {
      console.warn('Поиск контакта не удался:', error.message)
      return null
    }
  }

  const createLead = async (payload, isDraft) => {
    const contactFields = buildContactFields(payload)
    const contact = {
      first_name: payload.name?.trim() || 'Без имени',
    }
    if (contactFields.length) contact.custom_fields_values = contactFields

    const body = [
      {
        name: buildLeadName(payload, isDraft),
        responsible_user_id: responsibleUserId,
        pipeline_id: PIPELINE_ID,
        status_id: isDraft ? STATUS_DRAFT : STATUS_SUBMITTED,
        tags: buildTags(payload, isDraft),
        _embedded: {
          contacts: [contact],
        },
      },
    ]

    const json = await request(`${baseUrl}/api/v4/leads/complex`, {
      method: 'POST',
      headers,
      body: JSON.stringify(body),
    })

    const lead = Array.isArray(json) ? json[0] : json?._embedded?.leads?.[0]
    console.log(`Создана сделка: ${lead?.id}, контакт: ${lead?.contact_id}`)
    return { leadId: lead?.id, contactId: lead?.contact_id }
  }

  const updateLead = async ({ leadId, payload, isDraft }) => {
    const body = [
      {
        id: leadId,
        name: buildLeadName(payload, isDraft),
        pipeline_id: PIPELINE_ID,
        status_id: isDraft ? STATUS_DRAFT : STATUS_SUBMITTED,
        tags: buildTags(payload, isDraft),
        responsible_user_id: responsibleUserId,
      },
    ]

    const response = await fetch(`${baseUrl}/api/v4/leads`, {
      method: 'PATCH',
      headers,
      body: JSON.stringify(body),
    })

    if (!response.ok) {
      const json = await response.json().catch(() => ({}))
      if (json?.errors?.[leadId] === 'Lead not found') {
        console.log(`Сделка ${leadId} не найдена в amoCRM, будет создана новая`)
        return false
      }
      throw new Error(json?.detail || 'Не удалось обновить сделку в amoCRM.')
    }
    return true
  }

  const updateContact = async ({ contactId, payload }) => {
    if (!contactId) return
    const contactFields = buildContactFields(payload)
    const updatePayload = { id: contactId }

    if (payload.name?.trim()) {
      updatePayload.first_name = payload.name.trim()
    }
    if (contactFields.length) {
      updatePayload.custom_fields_values = contactFields
    }

    if (!updatePayload.first_name && !updatePayload.custom_fields_values) {
      return
    }

    await request(`${baseUrl}/api/v4/contacts`, {
      method: 'PATCH',
      headers,
      body: JSON.stringify([updatePayload]),
      errorMessage: 'Не удалось обновить контакт в amoCRM.',
    }).catch((error) => {
      console.warn('Не удалось обновить контакт', error)
    })
  }

  const addNote = async ({ leadId, payload, isDraft }) => {
    if (!leadId) return
    const normalize = (label, value) => `${label}: ${value?.trim() ? value.trim() : 'не указано'}`
    const noteLines = [
      isDraft
        ? 'Статус: пользователь не нажал кнопку "Отправить", заявка помечена как брошенная.'
        : 'Статус: заявка отправлена пользователем.',
      normalize('Имя', payload.name),
      normalize('Телефон', payload.phone),
      normalize('E-mail', payload.email),
      `Цель обращения: ${REQUEST_PURPOSE_LABELS[payload.requestPurpose] || 'не указана'}`,
      `Способ связи: ${CONTACT_METHOD_LABELS[payload.contactMethod] || 'не выбран'}`,
      normalize('Сообщение', payload.message),
      payload.reason ? `Причина сохранения: ${payload.reason}` : null,
    ].filter(Boolean)

    await fetch(`${baseUrl}/api/v4/leads/notes`, {
      method: 'POST',
      headers,
      body: JSON.stringify([
        {
          entity_id: leadId,
          note_type: 'common',
          params: { text: noteLines.join('\n') },
        },
      ]),
    }).catch((error) => {
      console.warn('Не удалось добавить заметку в amoCRM', error)
    })
  }

  return {
    findExistingContact,
    createLead,
    updateLead,
    updateContact,
    addNote,
  }
}
