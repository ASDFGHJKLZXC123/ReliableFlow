const API_BASE: string = import.meta.env.VITE_API_BASE_URL ?? ''
const STORAGE_KEY = 'rf_admin_api_key'

export function getApiKey(): string | null {
  return localStorage.getItem(STORAGE_KEY)
}

export function setApiKey(key: string): void {
  localStorage.setItem(STORAGE_KEY, key.trim())
}

export function clearApiKey(): void {
  localStorage.removeItem(STORAGE_KEY)
}

export class ApiError extends Error {
  public status: number
  public statusText: string
  public detail: string | null
  public responseBody: unknown

  constructor(
    status: number,
    statusText: string,
    detail: string | null,
    responseBody: unknown,
  ) {
    const message = formatApiErrorMessage({ status, statusText, detail })
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.statusText = statusText
    this.detail = detail
    this.responseBody = responseBody
  }
}

function formatApiErrorMessage({
  status,
  statusText,
  detail,
}: {
  status: number
  statusText: string
  detail: string | null
}): string {
  if (status === 401) {
    return detail
      ? `Unauthorized: ${detail}`
      : `Unauthorized (${status}). Please set a valid API key.`
  }
  if (status === 404) {
    return detail ? `Not found: ${detail}` : `Not found (${status}).`
  }
  return `HTTP ${status} ${statusText}` + (detail ? `: ${detail}` : '')
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const key = getApiKey()
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...(key ? { 'X-Api-Key': key } : {}),
      ...(init?.headers ?? {}),
    },
  })
  if (!res.ok) {
    const text = await res.text().catch(() => '')
    let parsedBody: unknown = null
    let detail: string | null = null
    try {
      parsedBody = JSON.parse(text)
      const json: unknown = parsedBody
      if (json && typeof json === 'object' && 'detail' in json) {
        detail = String((json as Record<string, unknown>).detail)
      }
    } catch {
      if (text.trim()) {
        detail = text.trim()
      }
    }
    if (detail === null && typeof parsedBody === 'string') {
      detail = parsedBody
    }
    throw new ApiError(res.status, res.statusText || 'Request failed', detail, parsedBody)
  }
  if (res.status === 204) return {} as T
  return res.json() as Promise<T>
}
