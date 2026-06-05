import { useCallback, useEffect, useState } from 'react'
import { STORAGE_KEYS } from '../constants'

const generateSessionId = () => {
  if (typeof globalThis !== 'undefined' && globalThis.crypto?.randomUUID) {
    return globalThis.crypto.randomUUID()
  }
  return `${Date.now()}-${Math.random().toString(16).slice(2)}`
}

const createSessionInfo = () => ({
  sessionId: generateSessionId(),
  leadId: null,
})

const readInitialSession = () => {
  if (typeof window === 'undefined') {
    return createSessionInfo()
  }

  try {
    const saved = window.localStorage.getItem(STORAGE_KEYS.session)
    if (saved) {
      const parsed = JSON.parse(saved)
      if (parsed?.sessionId) {
        return { sessionId: parsed.sessionId, leadId: parsed.leadId ?? null }
      }
    }
  } catch (error) {
    console.warn('Не удалось загрузить данные сессии формы', error)
  }

  const fresh = createSessionInfo()
  window.localStorage.setItem(STORAGE_KEYS.session, JSON.stringify(fresh))
  return fresh
}

export const useLeadSession = () => {
  const [sessionInfo, setSessionInfo] = useState(readInitialSession)

  useEffect(() => {
    if (typeof window === 'undefined') return
    window.localStorage.setItem(STORAGE_KEYS.session, JSON.stringify(sessionInfo))
  }, [sessionInfo])

  const applySessionUpdate = useCallback((incoming = {}) => {
    setSessionInfo((prev) => ({
      sessionId: incoming.sessionId || prev.sessionId || generateSessionId(),
      leadId: incoming.leadId !== undefined ? incoming.leadId : (prev.leadId ?? null),
    }))
  }, [])

  const resetSession = useCallback(() => {
    const fresh = createSessionInfo()
    setSessionInfo(fresh)
    if (typeof window !== 'undefined') {
      window.localStorage.setItem(STORAGE_KEYS.session, JSON.stringify(fresh))
    }
  }, [])

  return {
    sessionInfo,
    applySessionUpdate,
    resetSession,
  }
}
