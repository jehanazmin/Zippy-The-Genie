import type { Me } from '~/utils/game'

export function useAuth() {
  const api = useApi()
  const me = useState<Me | null>('me', () => null)
  const loaded = useState<boolean>('me-loaded', () => false)

  async function refresh() {
    try {
      me.value = await api<Me>('/me')
    } catch {
      me.value = null
    }
    loaded.value = true
    return me.value
  }

  async function ensure() {
    if (!loaded.value) await refresh()
    return me.value
  }

  async function login(login: string, password: string) {
    me.value = await api<Me>('/auth/login', { method: 'POST', body: { login, password } })
    loaded.value = true
  }

  async function register(email: string, username: string, password: string) {
    const { recovery_code, ...player } = await api<Me>('/auth/register', { method: 'POST', body: { email, username, password } })
    me.value = player
    loaded.value = true
    return recovery_code ?? ''
  }

  async function recover(login: string, code: string, password: string) {
    const { recovery_code, ...player } = await api<Me>('/auth/recover', { method: 'POST', body: { login, code, password } })
    me.value = player
    loaded.value = true
    return recovery_code ?? ''
  }

  async function newRecoveryCode(password: string) {
    const result = await api<{ recovery_code: string }>('/me/recovery-code', { method: 'POST', body: { password } })
    if (me.value) me.value = { ...me.value, has_recovery_code: true }
    return result.recovery_code
  }

  async function logout() {
    try {
      await api('/auth/logout', { method: 'POST' })
    } finally {
      me.value = null
      loaded.value = true
    }
  }

  async function forgot(email: string) {
    return await api<{ detail: string }>('/auth/forgot', { method: 'POST', body: { email } })
  }

  async function reset(token: string, password: string) {
    me.value = await api<Me>('/auth/reset', { method: 'POST', body: { token, password } })
    loaded.value = true
  }

  async function updateProfile(change: { username?: string; avatar?: string }) {
    const updated = await api<Me>('/me', { method: 'PATCH', body: change })
    me.value = { ...me.value, ...updated }
  }

  async function changePassword(current: string, next: string) {
    return await api<{ detail: string }>('/me/password', { method: 'POST', body: { current, new: next } })
  }

  return { me, loaded, refresh, ensure, login, register, recover, newRecoveryCode, logout, forgot, reset, updateProfile, changePassword }
}

export function safeNext(value: unknown) {
  const next = typeof value === 'string' ? value : ''
  return next.startsWith('/') && !next.startsWith('//') ? next : '/play'
}
