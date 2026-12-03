<script setup lang="ts">
const model = defineModel<string>({ default: '' })
const props = withDefaults(defineProps<{
  label: string
  autocomplete?: string
  showStrength?: boolean
  required?: boolean
}>(), { autocomplete: 'current-password', showStrength: false, required: true })

const visible = ref(false)
const id = useId()

const strength = computed(() => {
  const value = model.value
  let points = 0
  if (value.length >= 8) points++
  if (value.length >= 12) points++
  if (/[a-z]/i.test(value) && /\d/.test(value)) points++
  if (/[^a-z0-9]/i.test(value) || (/[a-z]/.test(value) && /[A-Z]/.test(value))) points++
  const levels = [
    { label: 'Too short', color: 'var(--coral)' },
    { label: 'Weak', color: 'var(--coral)' },
    { label: 'Okay', color: 'var(--orange)' },
    { label: 'Strong', color: 'var(--mint)' },
    { label: 'Super strong 💪', color: 'var(--mint)' },
  ]
  return { points, ...levels[value.length < 8 ? 0 : points]! }
})
</script>

<template>
  <div class="field">
    <label class="field-label" :for="id">{{ props.label }}</label>
    <div class="wrap">
      <input
        :id="id"
        v-model="model"
        class="input"
        :type="visible ? 'text' : 'password'"
        :autocomplete="props.autocomplete"
        maxlength="300"
        :required="props.required"
      >
      <button type="button" class="eye" :aria-label="visible ? 'Hide password' : 'Show password'" @click="visible = !visible">
        {{ visible ? '🙈' : '👀' }}
      </button>
    </div>
    <div v-if="props.showStrength && model" class="meter" aria-live="polite">
      <div class="bars">
        <i v-for="n in 4" :key="n" :style="{ background: n <= strength.points && model.length >= 8 ? strength.color : 'var(--line)' }" />
      </div>
      <small :style="{ color: strength.color }">{{ strength.label }}</small>
    </div>
    <small v-if="props.showStrength">At least 8 characters, with a letter and a number.</small>
  </div>
</template>

<style scoped>
.field-label { display: block; font-weight: 800; margin-bottom: 6px; }
.wrap { position: relative; }
.wrap .input { padding-right: 56px; }
.eye {
  position: absolute;
  right: 8px;
  top: 50%;
  transform: translateY(-50%);
  border: 0;
  background: transparent;
  font-size: 1.3rem;
  cursor: pointer;
  padding: 6px;
}
.meter { display: flex; align-items: center; gap: 10px; margin-top: 8px; }
.bars { display: flex; gap: 4px; flex: 1; }
.bars i { height: 8px; flex: 1; border-radius: 4px; transition: background 0.2s; }
.meter small { margin: 0; font-weight: 800; }
</style>
