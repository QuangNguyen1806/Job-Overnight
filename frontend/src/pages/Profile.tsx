
import {
  useEffect,
  useState,
  type FormEvent,
} from 'react'

import { getSupplementalQuestions } from '../api/resume'
import { checkPdf } from '../utils/checkPdf'
import { useDesk } from '../state/DeskState'
import { useCriteria } from '../hooks/useCriteria'
import ApplicationPreferencesForm from '../components/ApplicationPreferencesForm'
import MatchCriteriaForm from '../components/MatchCriteriaForm'
import type { SupplementalForm } from '../types/applicationPreferences'
import { normalizeApplicationPreferences } from '../utils/applicationPreferences'
import type {
  ResumeProfile,
  Experience,
  Education,
} from '../types/resume'

function splitList(value: string) {
  return value
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
}

function splitLines(value: string) {
  return value
    .split('\n')
    .map((item) => item.trim())
    .filter(Boolean)
}

function ResumeEditor({
  resume,
  busy,
  onSave,
  supplementalForm,
}: {
  resume: ResumeProfile
  busy: boolean
  onSave: (profile: ResumeProfile) => Promise<string | null>
  supplementalForm: SupplementalForm | null
}) {
  const [draft, setDraft] = useState(resume)
  const [preferences, setPreferences] = useState(
    normalizeApplicationPreferences(
      resume.application_preferences,
    ),
  )
  const [skillsText, setSkillsText] = useState(
    resume.technical_skills.join(', ')
  )
  const [softText, setSoftText] = useState(
    resume.soft_skills.join(', ')
  )
  const [message, setMessage] = useState<string | null>(null)

  function update<K extends keyof ResumeProfile>(
    key: K,
    value: ResumeProfile[K]
  ) {
    setDraft((current) => ({
      ...current,
      [key]: value,
    }))
  }

  function updateExperience(
    index: number,
    changes: Partial<Experience>
  ) {
    setDraft((current) => ({
      ...current,
      experience: current.experience.map(
        (item, i) =>
          i === index ? { ...item, ...changes } : item
      ),
    }))
  }

  function updateEducation(
    index: number,
    changes: Partial<Education>
  ) {
    setDraft((current) => ({
      ...current,
      education: current.education.map(
        (item, i) =>
          i === index ? { ...item, ...changes } : item
      ),
    }))
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setMessage(null)

    const portfolioDefault =
      preferences.additional_information?.portfolio_url?.trim()

    const error = await onSave({
      ...draft,
      technical_skills: splitList(skillsText),
      soft_skills: splitList(softText),
      application_preferences: preferences,
      portfolio:
        draft.portfolio?.trim() ||
        portfolioDefault ||
        draft.portfolio,
    })

    if (error) {
      setMessage(error)
    }
  }

  return (
    <form className="form" onSubmit={onSubmit}>
      <h2>Personal information</h2>

      <fieldset disabled={busy} style={{
        border: 0,
        padding: 0,
        minWidth: 0,
      }}>
        <div className="form">
          <label>
            Full name
            <input
              value={draft.name ?? ''}
              onChange={(e) => update('name', e.target.value)}
            />
          </label>

          <label>
            First name
            <input
              value={draft.first_name ?? ''}
              onChange={(e) =>
                update('first_name', e.target.value)
              }
            />
          </label>

          <label>
            Last name
            <input
              value={draft.last_name ?? ''}
              onChange={(e) =>
                update('last_name', e.target.value)
              }
            />
          </label>

          <label>
            Email
            <input
              type="email"
              value={draft.email ?? ''}
              onChange={(e) => update('email', e.target.value)}
            />
          </label>

          <label>
            Phone
            <input
              value={draft.phone ?? ''}
              onChange={(e) => update('phone', e.target.value)}
            />
          </label>

          <label>
            Location
            <input
              value={draft.location ?? ''}
              onChange={(e) =>
                update('location', e.target.value)
              }
            />
          </label>

          <label>
            LinkedIn
            <input
              value={draft.linkedin ?? ''}
              onChange={(e) =>
                update('linkedin', e.target.value)
              }
            />
          </label>

          <label>
            GitHub
            <input
              value={draft.github ?? ''}
              onChange={(e) => update('github', e.target.value)}
            />
          </label>

          <label>
            Professional summary
            <textarea
              rows={4}
              value={draft.professional_summary ?? ''}
              onChange={(e) =>
                update(
                  'professional_summary',
                  e.target.value
                )
              }
            />
          </label>

          <h2>Skills</h2>

          <label>
            Technical skills, separated by commas
            <input
              value={skillsText}
              onChange={(e) => setSkillsText(e.target.value)}
            />
          </label>

          <label>
            Soft skills, separated by commas
            <input
              value={softText}
              onChange={(e) => setSoftText(e.target.value)}
            />
          </label>

          <h2>Work experience</h2>

          {draft.experience.map((item, index) => (
            <section key={index} className="form">
              <h3>Experience {index + 1}</h3>

              <label>
                Employer
                <input
                  value={item.company}
                  onChange={(e) =>
                    updateExperience(index, {
                      company: e.target.value,
                    })
                  }
                />
              </label>

              <label>
                Position
                <input
                  value={item.position}
                  onChange={(e) =>
                    updateExperience(index, {
                      position: e.target.value,
                    })
                  }
                />
              </label>

              <label>
                Responsibilities, one per line
                <textarea
                  rows={4}
                  defaultValue={
                    item.responsibilities.join('\n')
                  }
                  onChange={(e) =>
                    updateExperience(index, {
                      responsibilities: splitLines(
                        e.target.value
                      ),
                    })
                  }
                />
              </label>

              <label>
                Start date
                <input
                  value={item.start_date ?? ''}
                  onChange={(e) =>
                    updateExperience(index, {
                      start_date: e.target.value || null,
                    })
                  }
                />
              </label>

              <label>
                End date
                <input
                  value={item.end_date ?? ''}
                  onChange={(e) =>
                    updateExperience(index, {
                      end_date: e.target.value || null,
                    })
                  }
                />
              </label>
            </section>
          ))}

          {draft.experience.length === 0 && (
            <p className="quiet">No experience extracted.</p>
          )}

          <h2>Education</h2>

          {draft.education.map((item, index) => (
            <section key={index} className="form">
              <h3>Education {index + 1}</h3>

              <label>
                Institution
                <input
                  value={item.institution}
                  onChange={(e) =>
                    updateEducation(index, {
                      institution: e.target.value,
                    })
                  }
                />
              </label>

              <label>
                Degree title
                <input
                  value={item.degree_title ?? ''}
                  onChange={(e) =>
                    updateEducation(index, {
                      degree_title: e.target.value,
                    })
                  }
                />
              </label>

              <label>
                Field of study
                <input
                  value={item.field_of_study ?? ''}
                  onChange={(e) =>
                    updateEducation(index, {
                      field_of_study: e.target.value,
                    })
                  }
                />
              </label>

              <label>
                GPA
                <input
                  value={item.gpa ?? ''}
                  onChange={(e) =>
                    updateEducation(index, {
                      gpa: e.target.value || null,
                    })
                  }
                />
              </label>

              <label>
                Graduation date
                <input
                  value={item.end_date ?? ''}
                  onChange={(e) =>
                    updateEducation(index, {
                      end_date: e.target.value || null,
                    })
                  }
                />
              </label>
            </section>
          ))}

          {draft.education.length === 0 && (
            <p className="quiet">No education extracted.</p>
          )}

          <h2>Projects</h2>

          {draft.projects.map((project, index) => (
            <section key={index}>
              <h3>{project.name}</h3>
              <p>{project.description}</p>
              <p className="quiet">
                {project.technologies.join(', ')}
              </p>
            </section>
          ))}

          <ApplicationPreferencesForm
            value={preferences}
            disabled={busy}
            onChange={setPreferences}
            formSchema={supplementalForm}
          />

          <div className="actions">
            <button className="btn" type="submit">
              Save stored resume
            </button>
          </div>
        </div>
      </fieldset>

      {message && (
        <p className="notice notice-hold" role="alert">
          {message}
        </p>
      )}
    </form>
  )
}

export default function Profile() {
  const {
    resume,
    analysis,
    resumeBusy,
    resumeError,
    refreshResume,
    uploadResume,
    saveResume,
    deleteResume,
    analyze,
  } = useDesk()

  const [message, setMessage] =
    useState<string | null>(null)

  const [validatingFile, setValidatingFile] =
    useState(false)

  const criteriaApi = useCriteria({ defer: true })

  const [supplementalForm, setSupplementalForm] =
    useState<SupplementalForm | null>(null)

  useEffect(() => {
    void Promise.all([
      getSupplementalQuestions()
        .then(setSupplementalForm)
        .catch(() => setSupplementalForm(null)),
      criteriaApi.load(),
    ])
  }, [criteriaApi.load])

  const busy = resumeBusy || validatingFile

  async function onFile(file: File | undefined) {
    if (!file) return

    setMessage(null)
    setValidatingFile(true)

    try {
      const validationError = await checkPdf(file)

      if (validationError) {
        setMessage(validationError)
        return
      }

      setMessage('Extracting resume information...')

      const error = await uploadResume(file)

      setMessage(error ?? 'Resume uploaded successfully.')
    } catch {
      setMessage('Unable to read the selected file.')
    } finally {
      setValidatingFile(false)
    }
  }

  async function onSave(profile: ResumeProfile) {
    setMessage(null)

    const error = await saveResume(profile)

    setMessage(
      error ?? 'Resume updated successfully.'
    )

    return error
  }

  async function onDelete() {
    if (!window.confirm('Delete your stored resume?')) {
      return
    }

    setMessage(null)

    const error = await deleteResume()

    setMessage(error ?? 'Stored resume deleted.')
  }

  async function onAnalyze() {
    setMessage('Analyzing your resume...')

    const error = await analyze()

    setMessage(error ?? 'Resume analysis completed.')
  }

  return (
    <article className="sheet">
      <h1>Stored resume</h1>

      <p className="lede">
        Upload your PDF resume to extract and store your
        information. Review the extracted details before
        using them for job applications.
      </p>

      <label>
        PDF resume (maximum 5 MB)
        <input
          type="file"
          accept="application/pdf,.pdf"
          disabled={busy}
          onChange={(event) => {
            void onFile(event.target.files?.[0])
            event.target.value = ''
          }}
        />
      </label>

      {busy && (
        <p className="quiet" role="status">
          Processing resume request...
        </p>
      )}

      {message && (
        <p className="notice" role="status">
          {message}
        </p>
      )}

      {resumeError && (
        <div>
          <p className="notice notice-hold" role="alert">
            {resumeError}
          </p>

          <button
            className="btn btn-quiet"
            type="button"
            disabled={busy}
            onClick={() => {
              setMessage(null)
              void refreshResume()
            }}
          >
            Reload stored resume
          </button>
        </div>
      )}

      {!resume && !busy && !resumeError && (
        <p className="notice notice-hold">
          No stored resume. Upload a PDF to get started.
        </p>
      )}

      {resume && (
        <>
          <ResumeEditor
            key={JSON.stringify(resume)}
            resume={resume}
            busy={busy}
            onSave={onSave}
            supplementalForm={supplementalForm}
          />

          <div className="actions">
            <button
              className="btn btn-quiet"
              type="button"
              disabled={busy}
              onClick={() => void onDelete()}
            >
              Delete stored resume
            </button>

            <button
              className="btn"
              type="button"
              disabled={busy}
              onClick={() => void onAnalyze()}
            >
              Analyze stored resume
            </button>
          </div>
        </>
      )}

      {analysis && (
        <section>
          <h2>Resume analysis</h2>
          <p className="prose">{analysis.summary}</p>

          <div className="facts">
            <div className="fact">
              <span>Overall score</span>
              <strong>{analysis.overall_score}/100</strong>
            </div>

            {Object.entries(
              analysis.category_scores
            ).map(([category, score]) => (
              <div className="fact" key={category}>
                <span>
                  {category.replaceAll('_', ' ')}
                </span>
                <strong>{score}</strong>
              </div>
            ))}
          </div>

          {analysis.strengths.length > 0 && (
            <>
              <h3>Strengths</h3>
              <ul>
                {analysis.strengths.map((item, i) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
            </>
          )}

          {analysis.missing_information.length > 0 && (
            <>
              <h3>Missing information</h3>
              <ul>
                {analysis.missing_information.map((item, i) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
            </>
          )}

          <h3>Areas for improvement</h3>

          {analysis.weaknesses.map((item, i) => (
            <div key={i} className="notice">
              <strong>
                {item.section} — {item.severity}
              </strong>
              <p>{item.issue}</p>
              <p>{item.recommendation}</p>
            </div>
          ))}
        </section>
      )}

      <MatchCriteriaForm criteriaApi={criteriaApi} />

    </article>
  )
}
