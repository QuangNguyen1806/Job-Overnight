import { createContext, useContext, useMemo, useState, type ReactNode } from 'react'
import {
  fieldsFromProfile,
  initialApplications,
  initialCheckIns,
  initialProfile,
  jobs,
  type Application,
  type CheckIn,
  type Profile,
} from '../data/mock'

type DeskContextValue = {
  profile: Profile
  jobs: typeof jobs
  applications: Application[]
  checkIns: CheckIn[]
  saveProfile: (next: Profile) => void
  startApplication: (jobId: string) => string
  updateField: (applicationId: string, key: string, value: string) => void
  approve: (applicationId: string) => void
  submitApplication: (applicationId: string) => void
  saveFeedback: (checkInId: string, feedback: string) => void
  setFrequency: (days: number) => void
}

const DeskContext = createContext<DeskContextValue | null>(null)

export function DeskProvider({ children }: { children: ReactNode }) {
  const [profile, setProfile] = useState(initialProfile)
  const [applications, setApplications] = useState(initialApplications)
  const [checkIns, setCheckIns] = useState(initialCheckIns)

  const value = useMemo<DeskContextValue>(
    () => ({
      profile,
      jobs,
      applications,
      checkIns,
      saveProfile: setProfile,
      startApplication: (jobId) => {
        const existing = applications.find(
          (item) => item.jobId === jobId && item.submissionStatus !== 'submitted',
        )
        if (existing) return existing.id
        const id = `app-${jobId}`
        setApplications((current) => [
          {
            id,
            jobId,
            status: 'pending_review',
            autofillStatus: 'ready_for_review',
            submissionStatus: 'not_submitted',
            fields: fieldsFromProfile(profile),
          },
          ...current,
        ])
        return id
      },
      updateField: (applicationId, key, value) => {
        setApplications((current) =>
          current.map((application) => {
            if (application.id !== applicationId) return application
            return {
              ...application,
              fields: application.fields.map((field) => {
                if (field.key !== key) return field
                const trimmed = value.trim()
                const status = field.required && trimmed === '' ? 'manual_entry_required' : trimmed === '' ? 'pending' : 'valid'
                return { ...field, value, status }
              }),
            }
          }),
        )
      },
      approve: (applicationId) => {
        setApplications((current) =>
          current.map((application) =>
            application.id === applicationId ? { ...application, status: 'approved' } : application,
          ),
        )
      },
      submitApplication: (applicationId) => {
        setApplications((current) =>
          current.map((application) =>
            application.id === applicationId
              ? { ...application, status: 'approved', submissionStatus: 'submitted', autofillStatus: 'completed' }
              : application,
          ),
        )
      },
      saveFeedback: (checkInId, feedback) => {
        setCheckIns((current) =>
          current.map((item) =>
            item.id === checkInId ? { ...item, feedback, status: 'completed' } : item,
          ),
        )
      },
      setFrequency: (days) => {
        setCheckIns((current) => current.map((item) => ({ ...item, frequencyInDays: days })))
      },
    }),
    [applications, checkIns, profile],
  )

  return <DeskContext.Provider value={value}>{children}</DeskContext.Provider>
}

export function useDesk() {
  const value = useContext(DeskContext)
  if (!value) throw new Error('useDesk must be used inside DeskProvider')
  return value
}
