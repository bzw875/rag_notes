export type Citation = {
  path: string
  heading: string
  snippet: string
}

/** Streaming / structured reply from /ask */
export type AnswerBlock =
  | { type: 'thinking'; thinking: string; signature?: string }
  | { type: 'text'; text: string }

export type AskResponse = {
  /** Plain string (legacy) or ordered blocks (thinking + text) */
  answer: string | AnswerBlock[]
  citations: Citation[]
}

export type ReindexResponse = {
  changed_files: number
  deleted_files: number
  indexed_files: number
  indexed_chunks: number
}

function apiBase(): string {
  const raw = import.meta.env.VITE_API_BASE ?? '/api'
  return raw.replace(/\/$/, '')
}

async function json<T>(path: string, init?: RequestInit): Promise<T> {
  const url = `${apiBase()}${path.startsWith('/') ? path : `/${path}`}`
  const headers = new Headers(init?.headers)
  if (init?.body !== undefined && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }
  const res = await fetch(url, { ...init, headers })
  const text = await res.text()
  if (!res.ok) {
    throw new Error(text || `${res.status} ${res.statusText}`)
  }
  return (text ? JSON.parse(text) : {}) as T
}

export function getHealth(): Promise<{ ok: boolean }> {
  return json('/health')
}

export function postReindex(body: {
  config_path?: string
  reset_state?: boolean
}): Promise<ReindexResponse> {
  return json<ReindexResponse>('/reindex', {
    method: 'POST',
    body: JSON.stringify({
      config_path: body.config_path ?? 'config.yaml',
      reset_state: body.reset_state ?? false,
    }),
  })
}

export function postAsk(query: string, config_path = 'config.yaml'): Promise<AskResponse> {
  return json<AskResponse>('/ask', {
    method: 'POST',
    body: JSON.stringify({ query, config_path }),
  })
}
