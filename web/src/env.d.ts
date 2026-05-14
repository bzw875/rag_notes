/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** API origin + path prefix, e.g. `https://example.com` or `/api` (default in dev). */
  readonly VITE_API_BASE?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
