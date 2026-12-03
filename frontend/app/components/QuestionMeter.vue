<script setup lang="ts">
const props = defineProps<{ used: number; max: number; hintAfter: number; hinted: boolean }>()

const left = computed(() => Math.max(props.max - props.used, 0))
const mood = computed(() => (left.value <= 3 ? 'danger' : left.value <= 8 ? 'warn' : 'ok'))
</script>

<template>
  <div class="meter" :class="mood">
    <div class="count">
      <strong>{{ left }}</strong>
      <span>question{{ left === 1 ? '' : 's' }} left</span>
    </div>
    <ol class="dots" :aria-label="`${props.used} of ${props.max} questions used`">
      <li
        v-for="n in props.max"
        :key="n"
        :class="{ used: n <= props.used, next: n === props.used + 1, hint: n === props.hintAfter }"
        :title="n === props.hintAfter ? 'Your hint unlocks after this one' : undefined"
      >
        <span v-if="n === props.hintAfter" aria-hidden="true">{{ props.hinted ? '✔' : '💡' }}</span>
      </li>
    </ol>
  </div>
</template>

<style scoped>
.meter { display: flex; align-items: center; gap: 16px; flex-wrap: wrap; }
.count { display: flex; align-items: baseline; gap: 6px; font-weight: 800; }
.count strong { font-family: var(--font-display); font-size: 2.2rem; color: var(--mint); transition: color 0.3s; }
.warn .count strong { color: var(--orange); }
.danger .count strong { color: var(--coral); animation: wiggle 0.6s ease-in-out infinite; display: inline-block; }
.dots { list-style: none; padding: 0; margin: 0; display: flex; gap: 5px; flex-wrap: wrap; flex: 1; min-width: 220px; }
.dots li {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: var(--sun);
  box-shadow: inset 0 -3px 0 var(--sun-dark);
  display: grid;
  place-items: center;
  font-size: 0.7rem;
  transition: transform 0.3s, background 0.3s;
}
.dots li.used { background: var(--line); box-shadow: none; transform: scale(0.8); }
.dots li.next { animation: float 1.4s ease-in-out infinite; }
.dots li.hint { outline: 2px dashed var(--brand); outline-offset: 2px; }
</style>
