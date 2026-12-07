
import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import {
  confirmBlockReason,
  confirmSubmission,
  getApplicationDetails,
  getApplicationFields,
} from '../api/applicationTracking'

import type {
  ApplicationDetail,
  ApplicationField,
} from '../types/applicationTracking'

import './applications.css'


function formatStatus(value: string) {
  return value.replaceAll('_', ' ')
}


function formatValue(value: unknown): string {
  if (
    value === null ||
    value === undefined ||
    value === ''
  ) {
    return '—'
  }

  if (typeof value === 'object') {
    return JSON.stringify(value)
  }

  return String(value)
}


export default function ApplicationReview() {
  const { id } = useParams()

  const [application, setApplication] =
    useState<ApplicationDetail | null>(null)

  const [fields, setFields] =
    useState<ApplicationField[]>([])

  const [loading, setLoading] = useState(true)

  const [error, setError] =
    useState<string | null>(null)

  const [refresh, setRefresh] = useState(0)

  const [reviewOnly, setReviewOnly] =
    useState(false)

  const [confirming, setConfirming] = useState(false)

  const [confirmNotice, setConfirmNotice] = useState<{
    text: string
    error: boolean
  } | null>(null)

  const confirmGeneration = useRef(0)
  const confirmLock = useRef(false)


  useEffect(() => {
    let active = true

    async function loadApplication() {
      setLoading(true)
      setError(null)
      setApplication(null)
      setFields([])

      if (!id) {
        setError('Application ID is missing.')
        setLoading(false)
        return
      }

      try {
        const [details, fieldResult] =
          await Promise.all([
            getApplicationDetails(id),
            getApplicationFields(id),
          ])

        if (!active) return

        setApplication(details)
        setFields(fieldResult.fields)

      } catch (err) {
        if (!active) return

        setError(
          err instanceof Error
            ? err.message
            : 'Unable to retrieve application.',
        )

      } finally {
        if (active) setLoading(false)
      }
    }

    void loadApplication()

    return () => {
      active = false
    }
  }, [id, refresh])

  useEffect(() => {
    confirmGeneration.current += 1
    confirmLock.current = false
    setConfirming(false)
    setConfirmNotice(null)
  }, [id])


  async function onConfirm() {
    if (!id || confirmLock.current) return

    const applicationId = id
    const generation = confirmGeneration.current
    confirmLock.current = true
    setConfirming(true)
    setConfirmNotice(null)

    try {
      const result = await confirmSubmission(applicationId)

      if (generation !== confirmGeneration.current) return

      setConfirmNotice({
        text:
          result.message ??
          'Manual submission confirmed successfully. Your follow-up check-in is scheduled.',
        error: false,
      })
      setRefresh((value) => value + 1)
    } catch (err) {
      if (generation !== confirmGeneration.current) return

      setConfirmNotice({
        text:
          err instanceof Error
            ? err.message
            : 'Unable to confirm submission.',
        error: true,
      })
    } finally {
      if (generation === confirmGeneration.current) {
        confirmLock.current = false
        setConfirming(false)
      }
    }
  }


  const visibleFields = reviewOnly
    ? fields.filter(
        (field) =>
          field.validation_status === 'invalid' ||
          field.validation_status ===
            'manual_entry_required' ||
          (
            field.required_field &&
            field.validation_status === 'pending'
          ),
      )
    : fields

  const confirmBlock = application
    ? confirmBlockReason(application)
    : null


  return (
    <article className="sheet">

      <Link className="back" to="/applications">
        Back to applications
      </Link>

      {confirmNotice && (
        <p
          className={
            confirmNotice.error
              ? 'notice notice-hold'
              : 'notice'
          }
          role={confirmNotice.error ? 'alert' : 'status'}
        >
          {confirmNotice.text}
        </p>
      )}

      {loading && <p>Loading application...</p>}

      {error && (
        <p className="notice notice-hold">
          {error}
        </p>
      )}

      {error && (
        <button
          className="btn"
          onClick={() =>
            setRefresh((value) => value + 1)
          }
        >
          Retry
        </button>
      )}

      {!loading && !error && application && (
        <>

          <h1>{application.job_title}</h1>

          <p className="quiet">
            {application.company_name ??
              'Unknown company'}

            {application.location
              ? `, ${application.location}`
              : ''}
          </p>

          <div className="tracking-toolbar">

            {application.application_url && (
              <a
                className="btn"
                href={application.application_url}
                target="_blank"
                rel="noopener noreferrer"
              >
                Open original application
              </a>
            )}

            <button
              className="btn"
              onClick={() =>
                setRefresh((value) => value + 1)
              }
            >
              Refresh
            </button>

          </div>

          <h2>Application status</h2>

          <div className="facts">

            <div className="fact">
              <span>Status</span>
              <strong>
                {formatStatus(application.status)}
              </strong>
            </div>

            <div className="fact">
              <span>Autofill</span>
              <strong>
                {formatStatus(
                  application.autofill_status,
                )}
              </strong>
            </div>

            <div className="fact">
              <span>Submission</span>
              <strong>
                {formatStatus(
                  application.submission_status,
                )}
              </strong>
            </div>

          </div>

          <h2>Autofill results</h2>

          <div className="tracking-summary">

            <div className="tracking-stat">
              <span>Total fields</span>
              <strong>
                {application.total_fields}
              </strong>
            </div>

            <div className="tracking-stat">
              <span>Populated fields</span>
              <strong>
                {application.populated_fields}
              </strong>
            </div>

            <div className="tracking-stat">
              <span>Verified fields</span>
              <strong>
                {application.verified_fields}
              </strong>
            </div>

            <div className="tracking-stat">
              <span>Requires review</span>
              <strong>
                {application.manual_review_count}
              </strong>
            </div>

          </div>

          {application.resume_uploaded === true && (
            <p className="notice">
              Resume successfully uploaded.
            </p>
          )}

          {application.resume_uploaded === false && (
            <p className="notice notice-hold">
              Resume has not been uploaded.
            </p>
          )}

          {application.resume_uploaded === null && (
            <p className="quiet">
              Resume upload status unavailable.
            </p>
          )}

          {application.last_error && (
            <p className="notice notice-hold">
              {application.last_error}
            </p>
          )}

          <h2>Application fields</h2>

          <label className="review-filter">
            <input
              type="checkbox"
              checked={reviewOnly}
              onChange={(event) =>
                setReviewOnly(event.target.checked)
              }
            />

            Show only fields requiring review
          </label>

          {visibleFields.length === 0 ? (

            <p className="quiet">
              {reviewOnly
                ? 'No fields currently require review.'
                : 'No application fields saved yet.'}
            </p>

          ) : (

            <div className="field-table-wrapper">

              <table className="field-table">

                <thead>
                  <tr>
                    <th>Field</th>
                    <th>Saved value</th>
                    <th>Validation</th>
                  </tr>
                </thead>

                <tbody>

                  {visibleFields.map((field) => (
                    <tr
                      key={field.field_id}
                      className={
                        field.validation_status ===
                          'manual_entry_required' ||
                        field.validation_status ===
                          'invalid'
                          ? 'needs-you'
                          : undefined
                      }
                    >

                      <td>
                        {field.field_name}

                        {field.required_field && (
                          <span className="quiet">
                            {' '}(required)
                          </span>
                        )}

                        {field.review_reason && (
                          <span className="reason">
                            {field.review_reason}
                          </span>
                        )}
                      </td>

                      <td>
                        {formatValue(field.value)}
                      </td>

                      <td>
                        <span
                          className={
                            `field-status ` +
                            field.validation_status
                          }
                        >
                          {formatStatus(
                            field.validation_status,
                          )}
                        </span>
                      </td>

                    </tr>
                  ))}

                </tbody>

              </table>

            </div>
          )}

          <h2>Application history</h2>

          <div className="facts">

            <div className="fact">
              <span>Created</span>
              <strong>
                {new Date(
                  application.created_at,
                ).toLocaleString()}
              </strong>
            </div>

            <div className="fact">
              <span>Last updated</span>
              <strong>
                {new Date(
                  application.updated_at,
                ).toLocaleString()}
              </strong>
            </div>

            <div className="fact">
              <span>Submitted</span>
              <strong>
                {application.submitted_at
                  ? new Date(
                      application.submitted_at,
                    ).toLocaleString()
                  : 'Not submitted'}
              </strong>
            </div>

          </div>

          {application.submission_status !==
            'submitted' && (

            <p className="notice">
              Saving autofill results does not
              submit your application. Submit it
              on the employer site, then confirm
              it here.
            </p>

          )}

          {application.submission_status !==
            'submitted' &&
            confirmBlock && (
            <p className="notice notice-hold">
              {confirmBlock}
            </p>
          )}

          {application.submission_status !==
            'submitted' &&
            !confirmBlock && (
            <div className="actions">
              <button
                className="btn"
                type="button"
                disabled={confirming}
                onClick={() => void onConfirm()}
              >
                {confirming
                  ? 'Confirming...'
                  : 'Confirm I submitted this'}
              </button>
            </div>
          )}

        </>
      )}

    </article>
  )
}
