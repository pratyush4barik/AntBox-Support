import { Headphones } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { cn } from '../../lib/cn'

export interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  citations?: string[]
  error?: boolean
}

interface Props {
  message: Message
  onOpenPolicy?: (docId: string) => void
}

/** [refund_policy §3.1 Fee Schedule] → markdown link pointing to policy:refund_policy */
function injectCitationLinks(text: string): string {
  return text.replace(
    /\[([a-z_0-9]+)\s+§[\d.A-Za-z]+[^\]]*\]/g,
    (match, docId) => `[${match.slice(1, -1)}](policy:${docId})`
  )
}

function shortCite(cite: string) {
  const m = cite.match(/\[([^\s§\]]+)\s+§([\d.A-Za-z]+)/)
  return m ? `${m[1]} §${m[2]}` : cite.replace(/[\[\]]/g, '')
}

export function MessageBubble({ message, onOpenPolicy }: Props) {
  const isUser = message.role === 'user'

  if (isUser) {
    return (
      <div className="flex justify-end px-4 md:px-0">
        <div className="max-w-[80%] md:max-w-[75%] bg-zinc-700 text-white rounded-2xl rounded-tr-sm px-4 py-2.5 text-sm leading-relaxed">
          <p className="whitespace-pre-wrap break-words">{message.content}</p>
        </div>
      </div>
    )
  }

  const processed = injectCitationLinks(message.content)

  return (
    <div className="flex gap-3 px-4 md:px-0">
      <div className="shrink-0 w-7 h-7 rounded-full bg-accent/20 border border-accent/30 flex items-center justify-center mt-0.5">
        <Headphones size={13} className="text-accent" />
      </div>

      <div className="flex-1 min-w-0 pb-1">
        <div
          className={cn(
            'prose-sm max-w-none',
            message.error ? 'text-red-400' : 'text-zinc-100'
          )}
        >
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            components={{
              p: ({ children }) => (
                <p className="text-sm text-zinc-100 leading-relaxed mb-2 last:mb-0">{children}</p>
              ),
              strong: ({ children }) => (
                <strong className="font-semibold text-zinc-50">{children}</strong>
              ),
              em: ({ children }) => (
                <em className="italic text-zinc-300">{children}</em>
              ),
              ul: ({ children }) => (
                <ul className="my-2 space-y-1.5 pl-1">{children}</ul>
              ),
              ol: ({ children }) => (
                <ol className="my-2 space-y-1.5 pl-1 list-decimal list-inside">{children}</ol>
              ),
              li: ({ children }) => (
                <li className="text-sm text-zinc-200 flex gap-2">
                  <span className="text-zinc-500 shrink-0 mt-0.5">•</span>
                  <span>{children}</span>
                </li>
              ),
              h1: ({ children }) => (
                <h1 className="text-base font-semibold text-zinc-50 mt-3 mb-1">{children}</h1>
              ),
              h2: ({ children }) => (
                <h2 className="text-sm font-semibold text-zinc-100 mt-2 mb-1">{children}</h2>
              ),
              h3: ({ children }) => (
                <h3 className="text-sm font-medium text-zinc-200 mt-2 mb-1">{children}</h3>
              ),
              code: ({ children }) => (
                <code className="font-mono text-xs bg-zinc-800 text-zinc-300 px-1.5 py-0.5 rounded">
                  {children}
                </code>
              ),
              blockquote: ({ children }) => (
                <blockquote className="border-l-2 border-zinc-600 pl-3 my-2 text-zinc-400 italic text-sm">
                  {children}
                </blockquote>
              ),
              a: ({ href, children }) => {
                if (href?.startsWith('policy:')) {
                  const docId = href.slice(7)
                  return (
                    <button
                      onClick={() => onOpenPolicy?.(docId)}
                      className="inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-mono bg-blue-500/10 text-blue-400 border border-blue-500/20 hover:bg-blue-500/20 hover:text-blue-300 transition-colors cursor-pointer"
                    >
                      {children}
                    </button>
                  )
                }
                return (
                  <a href={href} target="_blank" rel="noopener noreferrer" className="text-blue-400 underline underline-offset-2 hover:text-blue-300">
                    {children}
                  </a>
                )
              },
            }}
          >
            {processed}
          </ReactMarkdown>
        </div>

        {/* Standalone citation chips (from tool metadata) */}
        {message.citations && message.citations.length > 0 && (
          <div className="flex flex-wrap gap-1.5 mt-2">
            {message.citations.map((cite, i) => (
              <button
                key={i}
                title={cite}
                onClick={() => {
                  const m = cite.match(/\[([a-z_0-9]+)/)
                  if (m) onOpenPolicy?.(m[1])
                }}
                className="inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-mono bg-blue-500/10 text-blue-400 border border-blue-500/20 hover:bg-blue-500/20 hover:text-blue-300 transition-colors cursor-pointer"
              >
                {shortCite(cite)}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
