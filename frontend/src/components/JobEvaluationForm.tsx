
import { useState, type FormEvent } from 'react'

import { useAuth } from '../state/AuthState'
import { useEvaluation } from '../hooks/useEvaluation'

import MatchEvaluation from './MatchEvaluation'

import './evaluation.css'

export default function JobEvaluationForm() {

  const { user } = useAuth()

  const [url, setUrl] = useState('')

  const {
    result,
    loading,
    error,
    evaluate,
    reset,
  } = useEvaluation()

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    if (!user || !url.trim() || loading) {
      return
    }

    await evaluate(user.user_id, url.trim())
  }

  return (
    <section className="job-evaluation">

      <h2>Evaluate a job listing</h2>

      <p className="lede">
        Enter a supported job posting URL to evaluate
        your resume against the job requirements
        and available company labor records.
      </p>

      <form
        className="form"
        onSubmit={handleSubmit}
      >
        <label>
          Job posting URL

          <input
            type="url"
            value={url}
            placeholder="https://job-boards.greenhouse.io/..."
            required
            disabled={loading}
            onChange={(event) => {
              setUrl(event.target.value)
              reset()
            }}
          />
        </label>

        <div className="actions">

          <button
            type="submit"
            className="btn"
            disabled={
              loading || !url.trim() || !user
            }
          >
            {loading
              ? 'Evaluating job...'
              : 'Evaluate job'}
          </button>

          <button
            type="button"
            className="btn btn-quiet"
            disabled={loading}
            onClick={() => {
              setUrl('')
              reset()
            }}
          >
            Clear
          </button>

        </div>
      </form>

      {loading && (
        <p className="notice" role="status">
          Importing the job listing and evaluating
          resume and company information.
        </p>
      )}

      {error && (
        <p
          className="notice notice-hold"
          role="alert"
        >
          {error}
        </p>
      )}

      {result && (
        <MatchEvaluation result={result} />
      )}

    </section>
  )
}
