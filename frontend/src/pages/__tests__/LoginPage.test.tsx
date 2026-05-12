import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import LoginPage from '../LoginPage'

const mockNavigate = vi.fn()
vi.mock('react-router-dom', async (importOriginal) => {
  const actual = await importOriginal<typeof import('react-router-dom')>()
  return { ...actual, useNavigate: () => mockNavigate }
})

// Mock api
const mockLogin = vi.fn()
const mockRegister = vi.fn()
const mockSetToken = vi.fn()
vi.mock('../../api/client', () => ({
  api: {
    auth: {
      login: (...args: unknown[]) => mockLogin(...args),
      register: (...args: unknown[]) => mockRegister(...args),
      setToken: (t: string) => mockSetToken(t),
    },
  },
}))

const renderLogin = () => {
  return render(
    <MemoryRouter>
      <LoginPage />
    </MemoryRouter>
  )
}

describe('LoginPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders login form', () => {
    renderLogin()
    expect(screen.getByPlaceholderText('Имя пользователя')).toBeInTheDocument()
    expect(screen.getByPlaceholderText(/Пароль/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /войти/i })).toBeInTheDocument()
  })

  it('switches to register mode', async () => {
    renderLogin()
    await userEvent.click(screen.getByText(/нет аккаунта/i))
    expect(screen.getByRole('button', { name: /зарегистрироваться/i })).toBeInTheDocument()
    expect(screen.queryByPlaceholderText('Email')).not.toBeInTheDocument()
    expect(screen.getByText(/без почты/i)).toBeInTheDocument()
  })

  it('calls login on submit', async () => {
    mockLogin.mockResolvedValue({ access_token: 'token123' })
    renderLogin()
    await userEvent.type(screen.getByPlaceholderText('Имя пользователя'), 'user')
    await userEvent.type(screen.getByPlaceholderText(/Пароль/), 'pass')
    await userEvent.click(screen.getByRole('button', { name: /войти/i }))
    expect(mockLogin).toHaveBeenCalledWith('user', 'pass')
    expect(mockSetToken).toHaveBeenCalledWith('token123')
    expect(mockNavigate).toHaveBeenCalledWith('/')
  })

  it('shows error on login failure', async () => {
    mockLogin.mockRejectedValue(new Error('Invalid credentials'))
    renderLogin()
    await userEvent.type(screen.getByPlaceholderText('Имя пользователя'), 'user')
    await userEvent.type(screen.getByPlaceholderText(/Пароль/), 'wrong')
    await userEvent.click(screen.getByRole('button', { name: /войти/i }))
    expect(screen.getByText('Invalid credentials')).toBeInTheDocument()
  })
})
