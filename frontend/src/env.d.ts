/// <reference types="vite/client" />

interface Window {
    VITE_BACKEND_HOST?: string;
}

interface ImportMetaEnv {
  readonly VITE_BACKEND_HOST: string;
  // 다른 환경 변수가 있다면 여기에 추가하세요.
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
