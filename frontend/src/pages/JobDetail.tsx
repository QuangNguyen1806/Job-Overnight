import { Link, useParams } from 'react-router-dom'
import { getJob } from '../data/mock'

export default function JobDetail() {
  const { id } = useParams()
  const job = id ? getJob(id) : undefined

  if (!job) {
    return (
      <section>
        <h1 className="page-title">Job not found</h1>
        <Link className="list-link" to="/jobs">
          Back to jobs
        </Link>
      </section>
    )
  }

  return (
    <section>
      <p className="muted-note">
        <Link className="list-link" to="/jobs">
          ← Jobs
        </Link>
      </p>
      <h1 className="page-title">{job.title}</h1>
      <p className="page-sub">
        {job.company} · {job.location} · ${job.salary.toLocaleString()}
      </p>

      <div className="panel stack">
        <p className="lede">{job.description}</p>

        <div className="score-grid">
          <div className="score-card">
            <span>MMT match</span>
            <strong>{job.matchScore}</strong>
          </div>
          <div className="score-card">
            <span>Resume</span>
            <strong>{job.resumeScore}</strong>
          </div>
          <div className="score-card">
            <span>Company</span>
            <strong>{job.companyScore}</strong>
          </div>
        </div>

        <div>
          <h3>Required skills</h3>
          <div className="chip-list">
            {job.requiredSkills.map((skill) => (
              <span className="chip" key={skill}>
                {skill}
              </span>
            ))}
          </div>
        </div>

        {job.failedCriteria.length > 0 ? (
          <div>
            <h3>Failed criteria</h3>
            <ul className="plain">
              {job.failedCriteria.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>
        ) : null}

        <div className="cta-row">
          <button className="btn btn-primary" type="button" disabled={!job.autoApplyEligible}>
            {job.autoApplyEligible ? 'Auto-apply (UI only)' : 'Auto-apply disabled'}
          </button>
          {!job.autoApplyEligible ? (
            <span className="muted-note">Score below 75 — apply manually if you still want to.</span>
          ) : (
            <span className="muted-note">Backend autofill will connect later.</span>
          )}
        </div>
      </div>
    </section>
  )
}
