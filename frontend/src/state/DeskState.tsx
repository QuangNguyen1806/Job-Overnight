import {
  createContext,
  useContext,
  type ReactNode,
} from 'react'

import { useResume } from '../hooks/useResume'

type DeskContextValue = ReturnType<typeof useResume>

const DeskContext =
  createContext<DeskContextValue | null>(null)

export function DeskProvider({
  children,
}: {
  children: ReactNode
}) {
  const resumeState = useResume()

  return (
    <DeskContext.Provider value={resumeState}>
      {children}
    </DeskContext.Provider>
  )
}

export function useDesk() {
  const value = useContext(DeskContext)

  if (!value) {
    throw new Error(
      'useDesk must be used inside DeskProvider',
    )
  }

  return value
}