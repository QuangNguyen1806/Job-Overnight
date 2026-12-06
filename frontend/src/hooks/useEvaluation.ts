import { useState } from 'react'

import {
  evaluateImportedJob,
} from '../api/evaluation'

import type {
  JobEvaluationResult,
} from '../types/evaluation'

export function useEvaluation() {
  const [result, setResult] =
    useState<JobEvaluationResult | null>(null)

  const [loading, setLoading] = useState(false)

  const [error, setError] =
    useState<string | null>(null)

  async function evaluate(
    userId: string,
    url: string,
  ) {
    setLoading(true)
    setError(null)
    setResult(null)

    try {
      const data = await evaluateImportedJob(
        userId,
        url,
      )

      setResult(data)

      return data

    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Job evaluation failed.',
      )

      return null

    } finally {
      setLoading(false)
    }
  }

  function reset() {
    setResult(null)
    setError(null)
  }

  return {
    result,
    loading,
    error,
    evaluate,
    reset,
  }
}