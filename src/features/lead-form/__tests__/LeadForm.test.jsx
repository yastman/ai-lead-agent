import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import App from '../../../app/App.jsx'

describe('LeadForm', () => {
  it('renders the form with title, name input, phone input, email input, and submit button', () => {
    render(<App />)

    expect(screen.getByText('Быстрая консультация')).toBeInTheDocument()
    expect(screen.getByPlaceholderText('Ваше имя')).toBeInTheDocument()
    expect(screen.getByPlaceholderText('E-mail')).toBeInTheDocument()
    expect(screen.getByPlaceholderText('Телефон')).toBeInTheDocument()
    expect(screen.getAllByRole('button', { name: /отправить/i }).length).toBeGreaterThanOrEqual(1)
  })

  it('renders request-purpose option chips', () => {
    render(<App />)

    expect(screen.getAllByRole('button', { name: /консультация/i }).length).toBeGreaterThanOrEqual(
      1,
    )
    expect(screen.getAllByRole('button', { name: /^покупка$/i }).length).toBeGreaterThanOrEqual(1)
    expect(screen.getAllByRole('button', { name: /^продажа$/i }).length).toBeGreaterThanOrEqual(1)
  })

  it('renders contact-method toggle buttons', () => {
    render(<App />)

    expect(screen.getAllByRole('button', { name: /звонок/i }).length).toBeGreaterThanOrEqual(1)
    expect(screen.getAllByRole('button', { name: /whatsapp/i }).length).toBeGreaterThanOrEqual(1)
    expect(screen.getAllByRole('button', { name: /telegram/i }).length).toBeGreaterThanOrEqual(1)
  })

  it('shows validation error when submitting with empty phone and email', async () => {
    render(<App />)

    const submitButtons = screen.getAllByRole('button', { name: /отправить/i })
    fireEvent.click(submitButtons[0])

    await waitFor(() => {
      expect(screen.getAllByText(/Укажите телефон или e-mail/).length).toBeGreaterThanOrEqual(1)
    })
  })
})
