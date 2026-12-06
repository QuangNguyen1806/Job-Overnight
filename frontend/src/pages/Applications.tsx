import { Link } from 'react-router-dom'
import { useDesk } from '../state/DeskState'

function statusLabel(status: string, submission: string) {
  if (submission === 'submitted') return 'Sent'
  if (submission === 'failed') return 'Send failed'
  if (status === 'approved') return 'Approved, not sent'
  if (status === 'pending_review') return 'Waiting for your review'
  return 'Draft'
}

export default function Applications() {
  const { applications, jobs } = useDesk()

  return (
    <article className="sheet">
      <h1>Applications</h1>
      <p className="lede">A form is only sent after you approve the filled fields.</p>

      {applications.length === 0 ? (
        <p className="notice">
          No applications yet. Open a job that is eligible and choose Fill this application.
        </p>
      ) : (
        <ul className="queue">
          {applications.map((application) => {
            const job = jobs.find((item) => item.id === application.jobId)
            return (
              <li key={application.id}>
                <Link to={`/applications/${application.id}`}>
                  <span>
                    <span className="row-title">{job?.title ?? 'Unknown job'}</span>
                    <span className="quiet">{job?.company}</span>
                    <span className="quiet">
                      {statusLabel(application.status, application.submissionStatus)}
                    </span>
                  </span>
                </Link>
              </li>
            )
          })}
        </ul>
      )}
    </article>
  )
}
