import { useEffect, useState } from 'react'
import { X, FileText, Loader2 } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

interface DocContent {
  doc_id: string
  title: string
  content: string
}

interface Props {
  docId: string | null
  onClose: () => void
}

const DOC_COLORS: Record<string, string> = {
  refund_policy:                'text-orange-400',
  refund_policy_addendum_2024:  'text-yellow-400',
  account_tier_rules:           'text-blue-400',
  shipping_sla:                 'text-green-400',
  warranty_policy:              'text-purple-400',
  fraud_escalation:             'text-red-400',
  cancellation_policy:          'text-pink-400',
  regional_exceptions:          'text-cyan-400',
  returns_procedure:            'text-teal-400',
  dispute_resolution:           'text-indigo-400',
  data_privacy_policy:          'text-zinc-400',
}

export function PolicyViewer({ docId, onClose }: Props) {
  const [doc, setDoc] = useState<DocContent | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!docId) { setDoc(null); setError(''); return }
    setLoading(true)
    setError('')

    // Serve from /policies/*.md (copied to public/ — no backend restart needed)
    fetch(`/policies/${docId}.md`)
      .then(async (res) => {
        if (!res.ok) throw new Error(`${res.status}`)
        const content = await res.text()
        const titleLine = content.split('\n').find((l) => l.startsWith('# '))
        const title = titleLine ? titleLine.replace(/^#\s+/, '') : docId
        setDoc({ doc_id: docId, title, content })
        setError('')
      })
      .catch(() => {
        setDoc(null)
        setError(`Could not load "${docId}.md". Rebuild the frontend or check public/policies/.`)
      })
      .finally(() => setLoading(false))
  }, [docId])

  if (!docId) return null

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 z-40 bg-black/50 backdrop-blur-sm"
        onClick={onClose}
      />

      {/* Drawer */}
      <div className="fixed inset-y-0 right-0 z-50 w-full max-w-2xl bg-zinc-950 border-l border-zinc-800 flex flex-col shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-zinc-800 shrink-0">
          <div className="flex items-center gap-3 min-w-0">
            <FileText
              size={16}
              className={DOC_COLORS[docId ?? ''] ?? 'text-zinc-500'}
            />
            <div className="min-w-0">
              <p className="text-sm font-semibold text-zinc-100 truncate">
                {loading ? 'Loading…' : doc?.title ?? docId}
              </p>
              <p className="text-xs font-mono text-zinc-500">{docId}.md</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="shrink-0 p-1.5 rounded-lg text-zinc-500 hover:text-zinc-300 hover:bg-zinc-800 transition-colors"
          >
            <X size={16} />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto px-8 py-6">
          {loading && (
            <div className="flex items-center justify-center py-20 gap-3 text-zinc-500">
              <Loader2 size={18} className="animate-spin" />
              <span className="text-sm">Loading document…</span>
            </div>
          )}

          {!loading && doc && (
            <div className="max-w-none">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                  h1: ({ children }) => (
                    <h1 className="text-xl font-bold text-zinc-50 mb-6 pb-3 border-b border-zinc-800">
                      {children}
                    </h1>
                  ),
                  h2: ({ children }) => (
                    <h2 className="text-base font-semibold text-zinc-100 mt-8 mb-3">
                      {children}
                    </h2>
                  ),
                  h3: ({ children }) => (
                    <h3 className="text-sm font-semibold text-zinc-200 mt-5 mb-2">
                      {children}
                    </h3>
                  ),
                  p: ({ children }) => (
                    <p className="text-sm text-zinc-300 leading-relaxed mb-3">{children}</p>
                  ),
                  strong: ({ children }) => (
                    <strong className="font-semibold text-zinc-100">{children}</strong>
                  ),
                  ul: ({ children }) => (
                    <ul className="my-3 space-y-1.5 pl-4 list-disc marker:text-zinc-600">
                      {children}
                    </ul>
                  ),
                  ol: ({ children }) => (
                    <ol className="my-3 space-y-1.5 pl-4 list-decimal marker:text-zinc-600">
                      {children}
                    </ol>
                  ),
                  li: ({ children }) => (
                    <li className="text-sm text-zinc-300 leading-relaxed">{children}</li>
                  ),
                  blockquote: ({ children }) => (
                    <blockquote className="border-l-2 border-zinc-600 pl-4 py-1 my-4 text-zinc-400 italic text-sm bg-zinc-900/50 rounded-r">
                      {children}
                    </blockquote>
                  ),
                  code: ({ children }) => (
                    <code className="font-mono text-xs bg-zinc-800 text-zinc-300 px-1.5 py-0.5 rounded">
                      {children}
                    </code>
                  ),
                  table: ({ children }) => (
                    <div className="overflow-x-auto my-4 rounded-lg border border-zinc-800">
                      <table className="w-full text-xs">{children}</table>
                    </div>
                  ),
                  th: ({ children }) => (
                    <th className="text-left px-4 py-2.5 font-medium text-zinc-400 bg-zinc-900 border-b border-zinc-800">
                      {children}
                    </th>
                  ),
                  td: ({ children }) => (
                    <td className="px-4 py-2.5 text-zinc-300 border-b border-zinc-800/50">
                      {children}
                    </td>
                  ),
                  hr: () => <hr className="border-zinc-800 my-6" />,
                }}
              >
                {doc.content}
              </ReactMarkdown>
            </div>
          )}

          {!loading && !doc && (
            <div className="flex flex-col items-center justify-center py-20 text-zinc-500 gap-2 text-center px-6">
              <span className="text-2xl">⚠️</span>
              <p className="text-sm">{error || 'Document not found.'}</p>
              <p className="text-xs text-zinc-600">
                Restart the backend server and try again.
              </p>
            </div>
          )}
        </div>
      </div>
    </>
  )
}
