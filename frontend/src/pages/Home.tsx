import { Link } from 'react-router-dom'
import { useDesk } from '../state/DeskState'

export default function Home() {
  const {
    resume,
    analysis,
    applications,
    checkIns,
    resumeBusy,
    resumeError,
  } = useDesk()
  const waiting = applications.filter(
    (item) => item.status === 'pending_review' && item.submission_status === 'not_submitted',
  )
  const sent = checkIns.filter((item) => item.completion_status === 'sent')

  return (
    <article className="sheet">
      <h1>What is waiting</h1>
      <p className="lede">
        The resume is stored first. A posting is compared against that resume. Autofill runs in the
        browser extension, and you confirm the application only after you submit it yourself.
      </p>

      {resumeBusy ? (
        <p className="quiet">Loading resume information...</p>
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
          Stored resume for {resume.name || 'this user'}.{' '}

          {analysis
            ? `Last analysis score ${analysis.overall_score}.`
            : 'It has not been analyzed this session.'}
        </p>
      )}

      <h2>Ready to confirm</h2>
      {waiting.length === 0 ? (
        <p className="notice">No application is awaiting confirmation.</p>
      ) : (
        <ul className="queue">
          {waiting.map((application) => (
            <li key={application.application_id}>
              <Link to={`/applications/${application.application_id}`}>
                <span>
                  <span className="row-title">{application.job_title}</span>
                  <span className="quiet">{application.company_name}</span>
                  <span className="quiet">
                    {application.autofill_status.replaceAll('_', ' ')}
                    {application.manual_review_count > 0
                      ? `, ${application.manual_review_count} fields need you on the company form`
                      : ''}
                  </span>
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}

      <h2>Check-in email sent</h2>
      {sent.length === 0 ? (
        <p className="notice">No sent check-in is waiting for a note. Feedback is refused until the email goes out.</p>
      ) : (
        <ul className="queue">
          {sent.map((item) => (
            <li key={item.check_in_id}>
              <Link to="/check-ins">
                <span>
                  <span className="row-title">{item.due_label}</span>
                  <span className="quiet">A note can be saved for this one.</span>
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </article>
  )
}
