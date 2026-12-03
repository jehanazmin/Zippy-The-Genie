<script setup lang="ts">
import { errorMessage } from '~/utils/game'

const { register } = useAuth()
const email = ref('')
const username = ref('')
const password = ref('')
const confirm = ref('')
const error = ref('')
const busy = ref(false)
const code = ref('')

const usernameOk = computed(() => /^[A-Za-z0-9_]{3,20}$/.test(username.value))
const matches = computed(() => !confirm.value || confirm.value === password.value)

async function submit() {
  error.value = ''
  if (!usernameOk.value) return (error.value = 'Usernames are 3 to 20 letters, numbers or underscores.')
  if (password.value !== confirm.value) return (error.value = 'The two passwords do not match.')
  busy.value = true
  try {
    code.value = await register(email.value.trim(), username.value.trim(), password.value)
    if (!code.value) await navigateTo('/play?welcome=1')
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}

function goPlay() {
  return navigateTo('/play?welcome=1')
}
</script>

<template>
  <AuthCard v-if="code" title="You're in! 🎉" emoji="🗝️" subtitle="One last thing before you play…">
    <RecoveryCode :code="code" :username="username" @done="goPlay" />
  </AuthCard>
  <AuthCard v-else title="Join the game!" emoji="✨" subtitle="You'll get your own in-game ID and a spot on the leaderboard.">
    <form class="stack" @submit.prevent="submit">
      <label class="field">
        <span>Email</span>
        <input v-model="email" class="input" type="email" autocomplete="email" required maxlength="254">
        <small>Used to log in. Kids: ask a grown-up to help.</small>
      </label>
      <label class="field">
        <span>Username</span>
        <input v-model="username" class="input" autocomplete="nickname" required maxlength="20" placeholder="e.g. SuperSleuth_9">
        <small :style="{ color: username && !usernameOk ? 'var(--coral-dark)' : undefined }">
          3–20 letters, numbers or _. This is the name other players see. Don't use your real full name.
        </small>
      </label>
      <PasswordInput v-model="password" label="Password" autocomplete="new-password" show-strength />
      <PasswordInput v-model="confirm" label="Type the password again" autocomplete="new-password" />
      <p v-if="!matches" class="message error">The two passwords do not match yet.</p>
      <p v-if="error" class="message error" role="alert">{{ error }}</p>
      <button class="btn mint block" :disabled="busy">{{ busy ? 'Creating…' : '🎉 Create my account' }}</button>
    </form>
    <template #below>
      Already have an account? <NuxtLink to="/login">Log in</NuxtLink>
    </template>
  </AuthCard>
</template>
