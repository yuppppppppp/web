import type { User } from '~/types/api'

export default defineEventHandler(async (event) => {
  const body = await readBody<{ email: string, full_name: string, password: string }>(event)
  const registration = await callApi(event, '/api/auth/register', { method: 'POST', body })
  if (registration.status !== 201) {
    setResponseStatus(event, registration.status)
    return registration.data
  }

  const login = await callApi<User>(event, '/api/auth/login', {
    method: 'POST',
    body: { email: body.email, password: body.password },
  })
  if (login.status !== 201) {
    setResponseStatus(event, 502)
    return { detail: 'Аккаунт создан, но автоматический вход не удался. Войдите со страницы входа.' }
  }
  return login.data
})
