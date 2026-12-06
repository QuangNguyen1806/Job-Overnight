import { useState, type FormEvent } from 'react'
import { useDesk } from '../state/DeskState'
import JobEvaluationForm from '../components/JobEvaluationForm'

export default function Jobs() {
  const {
    resume,
    comparison,
    compare,
    resumeBusy,
    resumeError,
  } = useDesk()
  const [message, setMessage] = useState<string | null>(null)
  const [posting, setPosting] = useState('')

  async function onSubmit(event: FormEvent) {
    event.preventDefault()

    setMessage('Comparing resume against job requirements...')

    const error = await compare(posting)

    setMessage(error ?? 'Comparison completed.')
  }

  return (
    <article className="sheet">
      <h1>Compare to a posting</h1>
      <p className="lede">
        Paste the posting. The comparison uses only skills written there and skills on the stored
        resume. It does not score the company, and it does not decide auto-apply.
      </p>
      {!resume && !resumeBusy && !resumeError && (
        <p className="notice notice-hold">
          Upload your resume before comparing job requirements.
        </p>
      )}

      {resumeError && (
        <p className="notice notice-hold" role="alert">
          {resumeError}
        </p>
      )}
      <form className="form" onSubmit={onSubmit}>
        <label>
          Job posting
          <textarea rows={6} value={posting} onChange={(event) => setPosting(event.target.value)} />
        </label>
        <div className="actions">
          <button className="btn" type="submit" disabled=
          {  resumeBusy ||
            !resume ||
            !posting.trim()
          }
        >
          {resumeBusy
            ? 'Processing...'
            : 'Compare stored resume'}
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
              <strong>{comparison.required_score ?? '—'}</strong>
            </div>
            <div className="fact">
              <span>Required</span>
              <strong>{comparison.required_score ?? '—'}</strong>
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
          {comparison.partially_matched_requirements.length > 0 && (
            <>
              <h3>Partially matched requirements</h3>
              <ul>
                {comparison.partially_matched_requirements.map(
                  (item, index) => (
                    <li key={index}>
                      {item.requirement}. {item.explanation}
                    </li>
                  )
                )}
              </ul>
            </>
          )}

          {comparison.unassessed_requirements.length > 0 && (
            <>
              <h3>Requirements that could not be assessed</h3>
              <ul>
                {comparison.unassessed_requirements.map(
                  (item, index) => (
                    <li key={index}>
                      {item.requirement}. {item.explanation}
                    </li>
                  )
                )}
              </ul>
            </>
          )}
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

      <JobEvaluationForm />

    </article>
  )
}
