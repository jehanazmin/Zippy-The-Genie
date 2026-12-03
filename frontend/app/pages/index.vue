<script setup lang="ts">
const { me } = useAuth()
const floaters = ['🐘', '🍕', '🎸', '🌙', '🚲', '🐧', '🍌', '🔭', '☂️'].map((emoji, i) => ({
  emoji,
  style: { top: `${8 + ((i * 37) % 78)}%`, left: `${(i * 23 + 4) % 96}%`, animationDelay: `${i * -0.5}s` },
}))
</script>

<template>
  <div class="page">
    <section class="hero on-dark">
      <div class="floaters" aria-hidden="true">
        <span v-for="(item, i) in floaters" :key="i" :style="item.style">{{ item.emoji }}</span>
      </div>
      <div class="genie float" aria-hidden="true">🧞</div>
      <h1>I'm thinking of something…<br><span class="hl">can you guess it?</span></h1>
      <p class="lead">Ask Zippy the Genie yes-or-no questions. You have <strong>20 questions</strong> to find the secret. Fewer questions means more points!</p>
      <div class="row cta">
        <NuxtLink v-if="me" to="/play" class="btn sun">🎮 Keep playing, {{ me.username }}!</NuxtLink>
        <template v-else>
          <NuxtLink to="/register" class="btn sun">✨ Create a free account</NuxtLink>
          <NuxtLink to="/login" class="btn ghost">🔑 Log in</NuxtLink>
        </template>
      </div>
    </section>

    <section class="steps">
      <div class="card step">
        <div class="big">❓</div>
        <h3>1. Ask</h3>
        <p>"Is it alive?" "Can you eat it?" The genie answers <b>yes</b>, <b>no</b> or <b>sometimes</b>.</p>
      </div>
      <div class="card step">
        <div class="big">💡</div>
        <h3>2. Get a hint</h3>
        <p>Stuck? After 10 questions you can use one hint. It costs a question and a few points.</p>
      </div>
      <div class="card step">
        <div class="big">🎯</div>
        <h3>3. Guess</h3>
        <p>Think you know? Make a guess! A wrong guess uses up one question, so be brave but careful.</p>
      </div>
    </section>

    <section class="card scoring">
      <h2>🏆 How points work</h2>
      <p>Win = <b>50 points</b> + <b>10 for every question you did not use</b>. Using the hint takes away 15. Climb the <NuxtLink to="/leaderboard">leaderboard</NuxtLink> and become a Mind Reader!</p>
    </section>
  </div>
</template>

<style scoped>
.hero { text-align: center; padding: 30px 0 40px; position: relative; }
.genie { font-size: 6rem; line-height: 1; }
.hl { color: var(--sun); }
.lead { font-size: 1.2rem; max-width: 620px; margin: 0 auto 24px; }
.cta { justify-content: center; }
.floaters span {
  position: absolute;
  font-size: 2rem;
  opacity: 0.5;
  animation: float 4s ease-in-out infinite;
}
.steps { display: grid; grid-template-columns: repeat(3, 1fr); gap: 18px; margin-bottom: 18px; }
.step { text-align: center; animation: rise 0.4s ease both; }
.step:nth-child(2) { animation-delay: 0.1s; }
.step:nth-child(3) { animation-delay: 0.2s; }
.big { font-size: 3rem; }
.scoring { text-align: center; }
@media (max-width: 760px) {
  .steps { grid-template-columns: 1fr; }
  .floaters { display: none; }
}
</style>
