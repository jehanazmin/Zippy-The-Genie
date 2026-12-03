<script setup lang="ts">
import { safeNext } from '~/composables/useAuth'
import { errorMessage } from '~/utils/game'

const { login } = useAuth()
const { status } = useSetup()
const route = useRoute()
const name = ref('')
const password = ref('')
const error = ref('')
const busy = ref(false)

async function submit() {
  error.value = ''
  busy.value = true
  try {
    await login(name.value.trim(), password.value)
    await navigateTo(safeNext(route.query.next))
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <AuthCard title="Welcome back!" emoji="👋" subtitle="Log in to keep playing and climb the leaderboard.">
    <form class="stack" @submit.prevent="submit">
      <label class="field">
        <span>Email or username</span>
        <input v-model="name" class="input" autocomplete="username" required maxlength="254" autofocus>
      </label>
      <PasswordInput v-model="password" label="Password" autocomplete="current-password" />
      <div class="right"><NuxtLink to="/forgot-password">Forgot your password?</NuxtLink></div>
      <p v-if="status && !status.email_on" class="message info small">
        Password reset is off. Add an email in <NuxtLink to="/settings">Settings</NuxtLink>.
        Your recovery code still works.
      </p>
      <p v-if="error" class="message error" role="alert">{{ error }}</p>
      <button class="btn block" :disabled="busy">{{ busy ? 'Logging in…' : '🚀 Log in' }}</button>
    </form>
    <template #below>
      New here? <NuxtLink to="/register">Create an account</NuxtLink>
    </template>
  </AuthCard>
</template>

<style scoped>
.right { text-align: right; margin-top: 8px; font-size: 0.95rem; }
.small { font-size: 0.9rem; }
</style>
