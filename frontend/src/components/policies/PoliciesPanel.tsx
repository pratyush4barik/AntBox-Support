import { FileText, Search, AlertCircle, Loader2 } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { get, post } from '../../lib/api'
import { cn } from '../../lib/cn'

interface PolicyDoc {
  doc_id: string
  title: string
  filename: string
}

interface SearchResult {
  doc_id: string
  section: string
  citation: string
  score: number
  text: string
  should_escalate: boolean
}

const DOC_COLORS: Record<string, string> = {
  refund_policy:                 'text-orange-400',
  refund_policy_addendum_2024:   'text-yellow-400',
  account_tier_rules:            'text-blue-400',
  shipping_sla:                  'text-green-400',
  warranty_policy:               'text-purple-400',
  fraud_escalation:              'text-red-400',
  cancellation_policy:           'text-pink-400',
  regional_exceptions:           'text-cyan-400',
  returns_procedure:             'text-teal-400',
  dispute_resolution:            'text-indigo-400',
  data_privacy_policy:           'text-zinc-400',
}

interface Props {
  onOpenPolicy?: (docId: string) => void
}

export function PoliciesPanel({ onOpenPolicy }: Props) {
  const [docs, setDocs] = useState<PolicyDoc[]>([])
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<SearchResult[]>([])
  const [searching, setSearching] = useState(false)
  const [escalate, setEscalate] = useState(false)
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  // Load document list once
  useEffect(() => {
    get<PolicyDoc[]>('/api/policies/documents')
      .then(setDocs)
      .catch(() => {})
  }, [])

  // Debounced search
  useEffect(() => {
    if (debounceRef.current) clearTimeout(debounceRef.current)
    if (!query.trim()) {
      setResults([])
      setEscalate(false)
      return
    }
    debounceRef.current = setTimeout(async () => {
      setSearching(true)
      try {
        const data = await post<SearchResult[]>('/api/policies/search', {
          query: query.trim(),
          k: 5,
        })
        setResults(data)
        setEscalate(data.some((r) => r.should_escalate))
      } catch {
        setResults([])
      } finally {
        setSearching(false)
      }
    }, 350)
  }, [query])

  return (
    <div className="flex flex-col h-full">
      {/* Search bar */}
      <div className="px-4 py-3 border-b border-border shrink-0">
        <div className="relative">
          <Search
            size={13}
            className="absolute left-2.5 top-1/2 -translate-y-1/2 text-text-muted"
          />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search policy documents…"
            className="w-full pl-8 pr-3 py-1.5 rounded bg-overlay border border-border text-sm text-text-primary placeholder-text-muted focus:outline-none focus:border-zinc-600 transition-colors"
          />
          {searching && (
            <Loader2
              size={12}
              className="absolute right-2.5 top-1/2 -translate-y-1/2 text-text-muted animate-spin"
            />
          )}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto">
        {/* Escalation warning */}
        {escalate && (
          <div className="mx-4 mt-3 flex items-start gap-2 px-3 py-2.5 rounded bg-warn/10 border border-warn/20">
            <AlertCircle size={13} className="text-warn shrink-0 mt-0.5" />
            <p className="text-xs text-warn">
              No policy covers this topic. The agent will say "I don't know" and escalate to Tier-2.
            </p>
          </div>
        )}

        {/* Search results */}
        {query.trim() && results.length > 0 && (
          <div className="p-4 flex flex-col gap-2">
            <p className="text-2xs text-text-muted font-medium uppercase tracking-wide mb-1">
              {results.length} results for "{query}"
            </p>
            {results.map((r, i) => (
              <div
                key={i}
                onClick={() => onOpenPolicy?.(r.doc_id)}
                className="p-3 rounded-lg bg-overlay border border-border hover:border-zinc-600 transition-colors cursor-pointer"
              >
                <div className="flex items-center justify-between mb-1.5">
                  <span
                    className={cn(
                      'text-2xs font-mono font-medium',
                      DOC_COLORS[r.doc_id] ?? 'text-text-secondary'
                    )}
                  >
                    {r.citation}
                  </span>
                  <span className="text-2xs font-mono text-text-muted">
                    score {r.score.toFixed(2)}
                  </span>
                </div>
                <p className="text-xs text-text-secondary leading-relaxed line-clamp-3">
                  {r.text}
                </p>
              </div>
            ))}
          </div>
        )}

        {/* Document grid (shown when no search query) */}
        {!query.trim() && (
          <div className="p-4">
            <p className="text-2xs text-text-muted font-medium uppercase tracking-wide mb-3">
              {docs.length} Policy Documents
            </p>
            <div className="grid grid-cols-1 gap-2">
              {docs.map((doc) => (
                <div
                  key={doc.doc_id}
                  onClick={() => onOpenPolicy?.(doc.doc_id)}
                  className="flex items-center gap-3 px-3 py-2.5 rounded-lg bg-overlay border border-border hover:border-zinc-500 hover:bg-zinc-800/50 transition-colors cursor-pointer"
                >
                  <FileText
                    size={14}
                    className={cn(
                      'shrink-0',
                      DOC_COLORS[doc.doc_id] ?? 'text-text-muted'
                    )}
                  />
                  <div className="min-w-0">
                    <p className="text-xs font-medium text-text-primary truncate">
                      {doc.title}
                    </p>
                    <p className="text-2xs font-mono text-text-muted truncate">
                      {doc.filename}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Empty search result */}
        {query.trim() && !searching && results.length === 0 && !escalate && (
          <div className="flex flex-col items-center justify-center py-12 text-text-muted gap-2">
            <Search size={20} />
            <p className="text-xs">No results</p>
          </div>
        )}
      </div>
    </div>
  )
}
