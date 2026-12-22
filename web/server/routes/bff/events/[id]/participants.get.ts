import type { Participant } from '~/types/api'

export default defineEventHandler(async (event) => {
  const id = idParam(event)
  const answer = await callApi<Participant[]>(event, `/api/events/${id}/registrations`)
  setResponseStatus(event, answer.status)
  return answer.data
})
