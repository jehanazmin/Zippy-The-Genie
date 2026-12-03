<script setup lang="ts">
const { status, load } = useSetup()
const saved = ref(false)

onMounted(load)

function done() {
  saved.value = true
  setTimeout(() => (saved.value = false), 3000)
}
</script>

<template>
  <div class="page">
    <div class="narrow wide">
      <div class="card stack">
        <h1>⚙️ Settings</h1>
        <p class="muted">
          Your key and email settings are saved only on this computer, in your own data folder.
          The page never shows your full key again.
        </p>
        <p v-if="status" class="message info">
          Key: <b>{{ status.key_hint ?? (status.practice ? 'practice mode' : 'not set') }}</b> ·
          Model: <b>{{ status.model }}</b> ·
          Password reset email: <b>{{ status.email_on ? status.email : 'off' }}</b>
        </p>
        <p v-if="saved" class="message ok" role="status">✅ Saved!</p>
        <SetupForm v-if="status" @saved="done" />
      </div>
    </div>
  </div>
</template>

<style scoped>
.wide { max-width: 640px; }
</style>
