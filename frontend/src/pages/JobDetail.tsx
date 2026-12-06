import { Link, useNavigate, useParams } from 'react-router-dom'
import Stamp from '../components/Stamp'
import { useDesk } from '../state/DeskState'

export default function JobDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { jobs, startApplication } = useDesk()
  const job = jobs.find((item) => item.id === id)

  if (!job) {
    return (
      <article className="sheet">
        <h1>That job is not on the desk</h1>
        <p className="notice">It may have been removed from the overnight list.</p>
        <p>
          <Link className="back" to="/jobs">
            Back to jobs
          </Link>
        </p>
      </article>
    )
  }

  return (
    <article className="sheet">
      <Link className="back" to="/jobs">
        Back to jobs
      </Link>
      <h1>{job.title}</h1>
      <p className="quiet">
        {job.company}, {job.location}. {job.industry}.{' '}
        {job.salary ? `$${job.salary.toLocaleString()} posted.` : 'No salary posted.'}
      </p>
      <p className="actions">
        <Stamp pass={job.autoApplyEligible} score={job.matchScore} />
      </p>
      <p className="prose">{job.description}</p>

      <div className="facts">
        <div className="fact">
          <span>Match</span>
          <strong>{job.matchScore}</strong>
        </div>
        <div className="fact">
          <span>Resume</span>
          <strong>{job.resumeScore}</strong>
        </div>
        <div className="fact">
          <span>Company</span>
          <strong>{job.companyScore ?? '—'}</strong>
        </div>
      </div>

      <h2>Why this score</h2>
      {job.failedCriteria.length === 0 ? (
        <p className="prose">Every rule you set was met. Auto-fill is available.</p>
      ) : (
        <ul>
          {job.failedCriteria.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      )}

      <div className="split">
        <div>
          <h2>On your resume</h2>
          {job.matchedSkills.length === 0 ? (
            <p className="quiet">None of the required skills are on your profile.</p>
          ) : (
            <ul className="skill-list">
              {job.matchedSkills.map((skill) => (
                <li key={skill}>{skill}</li>
              ))}
            </ul>
          )}
        </div>
        <div>
          <h2>Missing</h2>
          {job.missingSkills.length === 0 ? (
            <p className="quiet">No skill gaps for this posting.</p>
          ) : (
            <ul className="skill-list missing">
              {job.missingSkills.map((skill) => (
                <li key={skill}>{skill}</li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <h2>Workplace</h2>
      <p className="prose">{job.companySummary}</p>
      {job.strengths.length > 0 ? (
        <ul>
          {job.strengths.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      ) : null}
      {job.concerns.length > 0 ? (
        <ul>
          {job.concerns.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      ) : null}

      {job.learning.length > 0 ? (
        <>
          <h2>If you want to close the gap</h2>
          <ul>
            {job.learning.map((item) => (
              <li key={item.skill}>
                {item.skill}.{' '}
                <a href={item.url} target="_blank" rel="noreferrer">
                  {item.title}
                </a>
              </li>
            ))}
          </ul>
        </>
      ) : null}

      <h2>Resume, rewritten for this posting</h2>
      <p className="prose">{job.tailoredResume}</p>

      <div className="actions">
        {job.autoApplyEligible ? (
          <button
            className="btn"
            type="button"
            onClick={() => {
              const applicationId = startApplication(job.id)
              navigate(`/applications/${applicationId}`)
            }}
          >
            Fill this application
          </button>
        ) : (
          <button className="btn" type="button" disabled>
            Fill this application
          </button>
        )}
      </div>
      {job.autoApplyEligible ? (
        <p className="notice">You will review every field before it can be sent.</p>
      ) : (
        <p className="notice notice-hold">
          Auto-fill stays off because this posting missed your minimum. You can still apply on the
          company site yourself.
        </p>
      )}
    </article>
  )
}
