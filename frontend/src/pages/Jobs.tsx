import { useState, type FormEvent } from 'react'
import { useDesk } from '../state/DeskState'

export default function Jobs() {
  const { comparison, compare } = useDesk()
  const [message, setMessage] = useState<string | null>(null)
  const [posting, setPosting] = useState(
    'Product engineer. Required: TypeScript, React, SQL, and Go. Kubernetes is preferred for the platform work.',
  )

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    setMessage(compare(posting))
  }

  return (
    <article className="sheet">
      <h1>Compare to a posting</h1>
      <p className="lede">
        Paste the posting. The comparison uses only skills written there and skills on the stored
        resume. It does not score the company, and it does not decide auto-apply.
      </p>

      <form className="form" onSubmit={onSubmit}>
        <label>
          Job posting
          <textarea rows={6} value={posting} onChange={(event) => setPosting(event.target.value)} />
        </label>
        <div className="actions">
          <button className="btn" type="submit">
            Compare stored resume
          </button>
        </div>
      </form>
      {message ? <p className="notice">{message}</p> : null}

      {comparison ? (
        <section>
          <h2>Result</h2>
          <p className="prose">{comparison.summary}</p>
          <div className="facts">
            <div className="fact">
              <span>Overall</span>
              <strong>{comparison.overall_score}</strong>
            </div>
            <div className="fact">
              <span>Required</span>
              <strong>{comparison.required_score}</strong>
            </div>
            <div className="fact">
              <span>Preferred</span>
              <strong>{comparison.preferred_score ?? '—'}</strong>
            </div>
          </div>

          {comparison.matched_requirements.length > 0 ? (
            <>
              <h3>Matched</h3>
              <ul>
                {comparison.matched_requirements.map((item) => (
                  <li key={item.requirement}>
                    {item.requirement}. {item.explanation}
                  </li>
                ))}
              </ul>
            </>
          ) : null}

          {comparison.missing_requirements.length > 0 ? (
            <>
              <h3>Not demonstrated</h3>
              <ul>
                {comparison.missing_requirements.map((item) => (
                  <li key={item.requirement}>
                    {item.requirement}. {item.explanation}
                  </li>
                ))}
              </ul>
            </>
          ) : null}

          {comparison.skill_gaps.length > 0 ? (
            <>
              <h3>Skill gaps</h3>
              <ul>
                {comparison.skill_gaps.map((gap) => (
                  <li key={gap.skill}>
                    {gap.skill}, {gap.priority}. {gap.recommendation}
                  </li>
                ))}
              </ul>
            </>
          ) : null}
        </section>
      ) : null}
    </article>
  )
}
