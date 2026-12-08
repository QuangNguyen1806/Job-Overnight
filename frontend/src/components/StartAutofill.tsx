
import { useState } from 'react'

import {
  prepareApplication,
  approveManualAutofill,
} from '../api/applications'

import type {
  PreparedApplication,
} from '../types/application'

import type {
  MatchEvaluationResult,
  LaborEvaluation,
} from '../types/evaluation'


interface Props {
  listingId: string
  evaluation: MatchEvaluationResult
  labor: LaborEvaluation | null
}


export default function StartAutofill({
  listingId,
  evaluation,
  labor,
}: Props) {

  const [loading, setLoading] = useState(false)

  const [acknowledged, setAcknowledged] =
    useState(false)

  const [error, setError] =
    useState<string | null>(null)

  const [application, setApplication] =
    useState<PreparedApplication | null>(null)

  const [manual, setManual] = useState(false)


  const laborAllowed =
    labor?.compliant === true ||
    (
      labor?.compliant === null &&
      (
        labor?.status === 'no_matching_records' ||
        labor?.status === 'no_recent_records'
      )
    )

  const automaticallyEligible =
    evaluation.auto_apply_eligible === true &&
    laborAllowed

  const rejected =
    evaluation.auto_apply_eligible === false ||
    evaluation.failed_criteria.length > 0 ||
    labor?.compliant === false

  const requiresReview =
    !automaticallyEligible && !rejected


  async function handlePrepare() {

    if (!automaticallyEligible || loading) return

    setLoading(true)
    setError(null)

    try {

      const result = await prepareApplication(
        listingId,
      )

      setApplication(result)
      setManual(false)

    } catch (err) {

      setError(
        err instanceof Error
          ? err.message
          : 'Unable to prepare application.',
      )

    } finally {

      setLoading(false)

    }
  }


  async function handleManualApproval() {

    if (
      !requiresReview ||
      !acknowledged ||
      loading
    ) return

    setLoading(true)
    setError(null)

    try {

      const result = await approveManualAutofill(
        listingId,
        evaluation,
        labor,
      )

      setApplication(result)
      setManual(true)

    } catch (err) {

      setError(
        err instanceof Error
          ? err.message
          : 'Manual approval failed.',
      )

    } finally {

      setLoading(false)

    }
  }


  return (
    <section className="autofill-section">

      <h3>Application options</h3>

      {!application && (

        <button
          type="button"
          className="btn"
          disabled={
            !automaticallyEligible || loading
          }
          onClick={() => void handlePrepare()}
        >
          {loading && automaticallyEligible
            ? 'Preparing application...'
            : automaticallyEligible
              ? 'Prepare application for autofill'
              : 'Automatic eligibility unavailable'}
        </button>

      )}


      {rejected && (

        <p className="notice notice-hold">
          This job failed one or more matching
          requirements. Automated autofill
          is unavailable.
        </p>

      )}


      {requiresReview && !application && (

        <div className="evaluation-panel">

          <h3>Manual review and autofill</h3>

          <p>
            This job cannot be automatically
            approved because some evaluation
            information is unavailable.
          </p>

          <p>
            You may review the results and
            explicitly authorize autofill.
          </p>

          <ul>

            {evaluation.company_score === null && (
              <li>
                Company review information
                is unavailable.
              </li>
            )}

            {evaluation.match_score === null && (
              <li>
                Overall match score could
                not be calculated.
              </li>
            )}

            {evaluation.unknown_criteria.map(
              (criterion, index) => (
                <li key={`${criterion}-${index}`}>
                  Requires review: {criterion}
                </li>
              ),
            )}

            {labor?.compliant == null &&
              !evaluation.unknown_criteria.includes(
                'labor compliance',
              ) && (
                <li>
                  Labor compliance could not
                  be established.
                </li>
              )}

          </ul>

          <p className="quiet">
            Resume score:{' '}
            {evaluation.resume_score === null
              ? 'Unavailable'
              : `${evaluation.resume_score}%`}
          </p>

          <label className="manual-review-check">

            <input
              type="checkbox"
              checked={acknowledged}
              disabled={loading}
              onChange={(event) =>
                setAcknowledged(
                  event.target.checked,
                )
              }
            />

            <span>
              I have reviewed this job and
              understand that its matching
              requirements have not been fully
              verified. I authorize form autofill
              and will review all answers before
              submitting the application.
            </span>

          </label>

          <button
            type="button"
            className="btn"
            disabled={!acknowledged || loading}
            onClick={() =>
              void handleManualApproval()
            }
          >
            {loading
              ? 'Authorizing autofill...'
              : 'Approve manual autofill'}
          </button>

        </div>

      )}


      {error && (

        <p
          className="notice notice-hold"
          role="alert"
        >
          {error}
        </p>

      )}


      {application && (

        <div className="evaluation-panel">

          <h3>
            {manual
              ? 'Manual autofill authorized'
              : 'Application prepared'}
          </h3>

          {manual && (

            <p className="notice">
              Manual authorization does not change
              the automatic eligibility result.
              Approval is valid for up to 24 hours
              if the assessment remains unchanged.
            </p>

          )}

          <p>
            Your application is ready for
            browser extension autofill.
          </p>

          <ol>

            <li>
              Open the employer's application page.
            </li>

            <li>
              Open the Job-Overnight extension.
            </li>

            <li>
              Sign in using the same account.
            </li>

            <li>
              Click Start Autofill.
            </li>

            <li>
              Upload your resume and review
              all populated fields.
            </li>

            <li>
              Click Validate &amp; Save Results.
            </li>

            <li>
              Submit manually when satisfied.
            </li>

            <li>
              Confirm submission in the extension
              only after actually submitting.
            </li>

          </ol>

          <a
            className="btn"
            href={application.application_url}
            target="_blank"
            rel="noopener noreferrer"
          >
            Open application website
          </a>

          <p className="quiet">
            Application ID:{' '}
            {application.application_id}
          </p>

          <p className="quiet">
            Submission status:{' '}
            {application.submission_status.replaceAll(
              '_',
              ' ',
            )}
          </p>

        </div>

      )}

    </section>
  )
}
