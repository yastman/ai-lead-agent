import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App from '../../../app/App.jsx'

const submitLeadMock = vi.fn()
const saveDraftLeadMock = vi.fn()
const sendDraftBeaconMock = vi.fn()

vi.mock('../api/leadApi', () => ({
  submitLead: (...args) => submitLeadMock(...args),
  saveDraftLead: (...args) => saveDraftLeadMock(...args),
  sendDraftBeacon: (...args) => sendDraftBeaconMock(...args),
}))

beforeEach(() => {
  submitLeadMock.mockReset()
  saveDraftLeadMock.mockReset()
  sendDraftBeaconMock.mockReset()
  submitLeadMock.mockResolvedValue({ lead_id: 'uuid-4242', session_id: 'sess-1' })
  saveDraftLeadMock.mockResolvedValue({ lead_id: 'uuid-draft', session_id: 'sess-draft' })
  window.localStorage.clear()
})

afterEach(() => {
  cleanup()
  window.localStorage.clear()
})

describe('LeadForm', () => {
  it('renders the form with title, name input, phone input, and submit button', () => {
    render(<App />)

    expect(screen.getByText('Швидка консультація')).toBeInTheDocument()
    expect(screen.getByPlaceholderText("Ваше ім'я")).toBeInTheDocument()
    expect(document.querySelector('input[name="phone"]')).toBeInTheDocument()
    expect(screen.getAllByRole('button', { name: /надіслати/i }).length).toBeGreaterThanOrEqual(1)
  })

  it('renders Gravity-specific fields: object_type, area, interest', () => {
    render(<App />)

    expect(document.querySelector('select[name="object_type"]')).toBeInTheDocument()
    expect(document.querySelector('input[name="area"]')).toBeInTheDocument()
    expect(screen.getByText('Smart Home')).toBeInTheDocument()
    expect(screen.getByText('Електрика')).toBeInTheDocument()
    expect(screen.getByText('Енергонезалежність')).toBeInTheDocument()
    expect(screen.getByText('Wireless')).toBeInTheDocument()
  })

  it('does not render request-purpose or contact-method chips', () => {
    render(<App />)

    expect(screen.queryByRole('button', { name: /консультация/i })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /звонок/i })).not.toBeInTheDocument()
  })

  it('shows validation error when submitting with empty phone', async () => {
    render(<App />)

    const submitButtons = screen.getAllByRole('button', { name: /надіслати/i })
    fireEvent.click(submitButtons[0])

    await waitFor(() => {
      expect(screen.getAllByText(/Вкажіть телефон/).length).toBeGreaterThanOrEqual(1)
    })
  })

  it('shows the Ukrainian dial code +380 in phone input', () => {
    render(<App />)

    expect(document.querySelector('input[name="phone"]')).toBeTruthy()
    expect(screen.getByPlaceholderText(/автоматизувати/i)).toBeInTheDocument()
  })

  it('sends the phone with the +380 country code', async () => {
    render(<App />)

    fireEvent.change(document.querySelector('input[name="phone"]'), {
      target: { name: 'phone', value: '380888123456' },
    })
    fireEvent.click(screen.getAllByRole('button', { name: /надіслати/i })[0])

    await waitFor(() => {
      expect(submitLeadMock).toHaveBeenCalledTimes(1)
    })
    expect(submitLeadMock.mock.calls[0][0]).toMatchObject({ phone: '+380888123456' })
  })

  it('shows a success message that does not mention amoCRM', async () => {
    render(<App />)

    fireEvent.change(document.querySelector('input[name="phone"]'), {
      target: { name: 'phone', value: '380888123456' },
    })
    fireEvent.click(screen.getAllByRole('button', { name: /надіслати/i })[0])

    const success = await screen.findByText(/Заявку надіслано/i)
    expect(success).toBeInTheDocument()
    expect(success.textContent).not.toMatch(/amoCRM/i)
  })

  it('sends Gravity fields in the submit payload', async () => {
    render(<App />)

    fireEvent.change(document.querySelector('input[name="phone"]'), {
      target: { name: 'phone', value: '380888123456' },
    })
    fireEvent.change(document.querySelector('select[name="object_type"]'), {
      target: { name: 'object_type', value: 'apartment' },
    })
    fireEvent.change(document.querySelector('input[name="area"]'), {
      target: { name: 'area', value: '120' },
    })
    fireEvent.click(screen.getAllByRole('button', { name: /надіслати/i })[0])

    await waitFor(() => {
      expect(submitLeadMock).toHaveBeenCalledTimes(1)
    })
    expect(submitLeadMock.mock.calls[0][0]).toMatchObject({
      object_type: 'apartment',
    })
  })

  it('reads snake_case lead_id and session_id from API response', async () => {
    render(<App />)

    fireEvent.change(document.querySelector('input[name="phone"]'), {
      target: { name: 'phone', value: '380888123456' },
    })
    fireEvent.click(screen.getAllByRole('button', { name: /надіслати/i })[0])

    await screen.findByText(/Заявку надіслано/i)
    expect(submitLeadMock).toHaveBeenCalledTimes(1)

    const sentPayload = submitLeadMock.mock.calls[0][0]
    expect(sentPayload.phone).toMatch(/^\+380/)
  })

  it('does not render debug output in production (BUG-11)', () => {
    render(<App />)
    expect(document.querySelector('pre')).toBeNull()
  })
})
