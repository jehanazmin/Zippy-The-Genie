<script setup lang="ts">
defineProps<{ title: string; emoji?: string; subtitle?: string }>()
</script>

<template>
  <div class="page">
    <div class="narrow">
      <div class="card stack auth">
        <div class="center">
          <div class="emoji float" aria-hidden="true">{{ emoji ?? '🧞' }}</div>
          <h1>{{ title }}</h1>
          <p v-if="subtitle" class="muted">{{ subtitle }}</p>
        </div>
        <slot />
      </div>
      <div class="below">
        <slot name="below" />
      </div>
    </div>
  </div>
</template>

<style scoped>
.auth { animation: rise 0.35s ease both; }
.emoji { font-size: 4rem; line-height: 1; margin-bottom: 8px; }
h1 { font-size: 2rem; }
.below { text-align: center; color: #fff; margin-top: 18px; font-weight: 700; }
.below :deep(a) { color: var(--sun); }
</style>
