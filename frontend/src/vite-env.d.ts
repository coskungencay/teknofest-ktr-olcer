/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Backend API kök adresi (örn. https://ktr-api.onrender.com). Boşsa göreli /api kullanılır. */
  readonly VITE_API_BASE?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
