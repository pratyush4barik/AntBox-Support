import { useState } from 'react'
import { Sidebar } from './components/layout/Sidebar'
import { TopBar } from './components/layout/TopBar'
import { MobileNav } from './components/layout/MobileNav'
import { ChatPanel } from './components/chat/ChatPanel'
import { OrdersTable } from './components/table/OrdersTable'
import { PoliciesPanel } from './components/policies/PoliciesPanel'
import { PolicyViewer } from './components/policies/PolicyViewer'
import { ChaosBanner } from './components/ui/ChaosBanner'
import { OnboardingTour, startTour } from './components/OnboardingTour'
import { useChat } from './hooks/useChat'
import { useHealth } from './hooks/useHealth'
import { useOrders } from './hooks/useOrders'

export default function App() {
  const [chaosMode, setChaosMode] = useState(false)
  const [activeNav, setActiveNav] = useState('chat')
  const [policyDocId, setPolicyDocId] = useState<string | null>(null)

  const backendStatus = useHealth()
  const { messages, loading, loadingMessage, pending, send, confirm, cancelPending } = useChat(chaosMode)
  const { orders, loading: ordersLoading, refresh } = useOrders()

  async function handleSend(text: string) {
    await send(text)
    refresh()
  }

  async function handleConfirm(key: string) {
    await confirm(key)
    refresh()
  }

  return (
    <div className="flex h-screen overflow-hidden bg-base">
      {/* Desktop sidebar — hidden on mobile */}
      <Sidebar active={activeNav} onSelect={setActiveNav} />

      <div className="flex flex-col flex-1 min-w-0">
        <TopBar
          chaosMode={chaosMode}
          onChaosToggle={() => setChaosMode((v) => !v)}
          backendStatus={backendStatus}
          onTour={() => startTour()}
        />

        {chaosMode && <ChaosBanner />}

        {/* Main content — extra bottom padding on mobile for the nav bar */}
        <div className="flex flex-1 min-h-0 pb-14 md:pb-0">

          {/* ── Chat ── */}
          {activeNav === 'chat' && (
            <>
              {/* Chat panel always full width on mobile, flex-1 on desktop */}
              <div className="flex flex-col flex-1 min-w-0 md:border-r md:border-zinc-800">
                <ChatPanel
                  messages={messages}
                  loading={loading}
                  loadingMessage={loadingMessage}
                  pending={pending}
                  chaosMode={chaosMode}
                  onSend={handleSend}
                  onConfirm={handleConfirm}
                  onCancel={cancelPending}
                  onOpenPolicy={setPolicyDocId}
                />
              </div>

              {/* Orders table — hidden on mobile, visible on large screens */}
              <div className="hidden lg:flex flex-col w-[380px] shrink-0">
                <OrdersTable orders={orders} loading={ordersLoading} onRefresh={refresh} />
              </div>
            </>
          )}

          {/* ── Orders ── */}
          {activeNav === 'orders' && (
            <div className="flex-1 min-w-0">
              <OrdersTable orders={orders} loading={ordersLoading} onRefresh={refresh} />
            </div>
          )}

          {/* ── Policies ── */}
          {activeNav === 'policies' && (
            <div className="flex-1 min-w-0">
              <PoliciesPanel onOpenPolicy={setPolicyDocId} />
            </div>
          )}
        </div>
      </div>

      {/* Mobile bottom nav */}
      <MobileNav active={activeNav} onSelect={setActiveNav} />

      {/* First-visit onboarding tour */}
      <OnboardingTour />

      {/* Policy document viewer — slides in from right */}
      <PolicyViewer
        docId={policyDocId}
        onClose={() => setPolicyDocId(null)}
      />
    </div>
  )
}
