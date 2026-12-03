<script setup lang="ts">
const { status, open } = useSetup()
const showSetup = computed(() => open.value || Boolean(status.value?.needs_setup))
</script>

<template>
  <NuxtLayout>
    <NuxtPage />
  </NuxtLayout>
  <SetupDialog v-if="showSetup" />
</template>
