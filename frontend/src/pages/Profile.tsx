import { useState, type FormEvent } from 'react'
import { checkPdf, type ResumeProfile } from '../data/mock'
import { useDesk } from '../state/DeskState'

const emptyResume: ResumeProfile = {
  name: '',
  email: '',
  phone: '',
  location: '',
  professional_summary: '',
  technical_skills: [],
  soft_skills: [],
  experience: [{ company: '', position: '', responsibilities: '' }],
  education: [{ institution: '', degree_title: '', field_of_study: '' }],
}

export default function Profile() {
  const { resume, analysis, saveResume, deleteResume, analyze } = useDesk()
  const [draft, setDraft] = useState<ResumeProfile>(resume ?? emptyResume)
  const [skillsText, setSkillsText] = useState((resume?.technical_skills ?? []).join(', '))
  const [softText, setSoftText] = useState((resume?.soft_skills ?? []).join(', '))
  const [uploadNote, setUploadNote] = useState<string | null>(null)
  const [savedNote, setSavedNote] = useState<string | null>(null)

  function update<K extends keyof ResumeProfile>(key: K, value: ResumeProfile[K]) {
    setDraft({ ...draft, [key]: value })
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    setSavedNote('Stored resume updated. Analyze it again to refresh the score.')
    saveResume({
      ...draft,
      technical_skills: skillsText.split(',').map((skill) => skill.trim()).filter(Boolean),
      soft_skills: softText.split(',').map((skill) => skill.trim()).filter(Boolean),
    })
  }

  async function onFile(file: File | undefined) {
    if (!file) return
    const error = await checkPdf(file)
    setUploadNote(
      error ??
        'PDF checks passed. Extraction runs on the server. This session keeps the resume already stored.',
    )
  }

  return (
    <article className="sheet">
      <h1>Stored resume</h1>
      <p className="lede">
        Upload is PDF only, at most 5 MB, and the file has to start with a PDF header. Saving here
        replaces the extracted profile. Deleting clears it, and analysis then reports that nothing is
        stored.
      </p>

      <label>
        PDF resume
        <input
          type="file"
          accept="application/pdf,.pdf"
          onChange={(event) => {
            void onFile(event.target.files?.[0])
            event.target.value = ''
          }}
        />
      </label>
      {uploadNote ? <p className="notice">{uploadNote}</p> : null}

      {!resume ? <p className="notice notice-hold">No stored resume.</p> : null}

      <form className="form" onSubmit={onSubmit}>
        <label>
          Name
          <input value={draft.name} onChange={(event) => update('name', event.target.value)} />
        </label>
        <label>
          Email
          <input value={draft.email} onChange={(event) => update('email', event.target.value)} />
        </label>
        <label>
          Phone
          <input value={draft.phone} onChange={(event) => update('phone', event.target.value)} />
        </label>
        <label>
          Location
          <input value={draft.location} onChange={(event) => update('location', event.target.value)} />
        </label>
        <label>
          Professional summary
          <textarea
            rows={4}
            value={draft.professional_summary}
            onChange={(event) => update('professional_summary', event.target.value)}
          />
        </label>
        <label>
          Technical skills, separated by commas
          <input value={skillsText} onChange={(event) => setSkillsText(event.target.value)} />
        </label>
        <label>
          Soft skills, separated by commas
          <input value={softText} onChange={(event) => setSoftText(event.target.value)} />
        </label>
        <label>
          Employer
          <input
            value={draft.experience[0]?.company ?? ''}
            onChange={(event) =>
              update('experience', [{ ...draft.experience[0], company: event.target.value, position: draft.experience[0]?.position ?? '', responsibilities: draft.experience[0]?.responsibilities ?? '' }])
            }
          />
        </label>
        <label>
          Position
          <input
            value={draft.experience[0]?.position ?? ''}
            onChange={(event) =>
              update('experience', [{ ...draft.experience[0], company: draft.experience[0]?.company ?? '', position: event.target.value, responsibilities: draft.experience[0]?.responsibilities ?? '' }])
            }
          />
        </label>
        <label>
          Responsibilities
          <textarea
            rows={3}
            value={draft.experience[0]?.responsibilities ?? ''}
            onChange={(event) =>
              update('experience', [{ ...draft.experience[0], company: draft.experience[0]?.company ?? '', position: draft.experience[0]?.position ?? '', responsibilities: event.target.value }])
            }
          />
        </label>
        <label>
          School
          <input
            value={draft.education[0]?.institution ?? ''}
            onChange={(event) =>
              update('education', [{ ...draft.education[0], institution: event.target.value, degree_title: draft.education[0]?.degree_title ?? '', field_of_study: draft.education[0]?.field_of_study ?? '' }])
            }
          />
        </label>
        <div className="actions">
          <button className="btn" type="submit">
            Save stored resume
          </button>
          <button
            className="btn btn-quiet"
            type="button"
            onClick={() => {
              setSavedNote('Stored resume deleted.')
              deleteResume()
              setDraft(emptyResume)
              setSkillsText('')
              setSoftText('')
            }}
          >
            Delete stored resume
          </button>
          <button
            className="btn btn-quiet"
            type="button"
            onClick={() => {
              const error = analyze()
              setSavedNote(error ?? 'Analysis updated from the stored resume.')
            }}
            disabled={!resume}
          >
            Analyze stored resume
          </button>
        </div>
        {savedNote ? <p className="notice">{savedNote}</p> : null}
      </form>

      {analysis ? (
        <section>
          <h2>Analysis</h2>
          <p className="prose">{analysis.summary}</p>
          <div className="facts">
            <div className="fact">
              <span>Overall</span>
              <strong>{analysis.overall_score}</strong>
            </div>
            <div className="fact">
              <span>Completeness</span>
              <strong>{analysis.category_scores.completeness}</strong>
            </div>
            <div className="fact">
              <span>Clarity</span>
              <strong>{analysis.category_scores.clarity}</strong>
            </div>
            <div className="fact">
              <span>Experience</span>
              <strong>{analysis.category_scores.experience_quality}</strong>
            </div>
            <div className="fact">
              <span>Skills</span>
              <strong>{analysis.category_scores.skills_presentation}</strong>
            </div>
            <div className="fact">
              <span>Achievements</span>
              <strong>{analysis.category_scores.achievements}</strong>
            </div>
          </div>
          {analysis.missing_information.length > 0 ? (
            <>
              <h3>Missing information</h3>
              <ul>
                {analysis.missing_information.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </>
          ) : null}
          {analysis.weaknesses.map((item) => (
            <p key={item.issue} className="quiet">
              {item.section}, {item.severity}: {item.issue} {item.recommendation}
            </p>
          ))}
        </section>
      ) : null}
    </article>
  )
}
