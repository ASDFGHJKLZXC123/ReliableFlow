import { useRef, useState, type FormEvent } from 'react'
import { X } from 'lucide-react'
import { useApiKey } from '../contexts/ApiKeyContext.tsx'

interface ApiKeyModalProps {
  onClose: () => void
}

export default function ApiKeyModal({ onClose }: ApiKeyModalProps) {
  const { apiKey, setApiKey, clearApiKey } = useApiKey()
  const [draft, setDraft] = useState(apiKey ?? '')
  const inputRef = useRef<HTMLInputElement>(null)

  function handleSubmit(e: FormEvent) {
    e.preventDefault()
    if (draft.trim()) {
      setApiKey(draft.trim())
    } else {
      clearApiKey()
    }
    onClose()
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      <div className="absolute inset-0 bg-black/40" onClick={onClose} />
      <div className="relative bg-white rounded-lg shadow-xl w-full max-w-md mx-4 p-6">
        <button
          onClick={onClose}
          className="absolute top-4 right-4 text-gray-400 hover:text-gray-600"
        >
          <X size={18} />
        </button>

        <h2 className="text-base font-semibold text-gray-900 mb-1">Connect to backend</h2>
        <p className="text-sm text-gray-500 mb-4">
          Enter your ReliableFlow API key. It is stored in localStorage for this browser only.
          Leave empty to return to demo mode.
        </p>

        <form onSubmit={handleSubmit} className="space-y-3">
          <input
            ref={inputRef}
            type="password"
            value={draft}
            onChange={e => setDraft(e.target.value)}
            placeholder="rf_live_…"
            spellCheck={false}
            autoComplete="off"
            className="w-full border border-gray-300 rounded px-3 py-2 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-emerald-500 focus:border-transparent"
          />
          <div className="flex gap-2 justify-end">
            {apiKey && (
              <button
                type="button"
                onClick={() => { clearApiKey(); onClose() }}
                className="px-3 py-1.5 text-sm text-red-600 hover:bg-red-50 rounded transition-colors"
              >
                Clear key
              </button>
            )}
            <button
              type="button"
              onClick={onClose}
              className="px-3 py-1.5 text-sm text-gray-600 hover:bg-gray-100 rounded transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-1.5 text-sm bg-emerald-600 text-white rounded hover:bg-emerald-700 transition-colors"
            >
              {draft.trim() ? 'Save key' : 'Use demo mode'}
            </button>
          </div>
        </form>

        <p className="text-xs text-gray-400 mt-4">
          The key is sent as <code className="font-mono">X-Api-Key</code> on every request.
          This is a demo-only pattern — do not use in production without HTTPS.
        </p>
      </div>
    </div>
  )
}
