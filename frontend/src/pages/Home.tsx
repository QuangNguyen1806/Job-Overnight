
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import { useDesk } from '../state/DeskState'
import { useAuth } from '../state/AuthState'

import {
  confirmBlockReason,
  getApplications,
  getApplicationSummary,
} from '../api/applicationTracking'

import { getCheckIns } from '../api/checkins'

import type {
  ApplicationTracking,
  ApplicationSummary,
} from '../types/applicationTracking'

import type { CheckIn } from '../types/checkin'

import './applications.css'


function formatDate(date: string) {
  return new Date(date).toLocaleString()
}


export default function Home() {
  const {
    resume,
    analysis,
    resumeBusy,
    resumeError,
  } = useDesk()

  const { user } = useAuth()
  const userId = user?.user_id

  const [applications, setApplications] =
    useState<ApplicationTracking[]>([])

  const [summary, setSummary] =
    useState<ApplicationSummary | null>(null)

  const [checkIns, setCheckIns] =
    useState<CheckIn[]>([])

  const [loading, setLoading] = useState(true)

  const [error, setError] =
    useState<string | null>(null)

  const [refresh, setRefresh] = useState(0)


  useEffect(() => {
    let active = true

    async function loadDashboard() {
      setLoading(true)
      setError(null)

      if (!userId) {
        setLoading(false)
        return
      }

      try {
        const [
          applicationResult,
          summaryResult,
          checkInResult,
        ] = await Promise.all([
          getApplications({
            status: 'pending_review',
            submission_status: 'not_submitted',
            limit: 20,
            offset: 0,
          }),
          getApplicationSummary(),
          getCheckIns(userId),
        ])

        if (!active) return

        setApplications(
          applicationResult.applications,
        )

        setSummary(summaryResult)
        setCheckIns(checkInResult)

      } catch (err) {
        if (!active) return

        setError(
          err instanceof Error
            ? err.message
            : 'Unable to load dashboard.',
        )

      } finally {
        if (active) setLoading(false)
      }
    }

    void loadDashboard()

    return () => {
      active = false
    }

  }, [userId, refresh])


  const waiting = applications.filter(
    (item) =>
      item.submission_status === 'not_submitted' &&
      confirmBlockReason(item) === null,
  )

  const sent = checkIns.filter(
    (item) => item.completion_status === 'sent',
  )

  const upcoming = checkIns
    .filter(
      (item) =>
        item.completion_status === 'pending' ||
        item.completion_status === 'failed',
    )
    .sort(
      (a, b) =>
        new Date(a.due_date).getTime() -
        new Date(b.due_date).getTime(),
    )[0]


  return (
    <article className="sheet">

      <h1>What is waiting</h1>

      <p className="lede">
        The resume is stored first. A posting is
        compared against that resume. Autofill runs
        in the browser extension, and you confirm
        the application only after you submit it
        yourself.
      </p>


      <h2>Resume status</h2>

      {resumeBusy ? (

        <p className="quiet">
          Loading resume information...
        </p>

      ) : resumeError ? (

        <p className="notice notice-hold">
          {resumeError}
        </p>

      ) : !resume ? (

        <p className="notice notice-hold">
          No stored resume.{' '}
          <Link to="/profile">Add one</Link>{' '}
          before analysis or comparison.
        </p>

      ) : (

        <p className="quiet">
          Stored resume for{' '}
          {resume.name || 'this user'}.{' '}

          {analysis
            ? `Last analysis score ${analysis.overall_score}.`
            : 'It has not been analyzed this session.'}
        </p>

      )}


      <div className="actions">

        <button
          type="button"
          className="btn"
          disabled={loading}
          onClick={() =>
            setRefresh((value) => value + 1)
          }
        >
          Refresh dashboard
        </button>

      </div>


      {loading && (
        <p className="quiet">
          Loading dashboard...
        </p>
      )}

      {error && (
        <p className="notice notice-hold">
          {error}
        </p>
      )}


      {!loading && !error && (

        <>

          <h2>Application overview</h2>

          {summary && (

            <div className="tracking-summary">

              <div className="tracking-stat">
                <span>Total applications</span>
                <strong>
                  {summary.total_applications}
                </strong>
              </div>

              <div className="tracking-stat">
                <span>Submitted</span>
                <strong>
                  {summary.submitted}
                </strong>
              </div>

              <div className="tracking-stat">
                <span>Pending review</span>
                <strong>
                  {summary.pending_review}
                </strong>
              </div>

              <div className="tracking-stat">
                <span>Drafts</span>
                <strong>
                  {summary.drafts}
                </strong>
              </div>

            </div>

          )}

          <Link
            className="btn"
            to="/applications"
          >
            View all applications
          </Link>


          <h2>Ready to confirm</h2>

          {waiting.length === 0 ? (

            <p className="notice">
              No application is awaiting
              confirmation.
            </p>

          ) : (

            <ul className="queue">

              {waiting.map((application) => (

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
                      </span>

                      <span className="quiet">
                        {application.autofill_status
                          .replaceAll('_', ' ')}
                      </span>

                      <span className="quiet">
                        Not submitted
                      </span>

                    </span>

                  </Link>

                </li>

              ))}

            </ul>

          )}


          <h2>Next scheduled check-in</h2>

          {upcoming ? (

            <div className="facts">

              <div className="fact">
                <span>Due date</span>
                <strong>
                  {formatDate(upcoming.due_date)}
                </strong>
              </div>

              <div className="fact">
                <span>Frequency</span>
                <strong>
                  Every{' '}
                  {upcoming.frequency_in_days} days
                </strong>
              </div>

              <div className="fact">
                <span>Status</span>
                <strong>
                  {upcoming.completion_status}
                </strong>
              </div>

            </div>

          ) : (

            <p className="notice">
              {sent.length > 0
                ? 'Waiting for feedback before scheduling the next check-in.'
                : 'No upcoming check-in is scheduled.'}
            </p>

          )}

          {upcoming?.completion_status ===
            'failed' && (

            <p className="notice notice-hold">
              Email delivery failed.
              The worker will retry.
            </p>

          )}


          <h2>Check-in email sent</h2>

          {sent.length === 0 ? (

            <p className="notice">
              No sent check-in is waiting for
              a note. Feedback is refused until
              the email goes out.
            </p>

          ) : (

            <ul className="queue">

              {sent.map((item) => (

                <li key={item.check_in_id}>

                  <Link
                    to={`/check-ins/${item.check_in_id}`}
                  >

                    <span>

                      <span className="row-title">
                        {formatDate(item.due_date)}
                      </span>

                      <span className="quiet">
                        A note can be saved for
                        this one.
                      </span>

                    </span>

                  </Link>

                </li>

              ))}

            </ul>

          )}

          <Link
            className="btn"
            to="/check-ins"
          >
            Manage check-ins
          </Link>

        </>

      )}

    </article>
  )
}
