import { Link } from 'react-router-dom'
import Stamp from '../components/Stamp'
import { useDesk } from '../state/DeskState'

export default function Jobs() {
  const { jobs } = useDesk()
  const ready = jobs.filter((job) => job.autoApplyEligible)
  const held = jobs.filter((job) => !job.autoApplyEligible)

  return (
    <article className="sheet">
      <h1>Jobs</h1>
      <p className="lede">
        Each score is out of 100. A job under 75, or one that breaks a rule you marked as required, stays
        on hold.
      </p>

      <h2>Clears your minimum</h2>
      <ul className="queue">
        {ready.map((job) => (
          <li key={job.id}>
            <Link to={`/jobs/${job.id}`}>
              <span>
                <span className="row-title">{job.title}</span>
                <span className="quiet">
                  {job.company}, {job.location}
                </span>
                <span className="quiet">
                  {job.salary ? `$${job.salary.toLocaleString()} posted` : 'Salary not posted'}
                </span>
              </span>
              <Stamp pass score={job.matchScore} />
            </Link>
          </li>
        ))}
      </ul>

      <h2>On hold</h2>
      <ul className="queue">
        {held.map((job) => (
          <li key={job.id}>
            <Link to={`/jobs/${job.id}`}>
              <span>
                <span className="row-title">{job.title}</span>
                <span className="quiet">
                  {job.company}, {job.location}
                </span>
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
