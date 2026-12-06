import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { confirmBlockReason } from '../data/mock'
import { useDesk } from '../state/DeskState'

export default function ApplicationReview() {
  const { id } = useParams()
  const { applications, confirmSubmission } = useDesk()
  const application = applications.find((item) => item.application_id === id)
  const [result, setResult] = useState<string | null>(null)

  if (!application) {
    return (
      <article className="sheet">
        <h1>That application is not here</h1>
        <Link className="back" to="/applications">
          Back to applications
        </Link>
      </article>
    )
  }

  const blocked = confirmBlockReason(application)

  return (
    <article className="sheet">
      <Link className="back" to="/applications">
        Back to applications
      </Link>
      <h1>{application.job_title}</h1>
      <p className="quiet">
        {application.company_name}
        {application.location ? `, ${application.location}` : ''}
      </p>
      {application.application_url ? (
        <p>
          <a href={application.application_url}>{application.application_url}</a>
        </p>
      ) : null}
      <p className="prose">{application.message}</p>

      <div className="facts">
        <div className="fact">
          <span>Status</span>
          <strong>{application.status.replaceAll('_', ' ')}</strong>
        </div>
        <div className="fact">
          <span>Autofill</span>
          <strong>{application.autofill_status.replaceAll('_', ' ')}</strong>
        </div>
        <div className="fact">
          <span>Submission</span>
          <strong>{application.submission_status.replaceAll('_', ' ')}</strong>
        </div>
      </div>
      <p className="quiet">
        {application.populated_fields} of {application.total_fields} fields filled, {application.verified_fields}{' '}
        verified, {application.manual_review_count} still need you on the company form.
        {application.resume_uploaded === null
          ? ''
          : application.resume_uploaded
            ? ' Resume file uploaded.'
            : ' Resume file not uploaded.'}
      </p>
      {application.last_error ? <p className="notice notice-hold">{application.last_error}</p> : null}

      {application.fields.length > 0 ? (
        <table className="field-table">
          <thead>
            <tr>
              <th>Field</th>
              <th>Value</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {application.fields.map((field) => (
              <tr
                key={field.field_name}
                className={field.validation_status === 'manual_entry_required' ? 'needs-you' : undefined}
              >
                <td>
                  {field.field_name}
                  {field.required_field ? ' (required)' : ''}
                  {field.review_reason ? <span className="reason">{field.review_reason}</span> : null}
                </td>
                <td>{field.value || '—'}</td>
                <td>{field.validation_status.replaceAll('_', ' ')}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : null}

      <div className="actions">
        <button
          className="btn"
          type="button"
          disabled={blocked !== null && blocked !== 'Submission was already confirmed.'}
          onClick={() => setResult(confirmSubmission(application.application_id))}
        >
          {application.submission_status === 'submitted' ? 'Submission confirmed' : 'Confirm I submitted this'}
        </button>
      </div>
      {blocked && application.submission_status !== 'submitted' ? (
        <p className="notice notice-hold">{blocked}</p>
      ) : null}
      {result ? <p className="notice">{result}</p> : null}
    </article>
  )
}
