import { describe, it, expect, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { BrowserRouter } from 'react-router-dom'
import Layout from '../Layout'

const renderWithRouter = (ui: React.ReactElement) => {
  return render(<BrowserRouter>{ui}</BrowserRouter>)
}

describe('Layout', () => {
  beforeEach(() => {
    localStorage.clear()
  })

  it('renders logo and navigation', () => {
    renderWithRouter(<Layout><span>Content</span></Layout>)
    expect(screen.getByText('MLOps Platform')).toBeInTheDocument()
    expect(screen.getByText('Dashboard')).toBeInTheDocument()
    expect(screen.getByText('Проекты')).toBeInTheDocument()
    expect(screen.getByText('Задачи')).toBeInTheDocument()
    expect(screen.getByText('Вход')).toBeInTheDocument()
    expect(screen.getByText('Content')).toBeInTheDocument()
  })

  it('toggles theme on button click', async () => {
    renderWithRouter(<Layout><span>Content</span></Layout>)
    const themeBtn = screen.getByTitle('Светлая тема')
    expect(themeBtn).toHaveTextContent('☀️')
    await userEvent.click(themeBtn)
    expect(document.documentElement.getAttribute('data-theme')).toBe('light')
    expect(screen.getByTitle('Тёмная тема')).toHaveTextContent('🌙')
  })
})
