<script setup lang="ts">
import type { Me, RecentGame } from '~/utils/game'
import { CATEGORIES, SECRET_EMOJI, avatarOf, errorMessage } from '~/utils/game'

definePageMeta({ requiresAuth: true })

const api = useApi()
const { me, refresh, updateProfile, changePassword, newRecoveryCode, logout } = useAuth()

const username = ref(me.value?.username ?? '')
const avatar = ref(me.value?.avatar ?? 'fox')
const profileMsg = ref<{ kind: 'ok' | 'error'; text: string } | null>(null)
const savingProfile = ref(false)

const current = ref('')
const next = ref('')
const again = ref('')
const passwordMsg = ref<{ kind: 'ok' | 'error'; text: string } | null>(null)
const savingPassword = ref(false)

const recoveryPassword = ref('')
const recoveryCode = ref('')
const recoveryMsg = ref('')
const makingCode = ref(false)

const recent = ref<RecentGame[]>([])
const copied = ref(false)

const stats = computed(() => me.value?.stats)
const winRate = computed(() => {
  const s = stats.value
  return s && s.played ? Math.round((s.wins / s.played) * 100) : 0
})
const changed = computed(() => username.value !== me.value?.username || avatar.value !== me.value?.avatar)

onMounted(async () => {
  const fresh: Me | null = await refresh()
  if (fresh) {
    username.value = fresh.username
    avatar.value = fresh.avatar
  }
  try {
    recent.value = await api<RecentGame[]>('/games/recent')
  } catch {
    recent.value = []
  }
})

async function saveProfile() {
  profileMsg.value = null
  if (!/^[A-Za-z0-9_]{3,20}$/.test(username.value.trim())) {
    profileMsg.value = { kind: 'error', text: 'Usernames are 3 to 20 letters, numbers or underscores.' }
    return
  }
  savingProfile.value = true
  try {
    await updateProfile({ username: username.value.trim(), avatar: avatar.value })
    profileMsg.value = { kind: 'ok', text: 'Saved! Looking good. ✨' }
  } catch (e) {
    profileMsg.value = { kind: 'error', text: errorMessage(e) }
  } finally {
    savingProfile.value = false
  }
}

async function savePassword() {
  passwordMsg.value = null
  if (next.value !== again.value) {
    passwordMsg.value = { kind: 'error', text: 'The two new passwords do not match.' }
    return
  }
  savingPassword.value = true
  try {
    const result = await changePassword(current.value, next.value)
    passwordMsg.value = { kind: 'ok', text: result.detail }
    current.value = next.value = again.value = ''
  } catch (e) {
    passwordMsg.value = { kind: 'error', text: errorMessage(e) }
  } finally {
    savingPassword.value = false
  }
}

async function makeRecoveryCode() {
  recoveryMsg.value = ''
  makingCode.value = true
  try {
    recoveryCode.value = await newRecoveryCode(recoveryPassword.value)
    recoveryPassword.value = ''
  } catch (e) {
    recoveryMsg.value = errorMessage(e)
  } finally {
    makingCode.value = false
  }
}

async function copyTag() {
  try {
    await navigator.clipboard.writeText(me.value?.game_tag ?? '')
    copied.value = true
    setTimeout(() => (copied.value = false), 1500)
  } catch {}
}

async function signOut() {
  await logout()
  await navigateTo('/login')
}
</script>

<template>
  <div class="page">
    <section class="hero on-dark">
      <div class="big-avatar" aria-hidden="true">{{ avatarOf(avatar) }}</div>
      <div>
        <h1>{{ me?.username }}</h1>
        <div class="row">
          <span>In-game ID:</span>
          <span class="tag id">{{ me?.game_tag }}</span>
          <button class="btn ghost small" @click="copyTag">{{ copied ? '✔ Copied' : '📋 Copy' }}</button>
        </div>
      </div>
    </section>

    <section class="stats">
      <div class="card stat"><div class="n">{{ stats?.points ?? 0 }}</div><div>Points</div></div>
      <div class="card stat"><div class="n">{{ stats?.wins ?? 0 }}</div><div>Wins</div></div>
      <div class="card stat"><div class="n">{{ stats?.played ?? 0 }}</div><div>Games</div></div>
      <div class="card stat"><div class="n">{{ winRate }}%</div><div>Win rate</div></div>
      <div class="card stat"><div class="n">{{ stats?.best ?? '—' }}</div><div>Best (questions)</div></div>
    </section>

    <div class="grid">
      <section class="card stack">
        <h2>🎨 Your look</h2>
        <AvatarPicker v-model="avatar" />
        <form class="stack" @submit.prevent="saveProfile">
          <label class="field">
            <span>Username</span>
            <input v-model="username" class="input" maxlength="20" autocomplete="nickname" required>
            <small>3–20 letters, numbers or _. Your in-game ID never changes.</small>
          </label>
          <p v-if="profileMsg" class="message" :class="profileMsg.kind" role="status">{{ profileMsg.text }}</p>
          <button class="btn mint block" :disabled="savingProfile || !changed">{{ savingProfile ? 'Saving…' : '💾 Save' }}</button>
        </form>
      </section>

      <section class="card stack">
        <h2>🔒 Change password</h2>
        <form class="stack" @submit.prevent="savePassword">
          <PasswordInput v-model="current" label="Current password" autocomplete="current-password" />
          <PasswordInput v-model="next" label="New password" autocomplete="new-password" show-strength />
          <PasswordInput v-model="again" label="New password again" autocomplete="new-password" />
          <p v-if="passwordMsg" class="message" :class="passwordMsg.kind" role="status">{{ passwordMsg.text }}</p>
          <button class="btn block" :disabled="savingPassword">{{ savingPassword ? 'Saving…' : '🔑 Change password' }}</button>
        </form>
        <p class="muted small">Email: {{ me?.email }}</p>
        <button class="btn ghost block" @click="signOut">👋 Log out</button>
      </section>
    </div>

    <section class="card stack recovery">
      <h2>🗝️ Recovery code</h2>
      <RecoveryCode v-if="recoveryCode" :code="recoveryCode" :username="me?.username" button="✔ Done" @done="recoveryCode = ''" />
      <template v-else>
        <p v-if="me?.has_recovery_code === false" class="message error">
          You don't have a recovery code yet. Make one now so you can get back in if you forget your password.
        </p>
        <p v-else class="muted">
          Lost your recovery code? Make a new one. The old code stops working straight away.
        </p>
        <form class="row" @submit.prevent="makeRecoveryCode">
          <div class="grow"><PasswordInput v-model="recoveryPassword" label="Your password" autocomplete="current-password" /></div>
          <button class="btn sun make" :disabled="makingCode || !recoveryPassword">{{ makingCode ? 'Making…' : '✨ New code' }}</button>
        </form>
        <p v-if="recoveryMsg" class="message error" role="alert">{{ recoveryMsg }}</p>
      </template>
    </section>

    <section class="card">
      <h2>🕹️ Recent games</h2>
      <p v-if="!recent.length" class="muted">No finished games yet. <NuxtLink to="/play">Play one!</NuxtLink></p>
      <ul v-else class="recent">
        <li v-for="g in recent" :key="g.id" :class="g.status">
          <span class="e" aria-hidden="true">{{ SECRET_EMOJI[g.secret_id] ?? '🎁' }}</span>
          <span class="grow">
            <b>{{ g.answer }}</b>
            <span class="muted"> · {{ CATEGORIES[g.category]?.label }} · {{ g.used }} questions{{ g.hinted ? ' · hint' : '' }}</span>
          </span>
          <span class="result">{{ g.status === 'won' ? `+${g.score}` : 'lost' }}</span>
        </li>
      </ul>
    </section>
  </div>
</template>

<style scoped>
.hero { display: flex; align-items: center; gap: 20px; margin-bottom: 20px; flex-wrap: wrap; }
.hero h1 { margin: 0 0 6px; overflow-wrap: anywhere; }
.big-avatar { font-size: 5rem; background: #fff; border-radius: 30px; width: 120px; height: 120px; display: grid; place-items: center; box-shadow: 0 8px 0 var(--brand-dark); animation: pop-in 0.4s ease both; }
.id { font-size: 1.1rem; }
.stats { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; margin-bottom: 18px; }
.stat { text-align: center; padding: 16px; font-weight: 700; color: var(--ink-soft); }
.stat .n { font-family: var(--font-display); font-size: 2rem; color: var(--brand); }
.grid { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; margin-bottom: 18px; align-items: start; }
.small { font-size: 0.9rem; margin: 0; }
.recovery { margin-bottom: 18px; }
.recovery .row { align-items: flex-end; }
.recovery .make { min-height: 56px; }
.recent { list-style: none; padding: 0; margin: 0; }
.recent li { display: flex; align-items: center; gap: 12px; padding: 12px 6px; border-top: 2px solid var(--cloud); }
.recent .e { font-size: 1.8rem; }
.recent .result { font-family: var(--font-display); font-weight: 700; }
.recent .won .result { color: var(--mint); }
.recent .lost .result { color: var(--grey); }
@media (max-width: 800px) {
  .grid { grid-template-columns: 1fr; }
  .stats { grid-template-columns: repeat(3, 1fr); }
}
</style>
