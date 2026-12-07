
import { useState } from 'react'
import { tailorResume } from '../api/resume'
import type { TailoredResume } from '../types/resume'
import { jsPDF } from 'jspdf'

interface Props {
  listingId: string
  jobTitle: string
}

export default function ResumeTailoring({
  listingId,
  jobTitle,
}: Props) {
  const [result, setResult] =
    useState<TailoredResume | null>(null)

  const [resumeText, setResumeText] = useState('')

  const [loading, setLoading] = useState(false)

  const [error, setError] =
    useState<string | null>(null)

  const [message, setMessage] =
    useState<string | null>(null)

  const [reviewed, setReviewed] = useState(false)

  async function generateResume() {
    if (loading) return

    setLoading(true)
    setError(null)
    setMessage(null)
    setReviewed(false)
    setResult(null)
    setResumeText('')

    try {
      const response = await tailorResume(listingId)

      if (!response.tailored_resume?.trim()) {
        throw new Error(
          'The tailoring service returned an empty resume.',
        )
      }

      setResult(response)
      setResumeText(response.tailored_resume)

    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to generate tailored resume.',
      )
    } finally {
      setLoading(false)
    }
  }

  async function copyResume() {
    setMessage(null)

    try {
      await navigator.clipboard.writeText(resumeText)
      setMessage('Resume copied to clipboard.')
    } catch {
      setMessage('Unable to copy resume.')
    }
  }

  
    function downloadResume() {
        if (!reviewed || !resumeText.trim()) return

        setMessage(null)

        try {
            const doc = new jsPDF({
            orientation: 'portrait',
            unit: 'mm',
            format: 'letter',
            })

            const margin = 15
            const pageWidth = doc.internal.pageSize.getWidth()
            const pageHeight = doc.internal.pageSize.getHeight()

            const availableWidth = pageWidth - margin * 2
            const lineHeight = 4.5

            doc.setFont('helvetica', 'normal')
            doc.setFontSize(10)

            // Clean characters that may cause PDF rendering issues.
            const cleanText = resumeText
            .replace(/\u0000/g, '')
            .replace(/\uf0b7/g, '•')
            .replace(/[‘’]/g, "'")
            .replace(/[“”]/g, '"')
            .replace(/[–—]/g, '-')

            const lines: string[] = doc.splitTextToSize(
            cleanText,
            availableWidth,
            )

            let y = margin

            for (const line of lines) {
            if (y > pageHeight - margin) {
                doc.addPage()
                y = margin
            }

            doc.text(line, margin, y)

            y += lineHeight
            }

            const safeTitle = jobTitle
            .replace(/[^a-zA-Z0-9]+/g, '_')
            .replace(/^_+|_+$/g, '')

            doc.save(
            `Tailored_Resume_${safeTitle || 'Job'}.pdf`,
            )

            setMessage('Tailored resume PDF downloaded.')

        } catch (err) {
            setMessage(
            err instanceof Error
                ? `PDF export failed: ${err.message}`
                : 'Unable to generate resume PDF.',
            )
        }
        }


  function resetResume() {
    if (!result) return

    setResumeText(result.tailored_resume)
    setReviewed(false)
    setMessage('Original generated version restored.')
  }

  return (
    <section className="resume-tailoring">

      <h3>Resume tailoring</h3>

      <p className="quiet">
        Generate a job-specific version of your
        resume that emphasizes relevant skills
        and experience from your existing resume.
        Your stored resume will remain unchanged.
      </p>

      <button
        type="button"
        className="btn"
        disabled={loading}
        onClick={() => void generateResume()}
      >
        {loading
          ? 'Generating tailored resume...'
          : result
            ? 'Regenerate tailored resume'
            : 'Generate tailored resume'}
      </button>

      {loading && (
        <p className="quiet">
          Analyzing your stored resume against
          the selected job requirements...
        </p>
      )}

      {error && (
        <p className="notice notice-hold" role="alert">
          {error}
        </p>
      )}

      {result && (
        <div className="evaluation-panel">

          <h3>Tailoring results</h3>

          <p className="quiet">
            Status: {result.status.replaceAll('_', ' ')}
          </p>

          <h4>Highlighted skills</h4>

          {result.highlighted_skills.length > 0 ? (
            <ul className="skill-list">
              {result.highlighted_skills.map(
                (skill, index) => (
                  <li key={`${skill}-${index}`}>
                    {skill}
                  </li>
                ),
              )}
            </ul>
          ) : (
            <p className="quiet">
              No specific skills were highlighted.
            </p>
          )}

          <h4>Highlighted experience</h4>

          {result.highlighted_experience.length > 0 ? (
            <ul>
              {result.highlighted_experience.map(
                (experience, index) => (
                  <li key={index}>
                    {experience}
                  </li>
                ),
              )}
            </ul>
          ) : (
            <p className="quiet">
              No specific experience was highlighted.
            </p>
          )}

          <h3>Review tailored resume</h3>

          <p className="notice">
            Review the generated resume carefully.
            Ensure important information has not
            been omitted and that all qualifications
            remain accurate.
          </p>

          <textarea
            className="tailored-resume-editor"
            aria-label="Tailored resume"
            rows={22}
            value={resumeText}
            onChange={(event) => {
              setResumeText(event.target.value)
              setReviewed(false)
              setMessage(null)
            }}
          />

          <p className="quiet">
            {resumeText.length} characters
          </p>

          <label className="manual-review-check">
            <input
              type="checkbox"
              checked={reviewed}
              onChange={(event) =>
                setReviewed(event.target.checked)
              }
            />

            <span>
              I have reviewed the tailored resume
              and confirm that its contents accurately
              represent my qualifications and experience.
            </span>
          </label>

          <div className="actions">

            <button
              type="button"
              className="btn"
              disabled={!reviewed || !resumeText.trim()}
              onClick={() => void copyResume()}
            >
              Copy resume
            </button>

            <button
            type="button"
            className="btn"
            disabled={!reviewed || !resumeText.trim()}
            onClick={downloadResume}
            >
            Download resume (.pdf)
            </button>

            <button
              type="button"
              className="btn btn-quiet"
              onClick={resetResume}
            >
              Reset edits
            </button>

          </div>

          {message && (
            <p className="notice" role="status">
              {message}
            </p>
          )}

          <p className="quiet">
            The tailored resume does not overwrite
            your stored resume or change your
            automatic application eligibility.
          </p>

        </div>
      )}

    </section>
  )
}
