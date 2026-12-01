type ApiParticipant = { user_id: number; full_name: string; created_at: string; email: string }

export default defineEventHandler(async (event) => {
  const id = idParam(event)
  const result = await callApi<ApiParticipant[]>(event, `/api/events/${id}/registrations`)
  setResponseHeader(event, 'Cache-Control', 'private, no-store')
  if (result.status !== 200) {
    setResponseStatus(event, result.status)
    return result.data
  }
  return result.data.map(({ user_id, full_name, created_at }) => ({ user_id, full_name, created_at }))
})
