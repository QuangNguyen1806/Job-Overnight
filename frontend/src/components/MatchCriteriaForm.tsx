
import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'

import { useCriteria } from '../hooks/useCriteria'

import type {
  MandatoryRequirement,
} from '../types/criteria'

import './criteria.css'


const ARRANGEMENTS = [
  { value: 'remote', label: 'Remote' },
  { value: 'hybrid', label: 'Hybrid' },
  { value: 'onsite', label: 'On-site' },
]

const EMPLOYMENT_TYPES = [
  { value: 'fulltime', label: 'Full-time' },
  { value: 'parttime', label: 'Part-time' },
  { value: 'internship', label: 'Internship' },
  { value: 'contract', label: 'Contract' },
]

const MANAGED_FIELDS = new Set([
  'work_arrangement',
  'employment_type',
  'location',
  'title',
  'qualifications',
])


function getValues(
  requirements: MandatoryRequirement[],
  field: string,
): string[] {

  const requirement = requirements.find(
    (item) => item.field === field,
  )

  if (!requirement) return []

  if (Array.isArray(requirement.equals)) {
    return requirement.equals
  }

  return typeof requirement.equals === 'string'
    ? [requirement.equals]
    : []
}


function toggleValue(
  values: string[],
  value: string,
) {
  return values.includes(value)
    ? values.filter((item) => item !== value)
    : [...values, value]
}


type CriteriaApi = ReturnType<typeof useCriteria>

export default function MatchCriteriaForm({
  criteriaApi,
}: {
  criteriaApi?: CriteriaApi
}) {

  const fallback = useCriteria({ defer: Boolean(criteriaApi) })
  const {
    criteria,
    loading,
    saving,
    error,
    success,
    load,
    save,
  } = criteriaApi ?? fallback

  const [minimumSalary, setMinimumSalary] =
    useState('')

  const [minimumScore, setMinimumScore] =
    useState(50)

  const [arrangements, setArrangements] =
    useState<string[]>([])

  const [employmentTypes, setEmploymentTypes] =
    useState<string[]>([])

  const [location, setLocation] = useState('')

  const [title, setTitle] = useState('')

  const [
    requireQualifications,
    setRequireQualifications,
  ] = useState(false)

  const [validationError, setValidationError] =
    useState<string | null>(null)


  useEffect(() => {

    if (!criteria) return

    setMinimumSalary(
      criteria.minimum_salary === null
        ? ''
        : String(criteria.minimum_salary),
    )

    setMinimumScore(
      criteria.minimum_match_score ?? 50,
    )

    const requirements =
      criteria.mandatory_requirements ?? []

    setArrangements(
      getValues(requirements, 'work_arrangement'),
    )

    setEmploymentTypes(
      getValues(requirements, 'employment_type'),
    )

    setLocation(
      getValues(requirements, 'location').join(', '),
    )

    setTitle(
      getValues(requirements, 'title').join(', '),
    )

    setRequireQualifications(
      requirements.some(
        (item) =>
          item.field === 'qualifications' &&
          item.equals === true,
      ),
    )

  }, [criteria])


  async function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {

    event.preventDefault()
    setValidationError(null)

    if (
      !Number.isInteger(minimumScore) ||
      minimumScore < 50 ||
      minimumScore > 100
    ) {
      setValidationError(
        'Minimum match score must be between 50 and 100.',
      )
      return
    }

    const salary =
      minimumSalary.trim() === ''
        ? null
        : Number(minimumSalary)

    if (
      salary !== null &&
      (!Number.isFinite(salary) || salary < 0)
    ) {
      setValidationError(
        'Minimum salary must be a valid positive amount or zero.',
      )
      return
    }

    // Preserve requirements not managed by this form.
    const requirements: MandatoryRequirement[] =
      (criteria?.mandatory_requirements ?? [])
        .filter(
          (item) => !MANAGED_FIELDS.has(item.field),
        )

    if (arrangements.length > 0) {
      requirements.push({
        field: 'work_arrangement',
        equals: arrangements,
      })
    }

    if (employmentTypes.length > 0) {
      requirements.push({
        field: 'employment_type',
        equals: employmentTypes,
      })
    }

    if (location.trim()) {
      requirements.push({
        field: 'location',
        equals: location
          .split(',')
          .map((item) => item.trim())
          .filter(Boolean),
      })
    }

    if (title.trim()) {
      requirements.push({
        field: 'title',
        equals: title
          .split(',')
          .map((item) => item.trim())
          .filter(Boolean),
      })
    }

    if (requireQualifications) {
      requirements.push({
        field: 'qualifications',
        equals: true,
      })
    }

    await save({
      minimum_salary: salary,
      minimum_match_score: minimumScore,

      // Preserve employee review preferences.
      work_preference:
        criteria?.work_preference ?? {},

      mandatory_requirements: requirements,
    })
  }


  if (loading) {
    return (
      <section className="criteria-section">
        <h2>Job matching preferences</h2>
        <p className="quiet">
          Loading matching preferences...
        </p>
      </section>
    )
  }


  if (!criteria && error) {
    return (
      <section className="criteria-section">
        <h2>Job matching preferences</h2>

        <p className="notice notice-hold" role="alert">
          {error}
        </p>

        <button
          type="button"
          className="btn btn-quiet"
          onClick={() => void load()}
        >
          Retry
        </button>
      </section>
    )
  }


  return (
    <section className="criteria-section">

      <h2>Job matching preferences</h2>

      <p className="lede">
        Configure the minimum requirements a job
        must satisfy before it can qualify for
        automatic application.
      </p>

      <form
        className="form"
        onSubmit={handleSubmit}
      >

        <fieldset disabled={saving}>

          <label>
            Minimum annual salary ($)

            <input
              type="number"
              min={0}
              step="0.01"
              placeholder="No minimum salary"
              value={minimumSalary}
              onChange={(event) =>
                setMinimumSalary(event.target.value)
              }
            />

          </label>

          <p className="quiet">
            Leave blank if you have no minimum
            salary requirement.
          </p>

          <div className="criteria-threshold">

            <label htmlFor="minimum-match-score">
              Minimum match score
            </label>

            <strong>{minimumScore}%</strong>

          </div>

          <input
            id="minimum-match-score"
            type="range"
            min={50}
            max={100}
            step={1}
            value={minimumScore}
            onChange={(event) =>
              setMinimumScore(
                Number(event.target.value),
              )
            }
          />

          <div className="criteria-range-labels">
            <span>50%</span>
            <span>100%</span>
          </div>

          <h3>Work arrangement</h3>

          <p className="quiet">
            Select all acceptable arrangements.
            Leave all unchecked for no restriction.
          </p>

          <div className="criteria-options">

            {ARRANGEMENTS.map((option) => (
              <label key={option.value}>

                <input
                  type="checkbox"
                  checked={arrangements.includes(
                    option.value,
                  )}
                  onChange={() =>
                    setArrangements((previous) =>
                      toggleValue(
                        previous,
                        option.value,
                      ),
                    )
                  }
                />

                {option.label}

              </label>
            ))}

          </div>

          <h3>Employment type</h3>

          <div className="criteria-options">

            {EMPLOYMENT_TYPES.map((option) => (
              <label key={option.value}>

                <input
                  type="checkbox"
                  checked={employmentTypes.includes(
                    option.value,
                  )}
                  onChange={() =>
                    setEmploymentTypes((previous) =>
                      toggleValue(
                        previous,
                        option.value,
                      ),
                    )
                  }
                />

                {option.label}

              </label>
            ))}

          </div>

          <label>
            Acceptable locations

            <input
              type="text"
              placeholder="New York, Boston"
              value={location}
              onChange={(event) =>
                setLocation(event.target.value)
              }
            />

          </label>

          <p className="quiet">
            Separate alternative locations with commas.
          </p>

          <label>
            Preferred job titles

            <input
              type="text"
              placeholder="Software Engineer, Security Analyst"
              value={title}
              onChange={(event) =>
                setTitle(event.target.value)
              }
            />

          </label>

          <p className="quiet">
            Separate alternative job titles with commas.
          </p>

          <h3>Qualifications</h3>

          <div className="criteria-options">

            <label>

              <input
                type="checkbox"
                checked={requireQualifications}
                onChange={(event) =>
                  setRequireQualifications(
                    event.target.checked,
                  )
                }
              />

              Require all listed technical skills

            </label>

          </div>

          <h3>Labor compliance</h3>

          <p className="notice">
            Available Department of Labor enforcement
            records are checked automatically.
            Missing information may require manual review.
          </p>

          <div className="actions">

            <button
              type="submit"
              className="btn"
              disabled={saving}
            >
              {saving
                ? 'Saving preferences...'
                : 'Save matching preferences'}
            </button>

            <button
              type="button"
              className="btn btn-quiet"
              disabled={saving}
              onClick={() => {
                setValidationError(null)
                void load()
              }}
            >
              Reset unsaved changes
            </button>

          </div>

        </fieldset>

        {(validationError || error) && (
          <p
            className="notice notice-hold"
            role="alert"
          >
            {validationError || error}
          </p>
        )}

        {success && (
          <p className="notice" role="status">
            {success}
          </p>
        )}

      </form>

    </section>
  )
}
