<script setup lang="ts">
import { errorMessage } from '~/utils/game'

const { reset } = useAuth()
const route = useRoute()
const token = computed(() => (typeof route.query.token === 'string' ? route.query.token : ''))
const password = ref('')
const confirm = ref('')
const error = ref('')
const done = ref(false)
const busy = ref(false)

async function submit() {
  error.value = ''
  if (password.value !== confirm.value) return (error.value = 'The two passwords do not match.')
  busy.value = true
  try {
    await reset(token.value, password.value)
    done.value = true
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <AuthCard title="Make a new password" emoji="🗝️">
    <div v-if="!token" class="stack center">
      <p class="message error">This link is missing its secret code. Please ask for a new reset link.</p>
      <NuxtLink to="/forgot-password" class="btn block">Get a new link</NuxtLink>
    </div>
    <div v-else-if="done" class="stack center">
      <p class="message ok" role="status">🎉 Your password is changed and you are logged in.</p>
      <NuxtLink to="/play" class="btn sun block">🎮 Let's play</NuxtLink>
    </div>
    <form v-else class="stack" @submit.prevent="submit">
      <PasswordInput v-model="password" label="New password" autocomplete="new-password" show-strength />
      <PasswordInput v-model="confirm" label="Type it again" autocomplete="new-password" />
      <p v-if="error" class="message error" role="alert">{{ error }}</p>
      <button class="btn mint block" :disabled="busy">{{ busy ? 'Saving…' : '✅ Save new password' }}</button>
    </form>
  </AuthCard>
</template>
