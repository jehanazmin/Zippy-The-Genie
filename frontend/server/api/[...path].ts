const GAME_ID = '[0-9a-f-]{36}'

const ALLOWED: Array<[string, RegExp]> = [
  ['GET', /^health$/],
  ['GET', /^setup\/status$/],
  ['POST', /^setup\/(test-key|test-email|save)$/],
  ['POST', /^auth\/(register|login|logout|forgot|reset|recover)$/],
  ['GET', /^me$/],
  ['PATCH', /^me$/],
  ['POST', /^me\/(password|recovery-code)$/],
  ['POST', /^games$/],
  ['GET', /^games\/(current|recent)$/],
  ['GET', new RegExp(`^games/${GAME_ID}$`)],
  ['POST', new RegExp(`^games/${GAME_ID}/(ask|guess|hint)$`)],
  ['GET', /^leaderboard$/],
]

export default defineEventHandler((event) => {
  const path = getRouterParam(event, 'path') ?? ''
  if (!ALLOWED.some(([method, pattern]) => method === event.method && pattern.test(path))) {
    throw createError({ statusCode: 404, statusMessage: 'Not found' })
  }
  const { backendUrl } = useRuntimeConfig(event)
  const search = getRequestURL(event).search
  return proxyRequest(event, `${String(backendUrl).replace(/\/$/, '')}/api/${path}${search}`)
})
