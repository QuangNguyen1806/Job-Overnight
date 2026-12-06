import { Link } from 'react-router-dom'
import Stamp from '../components/Stamp'
import { useDesk } from '../state/DeskState'

export default function Home() {
  const { applications, jobs } = useDesk()
  const waiting = applications.filter((item) => item.submissionStatus !== 'submitted')
  const held = jobs.filter((job) => !job.autoApplyEligible)

  return (
    <article className="sheet sheet-in">
      <h1>Forms from last night</h1>
      <p className="lede">
        These were scored and filled while you were offline. Read each one and send it yourself. Nothing
        goes out until you approve it.
      </p>

      {waiting.length === 0 ? (
        <p className="notice">
          Nothing is waiting. Open Jobs and choose Fill this application on a posting that clears your
          minimum.
        </p>
      ) : (
        <ul className="queue">
          {waiting.map((application) => {
            const job = jobs.find((item) => item.id === application.jobId)
            if (!job) return null
            const openFields = application.fields.filter((field) => field.required && field.status !== 'valid')
            return (
              <li key={application.id}>
                <Link to={`/applications/${application.id}`}>
                  <span>
                    <span className="row-title">{job.title}</span>
                    <span className="quiet">{job.company}</span>
                    {openFields.length > 0 ? (
                      <span className="quiet">{openFields.length} fields still need you</span>
                    ) : (
                      <span className="quiet">Ready for you to approve</span>
                    )}
                  </span>
                  <Stamp pass score={job.matchScore} />
                </Link>
              </li>
            )
          })}
        </ul>
      )}

      <h2>Held overnight</h2>
      <p className="quiet">These missed your minimum match of 75. Auto-fill stays off.</p>
      <ul className="queue">
        {held.map((job) => (
          <li key={job.id}>
            <Link to={`/jobs/${job.id}`}>
              <span>
                <span className="row-title">{job.title}</span>
                <span className="quiet">{job.company}</span>
                <span className="quiet">{job.failedCriteria[0]}</span>
              </span>
              <Stamp pass={false} score={job.matchScore} />
            </Link>
          </li>
        ))}
      </ul>
    </article>
  )
}
