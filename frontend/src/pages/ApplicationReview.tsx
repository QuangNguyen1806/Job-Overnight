import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { getApplication } from '../data/mock'

export default function ApplicationReview() {
  const { id } = useParams()
  const application = id ? getApplication(id) : undefined
  const [approved, setApproved] = useState(false)
  const [submitted, setSubmitted] = useState(false)

  if (!application) {
    return (
      <section>
        <h1 className="page-title">Application not found</h1>
        <Link className="list-link" to="/applications">
          Back to applications
        </Link>
      </section>
    )
  }

  return (
    <section>
      <p className="muted-note">
        <Link className="list-link" to="/applications">
          ← Applications
        </Link>
      </p>
      <h1 className="page-title">{application.jobTitle}</h1>
      <p className="page-sub">
        {application.company} · status: {application.status.replaceAll('_', ' ')}
      </p>

      <div className="panel">
        <h2>Autofilled fields</h2>
        <p className="muted-note">Highlighted rows need your attention before submit.</p>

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
              <tr key={field.fieldName} className={`field-${field.validationStatus}`}>
                <td>
                  {field.fieldName}
                  {field.required ? ' *' : ''}
                </td>
                <td>{field.value || '—'}</td>
                <td>{field.validationStatus.replaceAll('_', ' ')}</td>
              </tr>
            ))}
          </tbody>
        </table>

        <div className="cta-row" style={{ marginTop: '1.25rem' }}>
          <button
            className="btn btn-secondary"
            type="button"
            onClick={() => setApproved(true)}
            disabled={application.status === 'submitted' || approved}
          >
            {approved ? 'Approved' : 'Approve review'}
          </button>
          <button
            className="btn btn-primary"
            type="button"
            disabled={!approved || submitted || application.status === 'submitted'}
            onClick={() => setSubmitted(true)}
          >
            {submitted || application.status === 'submitted' ? 'Submitted (mock)' : 'Submit'}
          </button>
        </div>
        <p className="muted-note" style={{ marginTop: '0.75rem' }}>
          UI-only flow. No backend call is made.
        </p>
      </div>
    </section>
  )
}
