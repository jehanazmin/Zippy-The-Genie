<script setup lang="ts">
import { AVATARS } from '~/utils/game'

const model = defineModel<string>({ required: true })
</script>

<template>
  <div class="grid" role="radiogroup" aria-label="Choose your avatar">
    <button
      v-for="(emoji, key) in AVATARS"
      :key="key"
      type="button"
      role="radio"
      :aria-checked="model === key"
      :aria-label="key"
      :class="{ picked: model === key }"
      @click="model = key"
    >
      {{ emoji }}
    </button>
  </div>
</template>

<style scoped>
.grid { display: grid; grid-template-columns: repeat(6, 1fr); gap: 10px; }
button {
  font-size: 2rem;
  aspect-ratio: 1;
  border-radius: 18px;
  border: 3px solid var(--line);
  background: var(--cloud);
  cursor: pointer;
  transition: transform 0.12s, border-color 0.12s, background 0.12s;
}
button:hover { transform: scale(1.08) rotate(-4deg); }
button.picked { border-color: var(--brand); background: #fff; transform: scale(1.1); box-shadow: 0 6px 0 var(--brand-dark); }
@media (max-width: 480px) { .grid { grid-template-columns: repeat(4, 1fr); } }
</style>
