import { spawn } from 'node:child_process'
import fetch from 'node-fetch'

const SERVER_URL = `http://localhost:${process.env.API_PORT || 4000}`

const startServer = () =>
  new Promise((resolve, reject) => {
    const proc = spawn('node', ['server/index.js'], {
      stdio: ['inherit', 'pipe', 'pipe'],
    })

    proc.stdout.on('data', (chunk) => {
      const text = chunk.toString()
      process.stdout.write(`[server] ${text}`)
      if (text.includes('AmoCRM proxy server listening')) {
        resolve(proc)
      }
    })

    proc.stderr.on('data', (chunk) => {
      process.stderr.write(`[server:err] ${chunk.toString()}`)
    })

    proc.on('exit', (code) => {
      reject(new Error(`Server exited with code ${code}`))
    })
  })

const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

const run = async () => {
  console.log('Starting proxy server...')
  const server = await startServer()

  try {
    await pause(500)

    const draftPayload = {
      sessionId: 'test-session-cli',
      name: 'CLI Demo',
      email: 'cli-demo@example.com',
      phone: '',
      message: 'Автосохранение с тестового скрипта',
      contactMethod: 'email',
      reason: 'cli-test',
    }
    const draftResponse = await fetch(`${SERVER_URL}/api/leads/draft`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(draftPayload),
    })
    const draftJson = await draftResponse.json()
    console.log('Draft response:', draftJson)

    const submitPayload = {
      ...draftPayload,
      phone: '+79990000000',
      message: 'Финальная заявка с CLI',
    }
    const submitResponse = await fetch(`${SERVER_URL}/api/leads`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(submitPayload),
    })
    const submitJson = await submitResponse.json()
    console.log('Submit response:', submitJson)
  } finally {
    console.log('Stopping proxy server...')
    server.kill()
  }
}

run().catch((error) => {
  console.error('CLI test failed:', error)
  process.exit(1)
})
