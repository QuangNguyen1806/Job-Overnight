import { useCallback, useEffect, useState } from 'react'

import { ApiError } from '../api/client'
import {
  getCriteria,
  updateCriteria,
} from '../api/criteria'

import type {
  MatchCriteria,
  MatchCriteriaInput,
} from '../types/criteria'

export function useCriteria(options?: { defer?: boolean }) {
  const defer = options?.defer ?? false

  const [criteria, setCriteria] =
    useState<MatchCriteria | null>(null)

  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)

  const [error, setError] =
    useState<string | null>(null)

  const [success, setSuccess] =
    useState<string | null>(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    setSuccess(null)

    try {
      const data = await getCriteria()
      setCriteria(data)
    } catch (err) {
      // 404 means this user has not saved preferences yet: show the empty form, not an error.
      if (err instanceof ApiError && err.status === 404) {
        setCriteria(null)
        return
      }
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to load matching criteria.',
      )
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (!defer) {
      void load()
    }
  }, [defer, load])

  async function save(input: MatchCriteriaInput) {

    setSaving(true)
    setError(null)
    setSuccess(null)

    try {
      const data = await updateCriteria(input)

      setCriteria(data)
      setSuccess('Matching preferences saved.')

      return data
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to save matching criteria.',
      )

      return null
    } finally {
      setSaving(false)
    }
  }

  return {
    criteria,
    loading,
    saving,
    error,
    success,
    load,
    save,
  }
}