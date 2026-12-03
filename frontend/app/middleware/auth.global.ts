const GUEST_ONLY = ['/login', '/register', '/forgot-password']

export default defineNuxtRouteMiddleware(async (to) => {
  const { ensure: ensureSetup } = useSetup()
  const { me, ensure } = useAuth()
  await Promise.all([ensureSetup(), ensure()])
  if (to.meta.requiresAuth && !me.value) {
    return navigateTo({ path: '/login', query: { next: to.fullPath } })
  }
  if (GUEST_ONLY.includes(to.path) && me.value) {
    return navigateTo('/play')
  }
})
