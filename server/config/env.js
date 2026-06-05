import 'dotenv/config'

const requiredNumber = (name) => {
  const value = Number(process.env[name] || 0)
  if (!value) {
    throw new Error(`Missing required environment variable: ${name}`)
  }
  return value
}

const requiredString = (name) => {
  const value = process.env[name]?.trim()
  if (!value) {
    throw new Error(`Missing required environment variable: ${name}`)
  }
  return value
}

export const loadConfig = () => ({
  port: Number(process.env.API_PORT || 4000),
  amo: {
    baseUrl: requiredString('AMO_BASE_URL').replace(/\/$/, ''),
    token: requiredString('AMO_TOKEN'),
    responsibleUserId: requiredNumber('AMO_RESPONSIBLE_ID'),
  },
})
