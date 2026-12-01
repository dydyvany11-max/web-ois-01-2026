export default defineEventHandler(async (event) => {
  const path = getRouterParam(event, 'path') ?? ''
  if (!/^(seats|events\/\d+\/viewers)$/.test(path)) {
    throw createError({ status: 404, statusText: 'Not Found' })
  }
  const { apiInternalUrl } = useRuntimeConfig(event)
  const upstream = new AbortController()
  event.node.res.once('close', () => upstream.abort())
  return proxyRequest(event, `${apiInternalUrl}/api/live/${path}`, {
    fetchOptions: { signal: upstream.signal },
  })
})
