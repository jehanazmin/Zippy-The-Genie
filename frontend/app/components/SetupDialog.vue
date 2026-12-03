<script setup lang="ts">
const { status, message, close } = useSetup()
const firstRun = computed(() => Boolean(status.value?.needs_setup))

function done() {
  close()
}
</script>

<template>
  <div class="overlay" role="dialog" aria-modal="true" aria-labelledby="setup-title">
    <div class="panel card">
      <div class="center">
        <div class="genie" aria-hidden="true">🧞</div>
        <h2 id="setup-title">{{ firstRun ? 'Welcome! One quick setup' : 'Game settings' }}</h2>
        <p v-if="message" class="message error" role="alert">{{ message }}</p>
        <p v-else-if="firstRun" class="muted">Add your OpenAI key so the genie can think. You only do this once.</p>
      </div>
      <SetupForm :first-run="firstRun" @saved="done" />
      <button v-if="!firstRun" class="close" aria-label="Close" @click="close">✕</button>
    </div>
  </div>
</template>

<style scoped>
.overlay {
  position: fixed;
  inset: 0;
  background: rgba(20, 10, 60, 0.6);
  backdrop-filter: blur(4px);
  display: grid;
  place-items: center;
  z-index: 80;
  padding: 18px;
  overflow-y: auto;
}
.panel { position: relative; max-width: 560px; width: 100%; animation: pop-in 0.35s ease both; max-height: calc(100vh - 36px); overflow-y: auto; }
.genie { font-size: 3.4rem; line-height: 1; }
.close { position: absolute; top: 12px; right: 12px; border: 0; background: var(--cloud); border-radius: 50%; width: 36px; height: 36px; cursor: pointer; }
</style>
