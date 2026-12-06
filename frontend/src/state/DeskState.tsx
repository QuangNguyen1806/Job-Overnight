import {
  createContext,
  useContext,
  useState,
  type ReactNode,
} from 'react'

import {
  confirmBlockReason,
  initialApplications,
  initialCheckIns,
  type Application,
  type CheckIn,
} from '../data/mock'

import { useResume } from '../hooks/useResume'

type DeskContextValue = ReturnType<typeof useResume> & {
  applications: Application[]
  checkIns: CheckIn[]

  confirmSubmission: (applicationId: string) => string

  setFrequency: (days: number) => string | null

  saveFeedback: (
    checkInId: string,
    feedback: string
  ) => string | null
}

const DeskContext = createContext<DeskContextValue | null>(null)

export function DeskProvider({ children }: { children: ReactNode }) {
  const resumeState = useResume()
  const [applications, setApplications] = useState(initialApplications)
  const [checkIns, setCheckIns] = useState(initialCheckIns)

 const value: DeskContextValue = {
  ...resumeState,
  applications,
  checkIns,

  confirmSubmission: (applicationId) => {
        const application = applications.find((item) => item.application_id === applicationId)
        if (!application) return 'Application not found.'
        const blocked = confirmBlockReason(application)
        if (blocked === 'Submission was already confirmed.') return blocked
        if (blocked) return blocked
        setApplications((current) =>
          current.map((item) =>
            item.application_id === application.application_id
              ? {
                  ...item,
                  status: 'approved',
                  autofill_status: 'completed',
                  submission_status: 'submitted',
                  submitted_at: 'Just now',
                  message: 'Manual submission confirmed successfully. Your follow-up check-in is scheduled.',
                }
              : item,
          ),
        )
        setCheckIns((current) => {
          const open = current.find(
            (item) =>
              item.application_id === null &&
              (item.completion_status === 'pending' ||
                item.completion_status === 'failed' ||
                item.completion_status === 'sent'),
          )
          if (open) return current
          return [
            {
              check_in_id: `check-${application.application_id}`,
              due_label: 'Scheduled after this submission',
              completion_status: 'pending',
              frequency_in_days: current[0]?.frequency_in_days ?? 14,
              user_feedback: null,
              application_id: null,
            },
            ...current,
          ]
        })
        return 'Manual submission confirmed successfully. Your follow-up check-in is scheduled.'
      },
      setFrequency: (days) => {
        if (!Number.isInteger(days) || days < 1 || days > 365) {
          return 'frequency must be between 1 and 365 days'
        }
        setCheckIns((current) => {
          const open = current.find(
            (item) => item.completion_status === 'pending' || item.completion_status === 'failed',
          )
          if (!open) {
            return [
              {
                check_in_id: 'check-new',
                due_label: `Due in ${days} days`,
                completion_status: 'pending',
                frequency_in_days: days,
                user_feedback: null,
                application_id: null,
              },
              ...current.map((item) => ({ ...item, frequency_in_days: days })),
            ]
          }
          return current.map((item) => ({ ...item, frequency_in_days: days }))
        })
        return null
      },
      saveFeedback: (checkInId, feedback) => {
        const target = checkIns.find((item) => item.check_in_id === checkInId)
        if (!target) return 'check-in not found'
        if (target.completion_status !== 'sent') {
          return 'feedback can only be recorded for a check-in that was sent'
        }
        const trimmed = feedback.trim()
        if (!trimmed) return 'Feedback is required.'
        setCheckIns((current) => {
          const completed = current.map((item) =>
            item.check_in_id === checkInId
              ? { ...item, completion_status: 'completed' as const, user_feedback: trimmed }
              : item,
          )
          const stillOpen = completed.some(
            (item) =>
              item.application_id === null &&
              (item.completion_status === 'pending' || item.completion_status === 'failed'),
          )
          if (stillOpen) return completed
          return [
            {
              check_in_id: `check-next-${checkInId}`,
              due_label: `Due in ${target.frequency_in_days} days`,
              completion_status: 'pending',
              frequency_in_days: target.frequency_in_days,
              user_feedback: null,
              application_id: null,
            },
            ...completed,
          ]
        })
        return null
      },
  }

  return <DeskContext.Provider value={value}>{children}</DeskContext.Provider>
}

export function useDesk() {
  const value = useContext(DeskContext)
  if (!value) throw new Error('useDesk must be used inside DeskProvider')
  return value
}
