/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Задаётся в .env.production при production-сборке */
  readonly VITE_APP_BUILD_TAG?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
