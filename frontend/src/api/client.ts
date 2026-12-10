
const API_URL = (
  import.meta.env.VITE_API_URL || 'http://localhost:8000'
).replace(/\/+$/, '')

let accessToken: string | null = null

export function setAccessToken(token: string | null) {
  accessToken = token
}

export class ApiError extends Error {
  status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const headers = new Headers(options.headers)

  if (accessToken) {
    headers.set(
      'Authorization',
      `Bearer ${accessToken}`
    )
  }

  if (options.body && !(options.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json')
  }

  const markStart = `api:${path}:${Date.now()}`
  if (typeof performance !== 'undefined') {
    performance.mark(markStart)
  }

  let response: Response

  try {
    response = await fetch(`${API_URL}${path}`, {
      ...options,
      headers,
    })
  } catch {
    throw new ApiError(
      'Unable to connect to the backend.',
      0
    )
  }

  if (response.status === 204) {
    return undefined as T
  }

  const data = await response.json().catch(() => null)

  if (!response.ok) {
    let message = `Request failed (${response.status})`

    if (typeof data?.detail === 'string') {
      message = data.detail
    } else if (Array.isArray(data?.detail)) {
      message = data.detail
        .map((item: { msg: string }) => item.msg)
        .join(', ')
    }

    if (
      response.status === 401 &&
      accessToken &&
      path !== '/api/auth/login' &&
      path !== '/api/auth/register'
    ) {
      window.dispatchEvent(new Event('auth:expired'))
    }

    throw new ApiError(message, response.status)
  }

  if (typeof performance !== 'undefined') {
    const markEnd = `${markStart}:end`
    performance.mark(markEnd)
    try {
      performance.measure(`api ${path}`, markStart, markEnd)
    } catch {
      // Ignore duplicate measure names in strict dev mode.
    }
  }

  return data as T
}
