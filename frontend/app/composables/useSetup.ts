import type { SetupStatus } from '~/utils/game'

export function useSetup() {
  const status = useState<SetupStatus | null>('setup-status', () => null)
  const open = useState<boolean>('setup-open', () => false)
  const message = useState<string>('setup-message', () => '')

  async function load() {
    try {
      status.value = await $fetch<SetupStatus>('/api/setup/status')
    } catch {
      status.value = null
    }
    return status.value
  }

  async function ensure() {
    return status.value ?? (await load())
  }

  function show(text = '') {
    message.value = text
    open.value = true
  }

  function close() {
    message.value = ''
    open.value = false
  }

  return { status, open, message, load, ensure, show, close }
}
