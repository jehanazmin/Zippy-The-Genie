<script setup lang="ts">
import { avatarOf } from '~/utils/game'

const { me } = useAuth()
const sound = useSound()
const open = ref(false)
const route = useRoute()

watch(() => route.fullPath, () => { open.value = false })
</script>

<template>
  <header class="bar">
    <NuxtLink to="/" class="logo" aria-label="Twenty Questions home">
      <span class="badge">20</span>
      <span class="word">Questions</span>
    </NuxtLink>

    <button class="menu btn ghost small" :aria-expanded="open" aria-controls="nav" @click="open = !open">
      {{ open ? '✕' : '☰' }}<span class="sr-only">Menu</span>
    </button>

    <nav id="nav" :class="{ open }">
      <NuxtLink to="/play">🎮 Play</NuxtLink>
      <NuxtLink to="/leaderboard">🏆 Leaderboard</NuxtLink>
      <NuxtLink v-if="me" to="/profile" class="who">
        <span class="avatar">{{ avatarOf(me.avatar) }}</span>
        <span>{{ me.username }}</span>
      </NuxtLink>
      <NuxtLink v-else to="/login">🔑 Log in</NuxtLink>
      <NuxtLink to="/settings" aria-label="Settings">⚙️<span class="label">Settings</span></NuxtLink>
      <button class="sound" :aria-label="sound.muted.value ? 'Turn sound on' : 'Turn sound off'" @click="sound.toggle()">
        {{ sound.muted.value ? '🔇' : '🔊' }}
      </button>
    </nav>
  </header>
</template>

<style scoped>
.bar {
  max-width: 1040px;
  margin: 0 auto;
  padding: 16px 18px;
  display: flex;
  align-items: center;
  gap: 16px;
  position: relative;
}
.logo { display: flex; align-items: center; gap: 10px; text-decoration: none; color: #fff; }
.badge {
  font-family: var(--font-display);
  font-weight: 700;
  background: var(--sun);
  color: var(--ink);
  border-radius: 14px;
  padding: 4px 10px;
  font-size: 1.4rem;
  box-shadow: 0 4px 0 var(--sun-dark);
  transform: rotate(-6deg);
}
.word { font-family: var(--font-display); font-weight: 700; font-size: 1.5rem; }
nav { margin-left: auto; display: flex; align-items: center; gap: 6px; }
nav a {
  color: #fff;
  text-decoration: none;
  font-weight: 800;
  padding: 10px 14px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  gap: 8px;
}
nav a:hover, nav a.router-link-active { background: rgba(255, 255, 255, 0.16); }
.avatar { font-size: 1.4rem; line-height: 1; }
.sound { background: rgba(255, 255, 255, 0.16); border: 0; border-radius: 12px; font-size: 1.2rem; padding: 8px 10px; cursor: pointer; }
.menu { display: none; margin-left: auto; }
.label { display: none; }

@media (max-width: 720px) {
  .menu { display: inline-flex; }
  nav {
    display: none;
    position: absolute;
    top: 72px;
    right: 18px;
    left: 18px;
    flex-direction: column;
    align-items: stretch;
    background: var(--brand-dark);
    padding: 10px;
    border-radius: 18px;
    box-shadow: var(--shadow);
    z-index: 20;
  }
  nav.open { display: flex; }
  .label { display: inline; }
}
</style>
