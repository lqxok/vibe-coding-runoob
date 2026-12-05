export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8001'
).replace(/\/+$/, '')

export const ACCESS_TOKEN_REQUIRED_EVENT = 'app-access-token-required'
export const ACCESS_TOKEN_STORAGE_KEY = 'app_access_token'

let accessTokenRequest: Promise<string> | null = null
let resolveAccessTokenRequest: ((token: string) => void) | null = null

function requestAccessToken(): Promise<string> {
  if (!accessTokenRequest) {
    accessTokenRequest = new Promise((resolve) => {
      resolveAccessTokenRequest = resolve
    })
    window.dispatchEvent(new Event(ACCESS_TOKEN_REQUIRED_EVENT))
  }
  return accessTokenRequest
}

export function acceptAccessToken(token: string): void {
  localStorage.setItem(ACCESS_TOKEN_STORAGE_KEY, token)
  resolveAccessTokenRequest?.(token)
  resolveAccessTokenRequest = null
  accessTokenRequest = null
}

export async function apiFetch(url: string, options: RequestInit = {}): Promise<Response> {
  const send = (token: string | null): Promise<Response> => {
    const headers = new Headers(options.headers)
    if (token) {
      headers.set('X-Access-Token', token)
    } else {
      headers.delete('X-Access-Token')
    }
    return fetch(url, { ...options, headers })
  }

  const response = await send(localStorage.getItem(ACCESS_TOKEN_STORAGE_KEY))
  if (response.status !== 401) {
    return response
  }

  const token = await requestAccessToken()
  return send(token)
}
