<script setup lang="ts">
const props = defineProps<{ code: string; username?: string; button?: string }>()
const emit = defineEmits<{ done: [] }>()

const saved = ref(false)
const copied = ref(false)

async function copy() {
  try {
    await navigator.clipboard.writeText(props.code)
    copied.value = true
    setTimeout(() => (copied.value = false), 1500)
  } catch {}
}

function download() {
  const text = `Twenty Questions recovery code${props.username ? ` for ${props.username}` : ''}\n\n${props.code}\n\n`
    + 'Use it on the "Forgot your password?" page. It works once, then you get a new one.\n'
  const url = URL.createObjectURL(new Blob([text], { type: 'text/plain' }))
  const link = document.createElement('a')
  link.href = url
  link.download = 'twenty-questions-recovery-code.txt'
  link.click()
  URL.revokeObjectURL(url)
}
</script>

<template>
  <div class="stack recovery">
    <p class="message info">
      🗝️ This is your <b>secret recovery code</b>. If you ever forget your password, it's the only way back in.
      <b>Write it down or save it now</b>: we can't show it again.
    </p>
    <div class="code" aria-label="Recovery code">{{ code }}</div>
    <div class="row">
      <button type="button" class="btn ghost small grow" @click="copy">{{ copied ? '✔ Copied' : '📋 Copy' }}</button>
      <button type="button" class="btn ghost small grow" @click="download">💾 Download</button>
    </div>
    <label class="check">
      <input v-model="saved" type="checkbox">
      <span>I saved my recovery code somewhere safe</span>
    </label>
    <button class="btn sun block" :disabled="!saved" @click="emit('done')">{{ button ?? "🎮 Let's play" }}</button>
  </div>
</template>

<style scoped>
.recovery { animation: pop-in 0.35s ease both; }
.code {
  font-family: ui-monospace, 'SFMono-Regular', Menlo, Consolas, monospace;
  font-size: clamp(1.2rem, 5vw, 1.7rem);
  font-weight: 800;
  letter-spacing: 2px;
  text-align: center;
  background: #fff8d9;
  border: 3px dashed var(--sun-dark);
  border-radius: 16px;
  padding: 16px 10px;
  user-select: all;
  overflow-wrap: anywhere;
}
.check { display: flex; gap: 10px; align-items: center; font-weight: 700; cursor: pointer; }
.check input { width: 22px; height: 22px; accent-color: var(--brand); }
</style>
