import type { User } from '~/types/api'

type RegistrationError = { detail?: { loc?: string[]; type?: string }[] }

export default defineEventHandler(async (event) => {
  const body = await readBody(event)
  const { full_name, email, password } = body ?? {}
  let registration
  try {
    registration = await callApi<RegistrationError>(event, '/api/auth/register', {
      method: 'POST', body: { full_name, email, password },
    })
  }
  catch {
    setResponseStatus(event, 502)
    return { detail: 'Не удалось получить ответ о регистрации. Попробуйте войти, прежде чем повторять регистрацию.' }
  }
  if (registration.status === 409) {
    setResponseStatus(event, 409)
    return { fields: { email: 'Этот email уже зарегистрирован' } }
  }
  if (registration.status === 422) {
    const fields: Record<string, string> = {}
    for (const issue of registration.data?.detail ?? []) {
      const field = issue.loc?.at(-1)
      if (field === 'email') fields.email = 'Проверьте адрес почты'
      if (field === 'password') {
        fields.password = issue.type === 'string_too_long'
          ? 'Пароль — не длиннее 128 символов'
          : 'Пароль — не короче 15 символов'
      }
      if (field === 'full_name') fields.full_name = 'Введите имя длиной от 2 до 200 символов'
    }
    setResponseStatus(event, 422)
    return { detail: 'Проверьте поля формы', fields }
  }
  if (registration.status !== 201) {
    setResponseStatus(event, 502)
    return { detail: 'Не удалось завершить регистрацию. Попробуйте позже.' }
  }
  try {
    const login = await callApi<User>(event, '/api/auth/login', {
      method: 'POST', body: { email, password },
    })
    if (login.status === 201) {
      setResponseStatus(event, 201)
      return login.data
    }
  }
  catch {
    // Успешная регистрация сохраняется, даже если API перестал отвечать на вход.
  }
  setResponseStatus(event, 502)
  return { detail: 'Учётная запись создана. Войдите с указанным паролем.', accountCreated: true }
})
