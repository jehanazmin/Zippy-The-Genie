<script setup lang="ts">
import type { Board, BoardRow } from '~/utils/game'
import { avatarOf, errorMessage } from '~/utils/game'

const api = useApi()
const { me } = useAuth()
const period = ref<'all' | 'week'>('all')
const board = ref<Board | null>(null)
const loading = ref(false)
const error = ref('')

const podium = computed(() => {
  const rows = board.value?.rows ?? []
  return [rows[1], rows[0], rows[2]].filter(Boolean) as BoardRow[]
})
const rest = computed(() => (board.value?.rows ?? []).slice(3))
const mineOutside = computed(() => {
  const mine = board.value?.me
  return mine && !(board.value?.rows ?? []).some((row) => row.me) ? mine : null
})
const MEDALS: Record<number, string> = { 1: '🥇', 2: '🥈', 3: '🥉' }

async function load() {
  loading.value = true
  error.value = ''
  try {
    board.value = await api<Board>('/leaderboard', { query: { period: period.value } })
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    loading.value = false
  }
}

watch(period, load)
onMounted(load)
</script>

<template>
  <div class="page">
    <div class="head on-dark">
      <h1>🏆 Leaderboard</h1>
      <div class="tabs" role="tablist">
        <button role="tab" :aria-selected="period === 'all'" :class="{ on: period === 'all' }" @click="period = 'all'">All time</button>
        <button role="tab" :aria-selected="period === 'week'" :class="{ on: period === 'week' }" @click="period = 'week'">This week</button>
      </div>
    </div>

    <p v-if="error" class="message error">{{ error }}</p>
    <div v-else-if="loading && !board" class="card center"><p>Counting the points… 🧮</p></div>
    <div v-else-if="board && board.rows.length === 0" class="card center empty">
      <div class="big">🌟</div>
      <h2>No winners yet!</h2>
      <p class="muted">Be the first name on the board.</p>
      <NuxtLink to="/play" class="btn sun">🎮 Play now</NuxtLink>
    </div>

    <template v-else-if="board">
      <div class="podium">
        <div v-for="row in podium" :key="row.game_tag" class="spot" :class="[`p${row.rank}`, { me: row.me }]">
          <div class="medal" aria-hidden="true">{{ MEDALS[row.rank] ?? '🏅' }}</div>
          <div class="avatar" aria-hidden="true">{{ avatarOf(row.avatar) }}</div>
          <div class="name">{{ row.username }}<span v-if="row.me"> (you)</span></div>
          <span class="tag">{{ row.game_tag }}</span>
          <div class="pts display">{{ row.points }} <small>pts</small></div>
          <div class="block"><span class="display">{{ row.rank }}</span></div>
        </div>
      </div>

      <div v-if="rest.length || mineOutside" class="card table-card">
        <table>
          <thead>
            <tr><th>#</th><th>Player</th><th>Points</th><th class="hide-sm">Wins</th><th class="hide-sm">Played</th><th>Best</th></tr>
          </thead>
          <tbody>
            <tr v-for="row in rest" :key="row.game_tag" :class="{ me: row.me }">
              <td class="rank">{{ row.rank }}</td>
              <td>
                <span class="mini">{{ avatarOf(row.avatar) }}</span>
                <b>{{ row.username }}</b>
                <span class="tag hide-sm">{{ row.game_tag }}</span>
              </td>
              <td><b>{{ row.points }}</b></td>
              <td class="hide-sm">{{ row.wins }}</td>
              <td class="hide-sm">{{ row.played }}</td>
              <td>{{ row.best ? `${row.best} Q` : '—' }}</td>
            </tr>
            <tr v-if="mineOutside" class="me gap">
              <td class="rank">{{ mineOutside.rank }}</td>
              <td><span class="mini">{{ avatarOf(mineOutside.avatar) }}</span><b>{{ mineOutside.username }} (you)</b></td>
              <td><b>{{ mineOutside.points }}</b></td>
              <td class="hide-sm">{{ mineOutside.wins }}</td>
              <td class="hide-sm">{{ mineOutside.played }}</td>
              <td>{{ mineOutside.best ? `${mineOutside.best} Q` : '—' }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <p class="on-dark center note">
        <template v-if="!me"><NuxtLink to="/register" class="sun-link">Make an account</NuxtLink> to get on the board! · </template>
        Best = fewest questions in a winning game.
      </p>
    </template>
  </div>
</template>

<style scoped>
.head { display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap; margin-bottom: 20px; }
.head h1 { margin: 0; }
.tabs { background: rgba(255, 255, 255, 0.15); padding: 5px; border-radius: 16px; display: flex; gap: 4px; }
.tabs button { border: 0; background: transparent; color: #fff; font: inherit; font-weight: 800; padding: 10px 18px; border-radius: 12px; cursor: pointer; }
.tabs button.on { background: #fff; color: var(--brand-dark); }
.empty .big { font-size: 4rem; }

.podium { display: flex; justify-content: center; align-items: flex-end; gap: 14px; margin: 50px 0 20px; }
.spot { flex: 1; max-width: 220px; text-align: center; color: #fff; animation: rise 0.5s ease both; }
.spot .medal { font-size: 2.2rem; }
.spot .avatar { font-size: 3.4rem; line-height: 1.1; animation: float 3s ease-in-out infinite; }
.spot .name { font-weight: 800; font-size: 1.1rem; margin: 4px 0; overflow-wrap: anywhere; }
.spot .tag { background: rgba(255, 255, 255, 0.2); color: #fff; }
.spot .pts { font-size: 1.6rem; margin: 6px 0; color: var(--sun); }
.spot .block { border-radius: 18px 18px 6px 6px; display: grid; place-items: center; font-size: 2.4rem; color: rgba(255, 255, 255, 0.9); box-shadow: inset 0 -8px 0 rgba(0, 0, 0, 0.12); }
.p1 .block { height: 140px; background: linear-gradient(180deg, #ffd23f, #f0b400); }
.p2 .block { height: 105px; background: linear-gradient(180deg, #d9def0, #aab2cf); }
.p3 .block { height: 80px; background: linear-gradient(180deg, #f2a66b, #d27a3b); }
.p1 { animation-delay: 0.15s; }
.p1 .avatar { font-size: 4.2rem; }
.spot.me .name { color: var(--sun); }

.table-card { padding: 8px; overflow-x: auto; }
table { width: 100%; border-collapse: collapse; }
th { text-align: left; font-size: 0.85rem; color: var(--ink-soft); text-transform: uppercase; letter-spacing: 0.5px; padding: 12px; }
td { padding: 12px; border-top: 2px solid var(--cloud); vertical-align: middle; }
td .mini { font-size: 1.5rem; margin-right: 8px; vertical-align: middle; }
td .tag { margin-left: 8px; }
.rank { font-family: var(--font-display); font-weight: 700; font-size: 1.2rem; color: var(--brand); width: 48px; }
tr.me td { background: #fff8d9; }
tr.gap td { border-top: 3px dashed var(--line); }
.note { margin-top: 18px; font-weight: 700; }
.sun-link { color: var(--sun); }
@media (max-width: 600px) {
  .hide-sm { display: none; }
  .podium { gap: 8px; }
  .spot .tag { display: none; }
}
</style>
