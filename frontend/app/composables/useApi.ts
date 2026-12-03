export function useApi() {
  const setup = useSetup()
  return $fetch.create({
    baseURL: '/api',
    headers: { 'X-Twenty': '1' },
    credentials: 'same-origin',
    onResponseError({ response }) {
      const data = response._data as { setup?: boolean; detail?: string } | undefined
      if (data?.setup) setup.show(data.detail ?? '')
    },
  })
}
