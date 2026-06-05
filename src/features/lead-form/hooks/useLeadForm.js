import { useCallback, useEffect, useRef, useState } from 'react'
import { saveDraftLead, sendDraftBeacon, submitLead } from '../api/leadApi'
import { EMPTY_FORM_DATA, STORAGE_KEYS } from '../constants'
import { buildE164Phone, isValidEmail } from '../utils'
import { useLeadSession } from './useLeadSession'

const CONTACT_ERROR = 'Укажите телефон или e-mail, чтобы мы могли связаться с вами.'
const EMAIL_ERROR = 'Введите корректный e-mail, например name@example.com.'
const IS_DEV = Boolean(import.meta.env?.DEV)

const readSavedDraft = () => {
  if (typeof window === 'undefined') return null
  const saved = window.localStorage.getItem(STORAGE_KEYS.draft)
  if (!saved) return null

  try {
    return JSON.parse(saved)
  } catch (error) {
    console.warn('Не удалось загрузить локальный черновик', error)
    return null
  }
}

export const useLeadForm = () => {
  // Ленивая инициализация: черновик читается из localStorage один раз,
  // а не на каждый рендер (BUG-14).
  const [savedDraft] = useState(readSavedDraft)
  const [isChecked, setIsChecked] = useState(true)
  const [contactMethod, setContactMethod] = useState(savedDraft?.contactMethod || 'phone')
  const [requestPurpose, setRequestPurpose] = useState(savedDraft?.requestPurpose || 'consultation')
  const [formData, setFormData] = useState(savedDraft?.formData || EMPTY_FORM_DATA)
  const [errors, setErrors] = useState({})
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [submissionStatus, setSubmissionStatus] = useState(null)
  const [debugInfo, setDebugInfo] = useState(null)
  const [draftStatus, setDraftStatus] = useState(null)
  const draftSignatureRef = useRef(null)
  const { sessionInfo, applySessionUpdate, resetSession } = useLeadSession()

  useEffect(() => {
    if (typeof window === 'undefined') return
    // Сохраняем в черновик и цель обращения (BUG-08).
    window.localStorage.setItem(
      STORAGE_KEYS.draft,
      JSON.stringify({ formData, contactMethod, requestPurpose }),
    )
  }, [formData, contactMethod, requestPurpose])

  const reportDebug = useCallback((label, data) => {
    console.error(`[lead-form] ${label}`, data)
    // Внутренние детали показываем в UI только в dev-режиме (BUG-11).
    if (!IS_DEV) return
    const normalized = typeof data === 'string' ? data : JSON.stringify(data, null, 2)
    setDebugInfo(`${label}:\n${normalized}`)
  }, [])

  const hasContactInfo = useCallback(
    () => Boolean(formData.phone.trim() || formData.email.trim()),
    [formData.phone, formData.email],
  )

  const buildPayload = useCallback(
    (extra = {}) => ({
      ...formData,
      // В CRM уходит телефон с кодом страны бренда, а не «сырые» цифры (BUG-02).
      phone: buildE164Phone(formData.phone),
      contactMethod,
      requestPurpose,
      sessionId: sessionInfo.sessionId,
      leadId: sessionInfo.leadId,
      ...extra,
    }),
    [formData, contactMethod, requestPurpose, sessionInfo],
  )

  const handleInputChange = (event) => {
    const { name, value } = event.target

    setFormData((prev) => {
      const updated = { ...prev, [name]: value }
      if ((name === 'phone' || name === 'email') && (errors.phone || errors.email)) {
        const hasContact = updated.phone.trim() || updated.email.trim()
        if (hasContact) {
          setErrors((prevErrors) => ({ ...prevErrors, phone: null, email: null }))
        }
      }
      return updated
    })

    if (errors[name]) {
      setErrors((prev) => ({ ...prev, [name]: null }))
    }
  }

  const sendDraft = useCallback(
    async (reason = 'autosave', { keepalive = false, force = false } = {}) => {
      if (!hasContactInfo()) return
      const payload = buildPayload({ reason })
      const bodyString = JSON.stringify(payload)
      if (!force && draftSignatureRef.current === bodyString) return

      if (keepalive && navigator.sendBeacon) {
        sendDraftBeacon(payload)
        draftSignatureRef.current = bodyString
        setDraftStatus(`Брошенная заявка сохранена (${reason})`)
        return
      }

      try {
        const result = await saveDraftLead(payload)
        draftSignatureRef.current = bodyString
        setDraftStatus(`Брошенная заявка отправлена (${reason})`)
        // API returns snake_case fields (lead_id, session_id) — see Response Contract.
        if (result?.lead_id || result?.leadId || result?.session_id || result?.sessionId) {
          applySessionUpdate(result)
        }
      } catch (error) {
        reportDebug('Ошибка сохранения брошенной заявки', error)
        setDraftStatus('Не удалось сохранить брошенную заявку')
      }
    },
    [applySessionUpdate, buildPayload, hasContactInfo, reportDebug],
  )

  useEffect(() => {
    if (!hasContactInfo()) return
    const timer = setTimeout(() => {
      sendDraft('autosave')
    }, 6000)
    return () => clearTimeout(timer)
  }, [hasContactInfo, sendDraft])

  useEffect(() => {
    if (typeof window === 'undefined') return undefined
    const handleBeforeUnload = () => {
      sendDraft('beforeunload', { keepalive: true, force: true })
    }
    window.addEventListener('beforeunload', handleBeforeUnload)
    return () => window.removeEventListener('beforeunload', handleBeforeUnload)
  }, [sendDraft])

  const handleSubmit = async (event) => {
    event.preventDefault()
    setSubmissionStatus(null)
    setDebugInfo(null)

    if (!formData.phone.trim() && !formData.email.trim()) {
      setErrors({ phone: CONTACT_ERROR, email: CONTACT_ERROR })
      return
    }

    // Проверяем формат e-mail, если он указан (BUG-07).
    if (formData.email.trim() && !isValidEmail(formData.email)) {
      setErrors((prev) => ({ ...prev, email: EMAIL_ERROR }))
      return
    }

    if (!isChecked) {
      setSubmissionStatus({
        type: 'error',
        message: 'Подтвердите согласие на обработку данных, чтобы отправить заявку.',
      })
      return
    }

    setIsSubmitting(true)
    try {
      const result = await submitLead(buildPayload())
      // API returns snake_case fields (lead_id, session_id) — see Response Contract.
      if (result?.lead_id ?? result?.leadId) {
        applySessionUpdate(result)
      }
      setSubmissionStatus({
        type: 'success',
        message: 'Заявка отправлена. Мы скоро свяжемся с вами!',
      })
      setFormData(EMPTY_FORM_DATA)
      setErrors({})
      setDraftStatus(null)
      draftSignatureRef.current = null
      if (typeof window !== 'undefined') {
        window.localStorage.removeItem(STORAGE_KEYS.draft)
      }
      resetSession()
    } catch (error) {
      reportDebug('Ошибка отправки заявки', error)
      setSubmissionStatus({
        type: 'error',
        message:
          error.message ||
          'Не удалось отправить заявку. Попробуйте ещё раз или свяжитесь с нами другим способом.',
      })
    } finally {
      setIsSubmitting(false)
    }
  }

  return {
    isChecked,
    setIsChecked,
    contactMethod,
    setContactMethod,
    requestPurpose,
    setRequestPurpose,
    formData,
    errors,
    isSubmitting,
    submissionStatus,
    debugInfo,
    draftStatus,
    handleInputChange,
    handleSubmit,
  }
}
