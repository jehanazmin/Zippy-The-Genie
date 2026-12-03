<script setup lang="ts">
import { errorMessage } from '~/utils/game'

const { recover, forgot } = useAuth()
const { status } = useSetup()
const mode = ref<'code' | 'email'>('code')
const login = ref('')
const code = ref('')
const password = ref('')
const confirm = ref('')
const newCode = ref('')
const email = ref('')
const sent = ref('')
const error = ref('')
const busy = ref(false)

async function submitCode() {
  error.value = ''
  if (password.value !== confirm.value) return (error.value = 'The two passwords do not match.')
  busy.value = true
  try {
    newCode.value = await recover(login.value.trim(), code.value.trim(), password.value)
    if (!newCode.value) await navigateTo('/play')
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}

async function submitEmail() {
  error.value = ''
  busy.value = true
  try {
    sent.value = (await forgot(email.value.trim())).detail
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}

function switchMode(next: 'code' | 'email') {
  mode.value = next
  error.value = ''
}

function goPlay() {
  return navigateTo('/play')
}
</script>

<template>
  <AuthCard v-if="newCode" title="Password changed! 🎉" emoji="🗝️" subtitle="Your old recovery code is used up. Here's your new one.">
    <RecoveryCode :code="newCode" :username="login" @done="goPlay" />
  </AuthCard>

  <AuthCard v-else-if="mode === 'code'" title="Forgot your password?" emoji="🔐" subtitle="Use the recovery code you saved when you signed up.">
    <form class="stack" @submit.prevent="submitCode">
      <label class="field">
        <span>Email or username</span>
        <input v-model="login" class="input" autocomplete="username" required maxlength="254" autofocus>
      </label>
      <label class="field">
        <span>Recovery code</span>
        <input v-model="code" class="input mono" required maxlength="40" autocomplete="off" placeholder="XXXX-XXXX-XXXX-XXXX">
      </label>
      <PasswordInput v-model="password" label="New password" autocomplete="new-password" show-strength />
      <PasswordInput v-model="confirm" label="Type it again" autocomplete="new-password" />
      <p v-if="error" class="message error" role="alert">{{ error }}</p>
      <button class="btn mint block" :disabled="busy">{{ busy ? 'Checking…' : '✅ Reset my password' }}</button>
    </form>
    <p class="muted small center">
      Lost your code too? Ask the game's admin, or
      <button class="linkish" @click="switchMode('email')">get a reset link by email</button>.
    </p>
    <template #below>
      Remembered it? <NuxtLink to="/login">Log in</NuxtLink>
    </template>
  </AuthCard>

  <AuthCard v-else title="Reset by email" emoji="📨" subtitle="We'll email you a link to make a new password.">
    <div v-if="status && !status.email_on" class="stack center">
      <p class="message info">Password reset is off. Add an email in <NuxtLink to="/settings">Settings</NuxtLink>.</p>
    </div>
    <div v-else-if="sent" class="stack center">
      <p class="message ok" role="status">📬 {{ sent }}</p>
      <p class="muted">The link works for 30 minutes. Check your spam folder too.</p>
    </div>
    <form v-else class="stack" @submit.prevent="submitEmail">
      <label class="field">
        <span>Your email</span>
        <input v-model="email" class="input" type="email" autocomplete="email" required maxlength="254" autofocus>
      </label>
      <p v-if="error" class="message error" role="alert">{{ error }}</p>
      <button class="btn block" :disabled="busy">{{ busy ? 'Sending…' : '📨 Send reset link' }}</button>
    </form>
    <p class="center small"><button class="linkish" @click="switchMode('code')">← Use my recovery code instead</button></p>
    <template #below>
      Remembered it? <NuxtLink to="/login">Log in</NuxtLink>
    </template>
  </AuthCard>
</template>

<style scoped>
.mono { font-family: ui-monospace, 'SFMono-Regular', Menlo, Consolas, monospace; letter-spacing: 1px; text-transform: uppercase; }
.small { font-size: 0.9rem; }
.linkish { background: none; border: 0; padding: 0; font: inherit; font-weight: 700; color: var(--brand); text-decoration: underline; cursor: pointer; }
</style>
