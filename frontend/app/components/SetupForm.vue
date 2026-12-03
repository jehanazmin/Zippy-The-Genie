<script setup lang="ts">
import type { SetupStatus } from '~/utils/game'
import { MAIL_PROVIDERS, errorMessage } from '~/utils/game'

const props = withDefaults(defineProps<{ firstRun?: boolean }>(), { firstRun: false })
const emit = defineEmits<{ saved: [status: SetupStatus] }>()

const api = useApi()
const { status, load } = useSetup()

const key = ref('')
const model = ref(status.value?.model ?? 'gpt-4o-mini')
const testedKey = ref('')
const keyMsg = ref<{ kind: 'ok' | 'error'; text: string } | null>(null)
const testingKey = ref(false)

const email = ref(status.value?.email ?? '')
const appPassword = ref('')
const otherProvider = ref(false)
const host = ref(status.value?.smtp_host ?? '')
const port = ref<number>(status.value?.smtp_port ?? 587)
const mailMsg = ref<{ kind: 'ok' | 'error'; text: string } | null>(null)
const testingMail = ref(false)

const saveMsg = ref('')
const saving = ref(false)

const hasSavedKey = computed(() => Boolean(status.value?.key_hint))
const keyOk = computed(() => (key.value.trim() ? testedKey.value === key.value.trim() : hasSavedKey.value || Boolean(status.value?.practice)))
const guessed = computed(() => MAIL_PROVIDERS[email.value.split('@')[1]?.trim().toLowerCase() ?? ''] ?? null)
const emailTyped = computed(() => email.value.trim().length > 0)

watch(key, () => { keyMsg.value = null })
watch(guessed, (value) => {
  if (value && !otherProvider.value) {
    host.value = value.host
    port.value = value.port
  }
})

async function testKey() {
  keyMsg.value = null
  testingKey.value = true
  try {
    const result = await api<{ detail: string }>('/setup/test-key', { method: 'POST', body: { key: key.value.trim(), model: model.value.trim() } })
    testedKey.value = key.value.trim()
    keyMsg.value = { kind: 'ok', text: `✅ ${result.detail}` }
  } catch (e) {
    testedKey.value = ''
    keyMsg.value = { kind: 'error', text: errorMessage(e) }
  } finally {
    testingKey.value = false
  }
}

function mailBody() {
  return {
    email: email.value.trim(),
    password: appPassword.value,
    host: otherProvider.value || !guessed.value ? host.value.trim() : '',
    port: otherProvider.value || !guessed.value ? Number(port.value) || 587 : null,
  }
}

async function testMail() {
  mailMsg.value = null
  testingMail.value = true
  try {
    const result = await api<{ detail: string }>('/setup/test-email', { method: 'POST', body: mailBody() })
    mailMsg.value = { kind: 'ok', text: `📬 ${result.detail}` }
  } catch (e) {
    mailMsg.value = { kind: 'error', text: errorMessage(e) }
  } finally {
    testingMail.value = false
  }
}

async function save(skipEmail: boolean) {
  saveMsg.value = ''
  saving.value = true
  try {
    const body = { key: key.value.trim(), model: model.value.trim(), skip_email: skipEmail, ...(skipEmail ? {} : mailBody()) }
    const saved = await api<SetupStatus>('/setup/save', { method: 'POST', body })
    key.value = ''
    appPassword.value = ''
    testedKey.value = ''
    await load()
    emit('saved', saved)
  } catch (e) {
    saveMsg.value = errorMessage(e)
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <form class="stack setup" @submit.prevent="save(false)">
    <section class="stack">
      <h3>🔑 OpenAI API key <span class="req">required</span></h3>
      <p class="muted small">
        The genie uses your own OpenAI account, so OpenAI charges you a few cents per game.
        <a href="https://platform.openai.com/api-keys" target="_blank" rel="noopener noreferrer">Where do I get a key?</a>
      </p>
      <p v-if="status?.key_source === 'env'" class="message info small">Developer mode: the key from <code>.env</code> is used and wins over this one.</p>
      <p v-else-if="status?.practice" class="message info small">Developer practice mode: no key needed to try the game.</p>
      <div class="row key-row">
        <div class="grow">
          <PasswordInput v-model="key" :label="hasSavedKey ? `Saved key ${status?.key_hint}. Paste a new one to change it` : 'Paste your key (starts with sk-)'" autocomplete="off" :required="false" />
        </div>
        <button type="button" class="btn small test" :disabled="testingKey || !key.trim()" @click="testKey">
          {{ testingKey ? 'Testing…' : '🧪 Test key' }}
        </button>
      </div>
      <p v-if="keyMsg" class="message" :class="keyMsg.kind" role="status">{{ keyMsg.text }}</p>
      <details>
        <summary>Advanced</summary>
        <label class="field">
          <span>Model</span>
          <input v-model="model" class="input" maxlength="100" autocomplete="off">
        </label>
      </details>
    </section>

    <section class="stack">
      <h3>📧 Email for "Forgot password" <span class="opt">optional</span></h3>
      <p class="muted small">
        Only needed if you want <b>Forgot password</b> to email reset links. Without email, a forgotten password can only be
        recovered with the recovery code shown when you sign up.
      </p>
      <label class="field">
        <span>Email address (reset emails are sent from it)</span>
        <input v-model="email" class="input" type="email" maxlength="254" autocomplete="email" placeholder="you@gmail.com">
      </label>
      <template v-if="emailTyped">
        <PasswordInput v-model="appPassword" :label="status?.email_on && email === status?.email ? 'App password (saved, type again to change)' : 'Email app password'" autocomplete="off" :required="false" />
        <p class="muted small">
          This is an <b>app password</b>, not your normal email password.
          Gmail: Google Account → Security → 2-Step Verification → App passwords.
        </p>
        <p v-if="guessed && !otherProvider" class="small">
          Server: <span class="tag">{{ guessed.host }}:{{ guessed.port }}</span> ({{ guessed.name }})
          · <button type="button" class="linkish" @click="otherProvider = true">Other provider</button>
        </p>
        <div v-else class="row">
          <label class="field grow"><span>Mail server</span><input v-model="host" class="input" maxlength="253" placeholder="smtp.example.com"></label>
          <label class="field port"><span>Port</span><input v-model.number="port" class="input" type="number" min="1" max="65535"></label>
        </div>
        <button type="button" class="btn ghost small" :disabled="testingMail || !email.trim()" @click="testMail">
          {{ testingMail ? 'Sending…' : '📨 Test email' }}
        </button>
        <p v-if="mailMsg" class="message" :class="mailMsg.kind" role="status">{{ mailMsg.text }}</p>
      </template>
    </section>

    <p v-if="saveMsg" class="message error" role="alert">{{ saveMsg }}</p>
    <div class="row">
      <button class="btn sun grow" type="submit" :disabled="saving || !keyOk">
        {{ saving ? 'Saving…' : props.firstRun ? '🎮 Save and play' : '💾 Save' }}
      </button>
      <button class="btn ghost grow" type="button" :disabled="saving || !keyOk" @click="save(true)">
        {{ props.firstRun ? 'Skip email' : 'Turn email off' }}
      </button>
    </div>
    <p v-if="!keyOk" class="muted small center">Press <b>Test key</b> first. Saving unlocks when the key works.</p>
  </form>
</template>

<style scoped>
h3 { font-size: 1.2rem; margin: 0; display: flex; gap: 8px; align-items: center; }
.req, .opt { font-family: var(--font-body); font-size: 0.75rem; padding: 2px 8px; border-radius: 999px; font-weight: 800; }
.req { background: #ffe8eb; color: #a1102a; }
.opt { background: var(--cloud); color: var(--ink-soft); }
.small { font-size: 0.9rem; margin: 0; }
.key-row { align-items: flex-start; }
.key-row .test { margin-top: 32px; min-height: 52px; }
.port { width: 110px; }
details summary { cursor: pointer; font-weight: 800; color: var(--ink-soft); }
details .field { margin-top: 10px; }
.linkish { background: none; border: 0; padding: 0; font: inherit; font-weight: 700; color: var(--brand); text-decoration: underline; cursor: pointer; }
</style>
