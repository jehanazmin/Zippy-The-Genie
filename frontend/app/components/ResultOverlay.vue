<script setup lang="ts">
import type { Game } from '~/utils/game'
import { SECRET_EMOJI, winTitle } from '~/utils/game'

const props = defineProps<{ game: Game }>()
const emit = defineEmits<{ again: []; close: [] }>()

const won = computed(() => props.game.status === 'won')
const title = computed(() => winTitle(props.game.used))
const emoji = computed(() => SECRET_EMOJI[props.game.answer_id ?? ''] ?? '🎁')
const shownScore = ref(0)
const LOSE_LINES = [
  'So close! Every detective learns from a tricky case.',
  'Phew, that was a tough one! Want a rematch?',
  'Good thinking! Try starting with big questions like "Is it alive?"',
]
const loseLine = LOSE_LINES[Math.floor(Math.random() * LOSE_LINES.length)]
const again = ref<HTMLButtonElement | null>(null)

onMounted(() => {
  again.value?.focus()
  if (!won.value) return
  const target = props.game.score
  const started = performance.now()
  const step = (now: number) => {
    const t = Math.min((now - started) / 1200, 1)
    shownScore.value = Math.round(target * (1 - Math.pow(1 - t, 3)))
    if (t < 1) requestAnimationFrame(step)
  }
  setTimeout(() => requestAnimationFrame(step), 700)
})
</script>

<template>
  <div class="overlay" role="dialog" aria-modal="true" :aria-label="won ? 'You won' : 'Game over'" @keydown.esc="emit('close')">
    <div class="panel" :class="won ? 'won' : 'lost'">
      <div class="reveal" aria-hidden="true">{{ emoji }}</div>
      <template v-if="won">
        <div class="stars" aria-hidden="true">
          <span v-for="n in 3" :key="n" :class="{ on: n <= title.stars }" :style="{ animationDelay: `${0.5 + n * 0.2}s` }">★</span>
        </div>
        <h2>{{ title.emoji }} {{ title.title }}</h2>
        <p>It was <strong>{{ game.answer }}</strong>! You found it in <strong>{{ game.used }}</strong> question{{ game.used === 1 ? '' : 's' }}.</p>
        <div class="score">
          <span class="num">+{{ shownScore }}</span>
          <span>points</span>
        </div>
        <p v-if="game.hinted" class="small">Hint used: −15 points</p>
      </template>
      <template v-else>
        <h2>😮 Out of questions!</h2>
        <p>I was thinking of <strong>{{ game.answer }}</strong>.</p>
        <p class="small">{{ loseLine }}</p>
      </template>
      <div class="row actions">
        <button ref="again" class="btn sun grow" @click="emit('again')">🔁 Play again</button>
        <NuxtLink to="/leaderboard" class="btn ghost grow">🏆 Leaderboard</NuxtLink>
      </div>
      <button class="close" aria-label="Close" @click="emit('close')">✕</button>
    </div>
  </div>
</template>

<style scoped>
.overlay {
  position: fixed;
  inset: 0;
  background: rgba(20, 10, 60, 0.55);
  backdrop-filter: blur(4px);
  display: grid;
  place-items: center;
  z-index: 50;
  padding: 18px;
}
.panel {
  position: relative;
  background: #fff;
  border-radius: 28px;
  padding: 32px 28px 28px;
  max-width: 440px;
  width: 100%;
  text-align: center;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.35);
  animation: pop-in 0.45s ease both;
}
.won { border: 5px solid var(--sun); }
.lost { border: 5px solid var(--line); }
.reveal { font-size: 6rem; line-height: 1; margin-top: -80px; filter: drop-shadow(0 8px 10px rgba(0, 0, 0, 0.25)); }
.won .reveal { animation: spin-in 0.9s cubic-bezier(0.2, 0.9, 0.3, 1.2) both; }
.lost .reveal { animation: pop-in 0.5s ease both, wiggle 0.5s 0.5s ease-in-out 2; }
.stars { font-size: 2.4rem; letter-spacing: 6px; margin: 6px 0; }
.stars span { color: var(--line); display: inline-block; }
.stars span.on { color: var(--sun); animation: pop-in 0.4s ease both; text-shadow: 0 3px 0 var(--sun-dark); }
h2 { font-size: 1.9rem; }
.score { display: flex; justify-content: center; align-items: baseline; gap: 8px; font-weight: 800; color: var(--ink-soft); }
.num { font-family: var(--font-display); font-size: 3rem; color: var(--mint); }
.small { font-size: 0.95rem; color: var(--ink-soft); }
.actions { margin-top: 18px; }
.close { position: absolute; top: 12px; right: 12px; border: 0; background: var(--cloud); border-radius: 50%; width: 36px; height: 36px; cursor: pointer; font-size: 1rem; }
</style>
