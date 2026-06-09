import { createContext, useContext, useState, type ReactNode } from 'react'
import {
  getApiKey as loadKey,
  setApiKey as saveKey,
  clearApiKey as removeKey,
} from '../api/client.ts'

interface ApiKeyContextValue {
  apiKey: string | null
  setApiKey: (key: string) => void
  clearApiKey: () => void
}

const ApiKeyContext = createContext<ApiKeyContextValue>({
  apiKey: null,
  setApiKey: () => undefined,
  clearApiKey: () => undefined,
})

export function ApiKeyProvider({ children }: { children: ReactNode }) {
  const [apiKey, setApiKeyState] = useState<string | null>(loadKey)

  function setApiKey(key: string) {
    const trimmed = key.trim()
    saveKey(trimmed)
    setApiKeyState(trimmed || null)
  }

  function clearApiKey() {
    removeKey()
    setApiKeyState(null)
  }

  return (
    <ApiKeyContext.Provider value={{ apiKey, setApiKey, clearApiKey }}>
      {children}
    </ApiKeyContext.Provider>
  )
}

export function useApiKey() {
  return useContext(ApiKeyContext)
}
