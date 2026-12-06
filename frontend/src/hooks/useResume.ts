
import {
  useState,
  useEffect,
  useRef,
  useCallback,
} from 'react'

import * as api from '../api/resume'

import type {
  ResumeProfile,
  StoredResume,
  ResumeAnalysis,
  JobComparison,
} from '../types/resume'

function errorMessage(error: unknown): string {
  return error instanceof Error
    ? error.message
    : 'An unexpected error occurred.'
}

export function useResume() {
  const [storedResume, setStoredResume] =
    useState<StoredResume | null>(null)

  const [analysis, setAnalysis] =
    useState<ResumeAnalysis | null>(null)

  const [comparison, setComparison] =
    useState<JobComparison | null>(null)

  const [resumeBusy, setResumeBusy] = useState(true)
  const [resumeError, setResumeError] =
    useState<string | null>(null)

  const requestInProgress = useRef(true)

  const resume = storedResume?.profile ?? null

  function replaceResume(next: StoredResume | null) {
    setStoredResume(next)
    setAnalysis(null)
    setComparison(null)
  }

  // Retrieve the authenticated user's resume on mount.
  useEffect(() => {
    let active = true
    const controller = new AbortController()

    async function load() {
      try {
        const result = await api.getResume(
          controller.signal
        )

        if (active) {
          setStoredResume(result)
          setResumeError(null)
        }
      } catch (error) {
        if (active) {
          setResumeError(errorMessage(error))
        }
      } finally {
        if (active) {
          requestInProgress.current = false
          setResumeBusy(false)
        }
      }
    }

    void load()

    return () => {
      active = false
      controller.abort()
    }
  }, [])

  // Serialize resume operations to avoid conflicting requests.
  const execute = useCallback(
    async (
      operation: () => Promise<void>
    ): Promise<string | null> => {
      if (requestInProgress.current) {
        return 'A resume operation is already running.'
      }

      requestInProgress.current = true
      setResumeBusy(true)
      setResumeError(null)

      try {
        await operation()
        return null
      } catch (error) {
        const message = errorMessage(error)
        setResumeError(message)
        return message
      } finally {
        requestInProgress.current = false
        setResumeBusy(false)
      }
    },
    []
  )

  function refreshResume() {
    return execute(async () => {
      replaceResume(await api.getResume())
    })
  }

  function uploadResume(file: File) {
    return execute(async () => {
      const result = await api.uploadResume(file)
      replaceResume(result)
    })
  }

  function saveResume(next: ResumeProfile) {
    if (!resume) {
      return Promise.resolve('No stored resume.')
    }

    return execute(async () => {
      const result = await api.updateResume(next)
      replaceResume(result)
    })
  }

  function deleteResume() {
    if (!resume) {
      return Promise.resolve('No stored resume.')
    }

    return execute(async () => {
      await api.removeResume()
      replaceResume(null)
    })
  }

  function analyze() {
    if (!resume) {
      return Promise.resolve('No stored resume.')
    }

    return execute(async () => {
      const result = await api.analyzeResume()
      setAnalysis(result)
    })
  }

  function compare(jobListing: string) {
    if (!resume) {
      return Promise.resolve('No stored resume.')
    }

    if (!jobListing.trim()) {
      return Promise.resolve('Paste a job posting first.')
    }

    return execute(async () => {
      setComparison(null)

      const result = await api.compareResume(jobListing)
      setComparison(result)
    })
  }

  return {
    resume,
    profileId: storedResume?.profile_id ?? null,
    analysis,
    comparison,
    resumeBusy,
    resumeError,
    refreshResume,
    uploadResume,
    saveResume,
    deleteResume,
    analyze,
    compare,
  }
}
