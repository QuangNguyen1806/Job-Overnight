import { Link } from 'react-router-dom'
import { useDesk } from '../state/DeskState'

export default function Applications() {
  const { applications } = useDesk()

  return (
    <article className="sheet">
      <h1>Applications</h1>
      <p className="lede">
        Each row is a tracked application. Autofill status comes from the browser extension. Confirming
        here means you already submitted the form on the company site.
      </p>

      <ul className="queue">
        {applications.map((application) => (
          <li key={application.application_id}>
            <Link to={`/applications/${application.application_id}`}>
              <span>
                <span className="row-title">{application.job_title}</span>
                <span className="quiet">
                  {application.company_name}
                  {application.location ? `, ${application.location}` : ''}
                </span>
                <span className="quiet">
                  {application.status.replaceAll('_', ' ')}, autofill {application.autofill_status.replaceAll('_', ' ')},{' '}
                  {application.submission_status.replaceAll('_', ' ')}
                </span>
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </article>
  )
}
