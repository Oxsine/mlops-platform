import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { api } from '../client'

describe('API client', () => {
  const originalFetch = globalThis.fetch

  beforeEach(() => {
    localStorage.clear()
    globalThis.fetch = vi.fn()
  })

  afterEach(() => {
    globalThis.fetch = originalFetch
  })

  it('includes auth header when token exists', async () => {
    localStorage.setItem('mlops_token', 'my-token')
    ;(fetch as ReturnType<typeof vi.fn>).mockResolvedValue({
      ok: true,
      status: 200,
      json: () => Promise.resolve([]),
    })
    await api.projects.list()
    expect(fetch).toHaveBeenCalledWith(
      '/api/projects',
      expect.objectContaining({
        headers: expect.objectContaining({
          Authorization: 'Bearer my-token',
        }),
      })
    )
  })

  it('does not include auth header when no token', async () => {
    ;(fetch as ReturnType<typeof vi.fn>).mockResolvedValue({
      ok: true,
      status: 200,
      json: () => Promise.resolve([]),
    })
    await api.projects.list()
    const call = (fetch as ReturnType<typeof vi.fn>).mock.calls[0]
    expect(call[1].headers).not.toHaveProperty('Authorization')
  })

  it('throws on non-ok response', async () => {
    ;(fetch as ReturnType<typeof vi.fn>).mockResolvedValue({
      ok: false,
      status: 400,
      json: () => Promise.resolve({ detail: 'Bad request' }),
    })
    await expect(api.projects.list()).rejects.toThrow('Bad request')
  })

  it('clears token on 401 for protected routes', async () => {
    localStorage.setItem('mlops_token', 'old-token')
    ;(fetch as ReturnType<typeof vi.fn>).mockResolvedValue({
      ok: false,
      status: 401,
      json: () => Promise.resolve({ detail: 'Unauthorized' }),
    })
    await expect(api.projects.create({ name: 'Test' })).rejects.toThrow()
    expect(localStorage.getItem('mlops_token')).toBeNull()
  })
})
