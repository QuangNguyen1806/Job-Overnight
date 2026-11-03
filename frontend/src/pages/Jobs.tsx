import { Link } from 'react-router-dom'
import { mockJobs } from '../data/mock'

export default function Jobs() {
  return (
    <section>
      <h1 className="page-title">Jobs</h1>
      <p className="page-sub">Mock listings with Minimum Match Threshold (MMT) scores.</p>

      <div className="stack">
        {mockJobs.map((job) => (
          <article key={job.id} className="panel">
            <div className="row">
              <div>
                <h2>
                  <Link className="list-link" to={`/jobs/${job.id}`}>
                    {job.title}
                  </Link>
                </h2>
                <p className="meta">
                  {job.company} · {job.location} · ${job.salary.toLocaleString()}
                </p>
                <div className="chip-list" style={{ marginTop: '0.75rem' }}>
                  {job.requiredSkills.map((skill) => (
                    <span className="chip" key={skill}>
                      {skill}
                    </span>
                  ))}
                </div>
                <div style={{ marginTop: '0.75rem' }}>
                  {job.autoApplyEligible ? (
                    <span className="badge badge-ok">Auto-apply eligible</span>
                  ) : (
                    <span className="badge badge-bad">Below MMT — manual only</span>
                  )}
                </div>
              </div>
              <div className={`score ${job.matchScore < 75 ? 'low' : ''}`} title="MMT score">
                {job.matchScore}
              </div>
            </div>
          </article>
        ))}
      </div>
    </section>
  )
}
