
import { useEffect, useState } from 'react'

import { getSupplementalQuestions } from '../api/resume'

import type {
  ApplicationPreferences,
  SupplementalForm,
} from '../types/applicationPreferences'

import {
  normalizeApplicationPreferences,
  readPreferencePath,
  writePreferencePath,
} from '../utils/applicationPreferences'

interface Props {
  value: ApplicationPreferences
  disabled?: boolean
  onChange: (next: ApplicationPreferences) => void
  formSchema?: SupplementalForm | null
}

function booleanSelectValue(value: unknown): string {
  if (value === true) return 'yes'
  if (value === false) return 'no'
  return ''
}

function parseBooleanSelect(value: string): boolean | null {
  if (value === 'yes') return true
  if (value === 'no') return false
  return null
}

export default function ApplicationPreferencesForm({
  value,
  disabled = false,
  onChange,
  formSchema,
}: Props) {
  const [form, setForm] = useState<SupplementalForm | null>(
    formSchema ?? null,
  )
  const [loadError, setLoadError] = useState<string | null>(null)

  useEffect(() => {
    if (formSchema) {
      setForm(formSchema)
      setLoadError(null)
      return
    }

    let active = true

    async function load() {
      try {
        const result = await getSupplementalQuestions()
        if (!active) return
        setForm(result)
        setLoadError(null)
      } catch (error) {
        if (!active) return
        setLoadError(
          error instanceof Error
            ? error.message
            : 'Unable to load application questions.',
        )
      }
    }

    void load()

    return () => {
      active = false
    }
  }, [formSchema])

  const prefs = normalizeApplicationPreferences(value)

  function update(path: string, raw: unknown) {
    onChange(writePreferencePath(prefs, path, raw))
  }

  if (loadError) {
    return (
      <p className="notice notice-hold" role="alert">
        {loadError}
      </p>
    )
  }

  if (!form) {
    return (
      <p className="quiet">
        Loading application questions…
      </p>
    )
  }

  return (
    <section className="preferences-form">
      <h2>Application answers beyond your resume</h2>

      <p className="prose">{form.intro}</p>

      <p className="quiet">
        Skip anything you are not ready to answer. Blank
        values stay off autofill so the employer form can
        ask you directly.
      </p>

      {form.sections.map((section) => (
        <fieldset
          key={section.id}
          className="preferences-section"
          disabled={disabled}
        >
          <legend>
            <h3>{section.title}</h3>
          </legend>

          {section.description && (
            <p className="quiet">{section.description}</p>
          )}

          <div className="form">
            {section.fields.map((field) => {
              const fieldValue = readPreferencePath(
                prefs,
                field.path,
              )

              if (field.field_type === 'boolean') {
                return (
                  <label key={field.path}>
                    {field.label}
                    <select
                      value={booleanSelectValue(fieldValue)}
                      onChange={(event) =>
                        update(
                          field.path,
                          parseBooleanSelect(
                            event.target.value,
                          ),
                        )
                      }
                    >
                      <option value="">Skip for now</option>
                      <option value="yes">Yes</option>
                      <option value="no">No</option>
                    </select>
                    {field.help_text && (
                      <span className="quiet">
                        {field.help_text}
                      </span>
                    )}
                  </label>
                )
              }

              if (field.field_type === 'select') {
                return (
                  <label key={field.path}>
                    {field.label}
                    <select
                      value={String(fieldValue ?? '')}
                      onChange={(event) =>
                        update(
                          field.path,
                          event.target.value || null,
                        )
                      }
                    >
                      <option value="">Skip for now</option>
                      {(field.options ?? []).map((option) => (
                        <option key={option} value={option}>
                          {option.replaceAll('_', ' ')}
                        </option>
                      ))}
                    </select>
                    {field.help_text && (
                      <span className="quiet">
                        {field.help_text}
                      </span>
                    )}
                  </label>
                )
              }

              if (field.field_type === 'textarea') {
                return (
                  <label key={field.path}>
                    {field.label}
                    <textarea
                      rows={4}
                      value={String(fieldValue ?? '')}
                      onChange={(event) =>
                        update(field.path, event.target.value)
                      }
                    />
                    {field.help_text && (
                      <span className="quiet">
                        {field.help_text}
                      </span>
                    )}
                  </label>
                )
              }

              if (field.field_type === 'skills_map') {
                return (
                  <label key={field.path}>
                    {field.label}
                    <textarea
                      rows={4}
                      value={String(fieldValue ?? '')}
                      onChange={(event) =>
                        update(field.path, event.target.value)
                      }
                    />
                    {field.help_text && (
                      <span className="quiet">
                        {field.help_text}
                      </span>
                    )}
                  </label>
                )
              }

              const inputType =
                field.field_type === 'number'
                  ? 'number'
                  : field.field_type === 'date'
                    ? 'date'
                    : 'text'

              return (
                <label key={field.path}>
                  {field.label}
                  <input
                    type={inputType}
                    value={
                      field.field_type === 'number'
                        ? fieldValue === null ||
                            fieldValue === undefined
                          ? ''
                          : String(fieldValue)
                        : String(fieldValue ?? '')
                    }
                    onChange={(event) => {
                      if (field.field_type === 'number') {
                        const parsed = Number(event.target.value)
                        update(
                          field.path,
                          event.target.value === '' ||
                            !Number.isFinite(parsed)
                            ? null
                            : parsed,
                        )
                        return
                      }

                      update(
                        field.path,
                        event.target.value || null,
                      )
                    }}
                  />
                  {field.help_text && (
                    <span className="quiet">
                      {field.help_text}
                    </span>
                  )}
                </label>
              )
            })}
          </div>
        </fieldset>
      ))}
    </section>
  )
}