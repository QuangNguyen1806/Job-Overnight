
import { lazy, Suspense } from 'react'

import type {
  JobEvaluationResult,
} from '../types/evaluation'

import './evaluation.css'
import StartAutofill from './StartAutofill'

const ResumeTailoring = lazy(
  () => import('./ResumeTailoring'),
)

interface Props {
  result: JobEvaluationResult
}

function formatScore(score: number | null) {
  return score === null
    ? 'Unavailable'
    : `${score}%`
}

function formatMoney(value?: number | null) {
  if (value === null || value === undefined) {
    return 'Unavailable'
  }

  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
  }).format(value)
}

export default function MatchEvaluation({
  result,
}: Props) {

  const { listing, match, company } = result

  const labor = company.labor

  const eligible =
    match.auto_apply_eligible === true

  const blocked =
    match.auto_apply_eligible === false

  const eligibilityLabel = eligible
    ? 'Eligible'
    : blocked
      ? 'Not eligible'
      : 'Review required'

  const laborLabel =
    labor?.status === 'no_matching_records'
      ? 'No matching employer records'
      : labor?.compliant === true
      ? 'No recorded recent violations'
      : labor?.compliant === false
        ? 'Recorded violations found'
        : 'Insufficient information'

  return (
    <section className="evaluation-result">

      <div className="evaluation-heading">
        <div>
          <h2>{listing.title}</h2>

          <p className="quiet">
            {listing.location || 'Location unavailable'}
          </p>
        </div>

        <span
          className={`stamp ${
            eligible ? 'stamp-pass' : 'stamp-hold'
          }`}
        >
          {eligibilityLabel}
        </span>
      </div>

      <div className="facts">
        <div className="fact">
          <span>Resume score</span>
          <strong>
            {match.resume_score === null &&
            listing.required_skills.length === 0
              ? 'No skills listed'
              : formatScore(match.resume_score)}
          </strong>
        </div>

        <div className="fact">
          <span>Company score</span>
          <strong>
            {formatScore(match.company_score)}
          </strong>
        </div>

        <div className="fact">
          <span>Overall match</span>
          <strong>
            {formatScore(match.match_score)}
          </strong>
        </div>
      </div>

      {listing.required_skills?.length > 0 && (
        <>
          <h3>Required skills</h3>

          <ul className="skill-list">
            {listing.required_skills.map(
              (skill, index) => (
                <li key={`${skill}-${index}`}>
                  {skill}
                </li>
              ),
            )}
          </ul>
        </>
      )}

      <h3>Labor compliance</h3>

      <div className="evaluation-panel">

        <p>
          <strong>{laborLabel}</strong>
        </p>

        {labor ? (
          <>
            <p className="quiet">
              Source: {labor.source}
            </p>

            <p className="quiet">
              Status: {labor.status.replaceAll('_', ' ')}
            </p>

            <dl className="evaluation-details">

              <dt>Assessment period</dt>
              <dd>
                {labor.lookback_years !== undefined
                  ? `${labor.lookback_years} years`
                  : 'Unavailable'}
              </dd>

              <dt>Matched enforcement cases</dt>
              <dd>
                {labor.cases_checked ?? 'Unavailable'}
              </dd>

              <dt>Recorded recent violations</dt>
              <dd>
                {labor.total_violations ?? 'Unavailable'}
              </dd>

              <dt>Back wages</dt>
              <dd>
                {formatMoney(labor.back_wages)}
              </dd>

              <dt>Penalties</dt>
              <dd>
                {formatMoney(labor.penalties)}
              </dd>

            </dl>

            {labor.detail && (
              <p className="quiet">
                {labor.detail}
              </p>
            )}

            {labor.status ===
              'no_matching_records' && (
                <p className="notice">
                  No matching employer records were found.
                  This does not establish labor compliance.
                </p>
            )}
          </>
        ) : (
          <p className="quiet">
            Labor assessment is unavailable.
          </p>
        )}
      </div>

      <h3>Mandatory requirements</h3>

      {match.failed_criteria.length > 0 && (
        <div className="evaluation-panel">
          <strong className="reason">
            Failed criteria
          </strong>

          <ul>
            {match.failed_criteria.map((criterion) => (
              <li key={criterion}>
                {criterion}
              </li>
            ))}
          </ul>
        </div>
      )}

      {match.unknown_criteria.length > 0 && (
        <div className="evaluation-panel">
          <strong>
            Criteria requiring review
          </strong>

          <ul>
            {match.unknown_criteria.map((criterion) => (
              <li key={criterion}>
                {criterion}
              </li>
            ))}
          </ul>
        </div>
      )}

      {match.failed_criteria.length === 0 &&
        match.unknown_criteria.length === 0 && (
          <p className="quiet">
            No failed or unknown mandatory
            criteria were reported.
          </p>
        )}

      <h3>Company evaluation</h3>

      <p className="quiet">
        {company.status}
      </p>

      {match.company_score === null && (
        <p className="notice">
          Insufficient company information
          is available to calculate a company score.
        </p>
      )}

      {company.score_source === 'ai_estimate' && (
        <p className="notice">
          No employee reviews yet: this score is an AI estimate from the
          job listing and public information about the company
          {company.confidence ? ` (${company.confidence} confidence)` : ''}.
          Check it against other sources before relying on it.
        </p>
      )}

      {Object.keys(company.breakdown).length > 0 && (
        <dl className="evaluation-details">
          {Object.entries(company.breakdown).map(
            ([category, score]) => (
              <div key={category}>
                <dt>{category}</dt>
                <dd>{score}%</dd>
              </div>
            ),
          )}
        </dl>
      )}

      {company.summary && (
        <p className="prose">
          {company.summary}
        </p>
      )}

      {company.warnings?.length > 0 && (
        <ul>
          {company.warnings.map((warning, index) => (
            <li key={index}>{warning}</li>
          ))}
        </ul>
      )}

      <h3>Evaluation explanation</h3>

        <p className="prose">
        {match.explanation}
        </p>

        <Suspense fallback={<p className="prose">Loading tailoring tools…</p>}>
          <ResumeTailoring
            key={listing.listing_id}
            listingId={listing.listing_id}
            jobTitle={listing.title}
          />
        </Suspense>

    <div className="actions">

        {listing.application_url && (
          <a
            className="btn btn-quiet"
            href={listing.application_url}
            target="_blank"
            rel="noopener noreferrer"
          >
            View original posting
          </a>
        )}

        <StartAutofill
        key={JSON.stringify([
            listing.listing_id,
            match,
            company.labor,
        ])}
        listingId={listing.listing_id}
        evaluation={match}
        labor={company.labor}
        />

      </div>

    </section>
  )
}
