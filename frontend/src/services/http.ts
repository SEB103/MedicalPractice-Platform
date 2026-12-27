import { hasText, language, t } from '../i18n'
/** Minimal same-origin JSON client for /api/v1/ (session cookie + CSRF header). */
export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public fields: Record<string, string[]> = {},
  ) {
    super(message)
  }
}

/**
 * Error from a non-2xx response. A text for the error code (errors.api.<code> in the catalog) wins over
 * the server's message, so known errors read in the visitor's language.
 */
function apiError(status: number, data: Record<string, unknown>): ApiError {
  const code = typeof data.code === 'string' ? data.code : 'error'
  const server = typeof data.message === 'string' && data.message ? data.message : ''
  const message = hasText(`errors.api.${code}`) ? t(`errors.api.${code}`) : server || t('errors.generic')
  return new ApiError(status, code, message, (data.fields as Record<string, string[]>) ?? {})
}

const BASE = '/api/v1/'
const TIMEOUT_MS = 15000

function csrfToken(): string {
  return document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/)?.[1] ?? ''
}

export async function api<T>(
  path: string,
  options: { method?: 'GET' | 'POST' | 'PATCH' | 'DELETE'; body?: unknown; query?: Record<string, string> } = {},
): Promise<T> {
  const method = options.method ?? 'GET'
  if (method !== 'GET' && !csrfToken()) await fetch(BASE + 'auth/csrf/', { credentials: 'same-origin' })
  const url = BASE + path + (options.query ? '?' + new URLSearchParams(options.query).toString() : '')
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS)
  let response: Response
  try {
    response = await fetch(url, {
      method,
      credentials: 'same-origin',
      signal: controller.signal,
      headers: {
        Accept: 'application/json',
        // The server answers in the visitor's language once its messages are translated (stage E4).
        'X-Language': language.value,
        ...(options.body !== undefined ? { 'Content-Type': 'application/json' } : {}),
        ...(method !== 'GET' ? { 'X-CSRFToken': csrfToken() } : {}),
      },
      ...(options.body !== undefined ? { body: JSON.stringify(options.body) } : {}),
    })
  } catch {
    throw new ApiError(0, 'network_error', t('errors.network'))
  } finally {
    clearTimeout(timer)
  }
  if (response.status === 204) return undefined as T
  const data = (await response.json().catch(() => ({}))) as Record<string, unknown>
  if (!response.ok)
    throw apiError(response.status, data)
  return data as T
}

/** First message per field, for showing next to form inputs. */
export function fieldErrors(error: unknown): Record<string, string> {
  if (!(error instanceof ApiError)) return {}
  return Object.fromEntries(
    Object.entries(error.fields).map(([field, messages]) => [field, String([messages].flat()[0])]),
  )
}
