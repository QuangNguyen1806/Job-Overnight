
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import {
  getApplications,
  getApplicationSummary,
} from '../api/applicationTracking'

import type {
  ApplicationTracking,
  ApplicationSummary,
} from '../types/applicationTracking'

import './applications.css'

type Filter =
  | 'all'
  | 'submitted'
  | 'pending_review'
  | 'draft'
  | 'not_submitted'

const PAGE_SIZE = 20

export default function Applications() {
  const [applications, setApplications] =
    useState<ApplicationTracking[]>([])

  const [summary, setSummary] =
    useState<ApplicationSummary | null>(null)

  const [filter, setFilter] =
    useState<Filter>('all')

  const [page, setPage] = useState(0)
  const [total, setTotal] = useState(0)

  const [loading, setLoading] = useState(true)

  const [error, setError] =
    useState<string | null>(null)

  const [refresh, setRefresh] = useState(0)

  useEffect(() => {
    let active = true

    async function loadApplications() {
      setLoading(true)
      setError(null)

      try {
        const filters = {
          limit: PAGE_SIZE,
          offset: page * PAGE_SIZE,

          ...(filter === 'submitted'
            ? { submission_status: 'submitted' as const }
            : {}),

          ...(filter === 'not_submitted'
            ? {
                submission_status:
                  'not_submitted' as const,
              }
            : {}),

          ...(filter === 'pending_review'
            ? { status: 'pending_review' as const }
            : {}),

          ...(filter === 'draft'
            ? { status: 'draft' as const }
            : {}),
        }

        const [applicationResult, summaryResult] =
          await Promise.all([
            getApplications(filters),
            getApplicationSummary(),
          ])

        if (!active) return

        setApplications(
          applicationResult.applications,
        )

        setTotal(applicationResult.total)
        setSummary(summaryResult)
      } catch (err) {
        if (!active) return

        setError(
          err instanceof Error
            ? err.message
            : 'Unable to retrieve applications.',
        )
      } finally {
        if (active) setLoading(false)
      }
    }

    void loadApplications()

    return () => {
      active = false
    }
  }, [filter, page, refresh])

  function changeFilter(value: Filter) {
    setPage(0)
    setFilter(value)
  }

  return (
    <article className="sheet">
      <h1>Applications</h1>

      <p className="lede">
        Track your prepared, autofilled,
        and submitted job applications.
      </p>

      {summary && (
        <div className="tracking-summary">
          <div className="tracking-stat">
            <span>Total applications</span>
            <strong>
              {summary.total_applications}
            </strong>
          </div>

          <div className="tracking-stat">
            <span>Pending review</span>
            <strong>
              {summary.pending_review}
            </strong>
          </div>

          <div className="tracking-stat">
            <span>Submitted</span>
            <strong>{summary.submitted}</strong>
          </div>

          <div className="tracking-stat">
            <span>Drafts</span>
            <strong>{summary.drafts}</strong>
          </div>
        </div>
      )}

      <div className="tracking-toolbar">
        <select
          value={filter}
          onChange={(event) =>
            changeFilter(event.target.value as Filter)
          }
          aria-label="Filter applications"
        >
          <option value="all">
            All applications
          </option>

          <option value="pending_review">
            Pending review
          </option>

          <option value="draft">
            Drafts
          </option>

          <option value="submitted">
            Submitted
          </option>

          <option value="not_submitted">
            Not submitted
          </option>
        </select>

        <button
          className="btn"
          type="button"
          disabled={loading}
          onClick={() =>
            setRefresh((value) => value + 1)
          }
        >
          Refresh
        </button>
      </div>

      {loading && <p>Loading applications...</p>}

      {error && (
        <p className="notice notice-hold">
          {error}
        </p>
      )}

      {!loading && !error &&
        applications.length === 0 && (
          <p className="quiet">
            No matching applications found.
          </p>
        )}

      {!loading && !error && (
        <ul className="queue">
          {applications.map((application) => (
            <li key={application.application_id}>
              <Link
                to={`/applications/${application.application_id}`}
              >
                <span>
                  <span className="row-title">
                    {application.job_title}
                  </span>

                  <span className="quiet">
                    {application.company_name ??
                      'Unknown company'}

                    {application.location
                      ? `, ${application.location}`
                      : ''}
                  </span>

                  <span className="quiet">
                    Autofill:{' '}
                    {application.autofill_status
                      .replaceAll('_', ' ')}
                  </span>

                  <span className="quiet">
                    Updated:{' '}
                    {new Date(
                      application.updated_at,
                    ).toLocaleString()}
                  </span>

                  <span
                    className={
                      `tracking-status ` +
                      application.submission_status
                    }
                  >
                    {application.submission_status
                      .replaceAll('_', ' ')}
                  </span>
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}

      {!loading && !error && total > 0 && (
        <div className="tracking-toolbar">
          <button
            className="btn"
            disabled={page === 0}
            onClick={() =>
              setPage((value) => value - 1)
            }
          >
            Previous
          </button>

          <span>
            Page {page + 1} of{' '}
            {Math.ceil(total / PAGE_SIZE)}
          </span>

          <button
            className="btn"
            disabled={
              (page + 1) * PAGE_SIZE >= total
            }
            onClick={() =>
              setPage((value) => value + 1)
            }
          >
            Next
          </button>
        </div>
      )}
    </article>
  )
}
