<script setup lang="ts">
import type { Game, Line } from '~/utils/game'
import { ANSWER_STYLE, CATEGORIES, HOST, QUICK_QUESTIONS, SECRET_EMOJI, avatarOf, errorMessage } from '~/utils/game'

definePageMeta({ requiresAuth: true })

const api = useApi()
const sound = useSound()
const { me } = useAuth()
const route = useRoute()

const game = ref<Game | null>(null)
const loading = ref(true)
const busy = ref(false)
const pending = ref<string | null>(null)
const text = ref('')
const toast = ref('')
const fire = ref(0)
const showResult = ref(false)
const confirmRestart = ref(false)
const welcome = ref(route.query.welcome === '1')
const seen = ref(0)
const log = ref<HTMLElement | null>(null)
const input = ref<HTMLInputElement | null>(null)
let toastTimer: ReturnType<typeof setTimeout> | undefined

const category = computed(() => (game.value ? CATEGORIES[game.value.category] : null))
const playing = computed(() => game.value?.status === 'playing')
const asked = computed(() => new Set((game.value?.history ?? []).filter((l) => l.who === 'you').map((l) => l.text.toLowerCase())))
const hintLeft = computed(() => (game.value ? Math.max(game.value.hint_after - game.value.used, 0) : 0))
const tooShort = computed(() => text.value.trim().length < 2)

function showToast(message: string) {
  toast.value = message
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => (toast.value = ''), 4000)
}

function kind(line: Line) {
  if (line.who === 'you') return 'you'
  if (ANSWER_STYLE[line.text]) return 'answer'
  if (line.text.startsWith('Hint:')) return 'hint'
  if (line.text.startsWith('Congratulations')) return 'win'
  if (line.text.startsWith('Out of questions')) return 'lost'
  return 'host'
}

function scrollDown() {
  nextTick(() => log.value?.scrollTo({ top: log.value.scrollHeight, behavior: 'smooth' }))
}

async function load() {
  loading.value = true
  try {
    game.value = await api<Game | null>('/games/current')
    seen.value = game.value?.history.length ?? 0
    scrollDown()
  } catch (e) {
    showToast(errorMessage(e))
  } finally {
    loading.value = false
  }
}

async function start() {
  confirmRestart.value = false
  showResult.value = false
  busy.value = true
  try {
    game.value = await api<Game>('/games', { method: 'POST' })
    seen.value = 0
    sound.hint()
    nextTick(() => input.value?.focus())
  } catch (e) {
    showToast(errorMessage(e))
  } finally {
    busy.value = false
  }
}

function react(next: Game) {
  const last = next.history[next.history.length - 1]
  if (next.status === 'won') {
    sound.win()
    fire.value++
    setTimeout(() => (showResult.value = true), 900)
    return
  }
  if (next.status === 'lost') {
    sound.lose()
    setTimeout(() => (showResult.value = true), 700)
    return
  }
  const tone = last ? ANSWER_STYLE[last.text]?.tone : undefined
  if (tone === 'yes') sound.yes()
  else if (tone === 'no' || last?.text.startsWith('Nope')) sound.no()
  else if (last?.text.startsWith('Hint:')) sound.hint()
  else sound.maybe()
}

async function move(action: 'ask' | 'guess' | 'hint', words?: string) {
  if (!game.value || busy.value) return
  const line = words?.trim() ?? ''
  if (action !== 'hint' && (line.length < 2 || line.length > 200)) {
    showToast('Type between 2 and 200 characters.')
    return
  }
  busy.value = true
  pending.value = action === 'hint' ? '💡 Can I have a hint, please?' : action === 'guess' ? `Is it ${line}?` : line
  sound.pop()
  seen.value = game.value.history.length
  scrollDown()
  try {
    const next = await api<Game>(`/games/${game.value.id}/${action}`, {
      method: 'POST',
      body: action === 'hint' ? undefined : { text: line },
    })
    pending.value = null
    game.value = next
    if (action !== 'hint') text.value = ''
    react(next)
    scrollDown()
  } catch (e) {
    pending.value = null
    showToast(errorMessage(e))
    if ((e as { status?: number }).status === 409) await load()
  } finally {
    busy.value = false
    if (playing.value) nextTick(() => input.value?.focus())
  }
}

onMounted(load)
onBeforeUnmount(() => clearTimeout(toastTimer))
</script>

<template>
  <div class="page">
    <ConfettiBurst :fire="fire" :emoji="SECRET_EMOJI[game?.answer_id ?? ''] ?? '⭐'" />

    <p v-if="welcome && me" class="message ok welcome" role="status">
      🎉 Welcome, {{ me.username }}! Your in-game ID is <span class="tag">{{ me.game_tag }}</span>.
      <button class="btn ghost small" @click="welcome = false">Got it</button>
    </p>

    <div v-if="loading" class="card center"><p class="display thinking">🧞 Waking up the genie…</p></div>

    <div v-else-if="!game" class="card center start">
      <div class="genie float" aria-hidden="true">🧞</div>
      <h1>Ready to play, {{ me?.username }}?</h1>
      <p class="muted">I'll think of something secret. You get 20 questions to guess it!</p>
      <button class="btn sun" :disabled="busy" @click="start">🎲 Start a new game</button>
    </div>

    <div v-else class="board">
      <section class="card top">
        <div class="cat" :style="{ '--cat': category?.color }">
          <span class="cat-emoji" aria-hidden="true">{{ category?.emoji }}</span>
          <div>
            <div class="muted small">{{ HOST.name }} is thinking of…</div>
            <div class="display cat-label">{{ category?.label }}</div>
          </div>
        </div>
        <QuestionMeter :used="game.used" :max="game.max" :hint-after="game.hint_after" :hinted="game.hinted" />
      </section>

      <section class="card chat">
        <div ref="log" class="log" aria-live="polite" aria-label="Game conversation">
          <div class="line host intro">
            <span class="face" aria-hidden="true">{{ HOST.emoji }}</span>
            <div class="bubble">Hi! I'm thinking of {{ category?.label }}. Ask me yes-or-no questions, or make a guess!</div>
          </div>
          <div
            v-for="(line, i) in game.history"
            :key="i"
            class="line"
            :class="[kind(line), { fresh: i >= seen }]"
          >
            <span class="face" aria-hidden="true">{{ line.who === 'you' ? avatarOf(me?.avatar) : HOST.emoji }}</span>
            <div v-if="kind(line) === 'answer'" class="stamp" :class="ANSWER_STYLE[line.text]!.tone">
              {{ ANSWER_STYLE[line.text]!.emoji }} {{ ANSWER_STYLE[line.text]!.label }}
            </div>
            <div v-else class="bubble">{{ line.text }}</div>
          </div>
          <div v-if="pending" class="line you fresh">
            <span class="face" aria-hidden="true">{{ avatarOf(me?.avatar) }}</span>
            <div class="bubble">{{ pending }}</div>
          </div>
          <div v-if="pending" class="line host fresh">
            <span class="face" aria-hidden="true">{{ HOST.emoji }}</span>
            <div class="bubble dots" aria-label="The genie is thinking"><i /><i /><i /></div>
          </div>
        </div>

        <div v-if="playing" class="controls">
          <div class="chips" aria-label="Quick questions">
            <button
              v-for="q in QUICK_QUESTIONS"
              :key="q"
              class="chip"
              :disabled="busy || asked.has(q.toLowerCase())"
              @click="move('ask', q)"
            >{{ q }}</button>
          </div>
          <form class="ask" @submit.prevent="move('ask', text)">
            <label class="sr-only" for="question">Your question or guess</label>
            <input
              id="question"
              ref="input"
              v-model="text"
              class="input"
              maxlength="200"
              autocomplete="off"
              placeholder="Type a question… or a guess like “banana”"
              :disabled="busy"
            >
            <div class="row buttons">
              <button class="btn" type="submit" :disabled="busy || tooShort">❓ Ask</button>
              <button class="btn coral" type="button" :disabled="busy || tooShort" @click="move('guess', text)">🎯 Guess</button>
              <button
                class="btn sun hint"
                :class="{ ready: game.hint_ready }"
                type="button"
                :disabled="busy || !game.hint_ready"
                :title="game.hinted ? 'You already used your hint' : game.hint_ready ? 'Costs 1 question and 15 points' : `Unlocks in ${hintLeft} more questions`"
                @click="move('hint')"
              >
                💡 {{ game.hinted ? 'Hint used' : game.hint_ready ? 'Hint!' : `Hint in ${hintLeft}` }}
              </button>
            </div>
          </form>
          <div class="restart">
            <template v-if="confirmRestart">
              <span>Start over? This game will count as a loss.</span>
              <button class="btn coral small" @click="start">Yes, new game</button>
              <button class="btn ghost small" @click="confirmRestart = false">Keep playing</button>
            </template>
            <button v-else class="linkish" @click="confirmRestart = true">🔄 Give up and start a new game</button>
          </div>
        </div>
        <div v-else class="controls center">
          <p class="display end">
            {{ game.status === 'won' ? `🏆 You won ${game.score} points!` : `It was ${game.answer}.` }}
          </p>
          <button class="btn sun" :disabled="busy" @click="start">🔁 Play again</button>
        </div>
      </section>
    </div>

    <Transition name="fade">
      <ResultOverlay v-if="showResult && game && !playing" :game="game" @again="start" @close="showResult = false" />
    </Transition>

    <Transition name="fade">
      <div v-if="toast" class="toast" role="alert">{{ toast }}</div>
    </Transition>
  </div>
</template>

<style scoped>
.welcome { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin-bottom: 16px; }
.thinking { font-size: 1.4rem; animation: float 1.5s ease-in-out infinite; }
.start .genie { font-size: 6rem; line-height: 1; }
.board { display: grid; gap: 16px; }
.top { display: flex; gap: 24px; align-items: center; flex-wrap: wrap; padding: 20px 24px; }
.cat { display: flex; align-items: center; gap: 14px; animation: pop-in 0.5s ease both; }
.cat-emoji {
  font-size: 2.4rem;
  width: 64px;
  height: 64px;
  display: grid;
  place-items: center;
  border-radius: 20px;
  background: var(--cat);
  box-shadow: 0 5px 0 rgba(0, 0, 0, 0.15);
}
.cat-label { font-size: 1.7rem; color: var(--cat); }
.small { font-size: 0.9rem; }
.top :deep(.meter) { flex: 1; }

.chat { padding: 0; overflow: hidden; }
.log { height: min(52vh, 480px); overflow-y: auto; padding: 22px; display: flex; flex-direction: column; gap: 12px; background: linear-gradient(180deg, var(--cloud), #fff); }
.line { display: flex; gap: 10px; align-items: flex-end; max-width: 85%; }
.line.you { align-self: flex-end; flex-direction: row-reverse; }
.face { font-size: 1.8rem; line-height: 1; flex: none; }
.bubble { background: #fff; border: 2px solid var(--line); border-radius: 20px 20px 20px 6px; padding: 10px 16px; font-weight: 600; }
.you .bubble { background: var(--brand); color: #fff; border-color: var(--brand); border-radius: 20px 20px 6px 20px; }
.hint .bubble { background: #fff8d9; border-color: var(--sun); }
.win .bubble { background: #e3f8ef; border-color: var(--mint); font-weight: 800; }
.lost .bubble { background: #ffe8eb; border-color: var(--coral); }
.fresh { animation: rise 0.3s ease both; }
.fresh.answer .stamp { animation: pop-in 0.4s ease both; }
.fresh.answer .stamp.no { animation: pop-in 0.3s ease both, shake 0.4s 0.3s ease; }
.stamp {
  font-family: var(--font-display);
  font-weight: 700;
  font-size: 1.3rem;
  padding: 6px 16px;
  border-radius: 14px;
  border: 3px solid;
  transform: rotate(-3deg);
  background: #fff;
}
.stamp.yes { color: var(--mint-dark); border-color: var(--mint); background: #e3f8ef; }
.stamp.no { color: var(--coral-dark); border-color: var(--coral); background: #ffe8eb; }
.stamp.maybe { color: #b35a12; border-color: var(--orange); background: #fff0e3; }
.stamp.unclear { color: var(--ink-soft); border-color: var(--grey); background: var(--cloud); }
.dots { display: flex; gap: 5px; padding: 14px 16px; }
.dots i { width: 9px; height: 9px; border-radius: 50%; background: var(--grey); animation: float 0.9s ease-in-out infinite; }
.dots i:nth-child(2) { animation-delay: 0.15s; }
.dots i:nth-child(3) { animation-delay: 0.3s; }

.controls { padding: 18px 22px 22px; border-top: 3px solid var(--cloud); }
.chips { display: flex; gap: 8px; overflow-x: auto; padding-bottom: 10px; margin-bottom: 6px; }
.chips .chip { flex: none; }
.ask { display: grid; gap: 12px; }
.buttons .btn { flex: 1; }
.hint.ready { animation: glow 1.6s ease-in-out infinite; }
.restart { margin-top: 12px; display: flex; gap: 10px; align-items: center; flex-wrap: wrap; font-weight: 700; color: var(--ink-soft); }
.linkish { background: none; border: 0; color: var(--ink-soft); font: inherit; font-weight: 700; cursor: pointer; text-decoration: underline; padding: 0; }
.end { font-size: 1.4rem; }
.toast {
  position: fixed;
  bottom: 24px;
  left: 50%;
  transform: translateX(-50%);
  background: var(--ink);
  color: #fff;
  padding: 14px 22px;
  border-radius: 16px;
  font-weight: 700;
  box-shadow: var(--shadow);
  z-index: 70;
  max-width: calc(100vw - 32px);
}
@media (max-width: 600px) {
  .line { max-width: 95%; }
  .buttons { display: grid; grid-template-columns: 1fr 1fr; }
  .buttons .hint { grid-column: span 2; }
}
</style>
