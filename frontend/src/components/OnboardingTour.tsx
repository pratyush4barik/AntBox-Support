import { useEffect } from 'react'
import { driver } from 'driver.js'
import 'driver.js/dist/driver.css'

const STORAGE_KEY = 'opsledger_tour_v1'
const LEGACY_STORAGE_KEY = 'antbox_tour_v1'

export function startTour() {
  const driverObj = driver({
    showProgress: true,
    progressText: '{{current}} / {{total}}',
    nextBtnText: 'Next →',
    prevBtnText: '← Back',
    doneBtnText: 'Got it!',
    animate: true,
    smoothScroll: true,
    overlayColor: '#000',
    overlayOpacity: 0.75,
    popoverClass: 'opsledger-tour',
    onDestroyStarted: () => {
      localStorage.setItem(STORAGE_KEY, '1')
      driverObj.destroy()
    },
    steps: [
      {
        popover: {
          title: '👋 Welcome to OpsLedger',
          description:
            'Your AI-powered e-commerce support agent. It resolves refunds, looks up orders, and enforces policies — all with citations. Let\'s take a quick tour.',
          side: 'over' as 'top',
          align: 'center',
        },
      },
      {
        element: '#onboard-suggestions',
        popover: {
          title: '🚀 Quick Actions',
          description:
            'Start here. Click <strong>Request a refund</strong> for a guided step-by-step flow, or <strong>Defective item</strong> to jump straight to that reason.',
          side: 'top',
          align: 'center',
        },
      },
      {
        element: '#onboard-chat-input',
        popover: {
          title: '💬 Chat Input',
          description:
            'Or type naturally — "I want to return order ORD-004", "What\'s the restocking fee?", etc. The AI retrieves policy rules and checks eligibility in backend code.',
          side: 'top',
          align: 'center',
        },
      },
      {
        element: '#onboard-chaos',
        popover: {
          title: '⚡ Chaos Mode',
          description:
            'Toggle this ON, then try refunding <strong>ORD-CHAOS-503</strong> (retries on failure) or <strong>ORD-CHAOS-TIMEOUT</strong> (auto-compensates a partial write). Tests real fault tolerance.',
          side: 'bottom',
          align: 'end',
        },
      },
      {
        element: '#onboard-nav-orders',
        popover: {
          title: '📦 Orders Tab',
          description:
            'View all 30 seeded orders with purchase dates, delivery status, and refund history. The table updates live after every action you take in chat.',
          side: 'right',
          align: 'center',
        },
      },
      {
        element: '#onboard-nav-policies',
        popover: {
          title: '📋 Policies Tab',
          description:
            'Search all 10 policy documents instantly using BM25 retrieval. Click any document card to open and read the full policy. Citations in chat are also clickable.',
          side: 'right',
          align: 'center',
        },
      },
      {
        popover: {
          title: '✅ You\'re all set!',
          description:
            'Start with a suggestion card or type a message. Every refund decision is backed by policy citations, computed in code — never guessed by the AI.',
          side: 'over' as 'top',
          align: 'center',
        },
      },
    ],
  })

  driverObj.drive()
}

/** Mounts automatically on first visit. Reads from localStorage to skip on return visits. */
export function OnboardingTour() {
  useEffect(() => {
    if (localStorage.getItem(STORAGE_KEY) || localStorage.getItem(LEGACY_STORAGE_KEY)) {
      localStorage.setItem(STORAGE_KEY, '1')
      return
    }

    // Small delay so the page renders before the tour starts
    const t = setTimeout(() => startTour(), 900)
    return () => clearTimeout(t)
  }, [])

  return null
}
