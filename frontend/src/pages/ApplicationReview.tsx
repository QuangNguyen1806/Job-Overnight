import { Link, useParams } from 'react-router-dom'
import { useDesk } from '../state/DeskState'

export default function ApplicationReview() {
  const { id } = useParams()
  const { applications, jobs, updateField, approve, submitApplication } = useDesk()
  const application = applications.find((item) => item.id === id)
  const job = application ? jobs.find((item) => item.id === application.jobId) : undefined

  if (!application || !job) {
    return (
      <article className="sheet">
        <h1>That form is not here</h1>
        <p className="notice">It is not in this session’s overnight queue.</p>
        <p>
          <Link className="back" to="/applications">
            Back to applications
          </Link>
        </p>
      </article>
    )
  }

  const sent = application.submissionStatus === 'submitted'
  const missingRequired = application.fields.some((field) => field.required && field.value.trim() === '')
  const approved = application.status === 'approved'

  return (
    <article className="sheet">
      <Link className="back" to="/applications">
        Back to applications
      </Link>
      <h1>{job.title}</h1>
      <p className="quiet">
        {job.company}. {sent ? 'Sent.' : 'Not sent yet.'}
      </p>
      {sent ? (
        <p className="prose">This application was sent from the answers below.</p>
      ) : missingRequired ? (
        <p className="prose">
          Highlighted rows were left blank because your profile does not have an answer. Type them in,
          then approve, then send.
        </p>
      ) : (
        <p className="prose">Every required field has an answer. Approve the form, then send it.</p>
      )}

      <table className="field-table">
        <thead>
          <tr>
            <th>Field</th>
            <th>Answer</th>
          </tr>
        </thead>
        <tbody>
          {application.fields.map((field) => {
            const needsYou = field.required && field.value.trim() === ''
            return (
              <tr key={field.key} className={needsYou ? 'needs-you' : undefined}>
                <td>
                  {field.label}
                  {field.required ? ' (required)' : ''}
                  {needsYou && field.reason ? <span className="reason">{field.reason}</span> : null}
                </td>
                <td>
                  <input
                    aria-label={field.label}
                    value={field.value}
                    disabled={sent}
                    onChange={(event) => updateField(application.id, field.key, event.target.value)}
                  />
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>

      <div className="actions">
        <button
          className="btn-quiet btn"
          type="button"
          disabled={sent || approved || missingRequired}
          onClick={() => approve(application.id)}
        >
          {approved || sent ? 'Approved' : 'Approve'}
        </button>
        <button
          className="btn"
          type="button"
          disabled={sent || !approved}
          onClick={() => submitApplication(application.id)}
        >
          {sent ? 'Sent' : 'Send application'}
        </button>
      </div>
      {missingRequired && !sent ? (
        <p className="notice notice-hold">Fill the highlighted fields before you approve.</p>
      ) : null}
      {approved && !sent ? (
        <p className="notice">Approved. Send application when the answers look right.</p>
      ) : null}
      {sent ? <p className="notice">Sent. This form will not be submitted again from here.</p> : null}
    </article>
  )
}
