export const createSessionStore = () => {
  const sessions = new Map()

  return {
    get(sessionId) {
      return sessions.get(sessionId) || {}
    },
    set(sessionId, value) {
      sessions.set(sessionId, value)
    },
    delete(sessionId) {
      sessions.delete(sessionId)
    },
  }
}
