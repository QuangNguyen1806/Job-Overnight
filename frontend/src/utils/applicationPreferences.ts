import type { ApplicationPreferences } from '../types/applicationPreferences'

export function emptyApplicationPreferences(): ApplicationPreferences {
  return {
    preferred_job_titles: [],
    preferred_employment_types: [],
    preferred_locations: [],
    work_authorization: {},
    work_arrangement: {},
    compensation: {},
    availability: {},
    contact: {},
    application_source: {},
    qualifications: {},
    background: {
      years_experience_by_skill: {},
    },
    additional_information: {},
  }
}

export function normalizeApplicationPreferences(
  value: ApplicationPreferences | null | undefined,
): ApplicationPreferences {
  if (!value) {
    return emptyApplicationPreferences()
  }

  return {
    ...emptyApplicationPreferences(),
    ...value,
    background: {
      years_experience_by_skill: {},
      ...value.background,
    },
  }
}

function splitList(value: string): string[] {
  return value
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
}

export function readPreferencePath(
  prefs: ApplicationPreferences,
  path: string,
): unknown {
  if (
    path === 'preferred_job_titles' ||
    path === 'preferred_employment_types' ||
    path === 'preferred_locations'
  ) {
    const list = prefs[path]
    return Array.isArray(list) ? list.join(', ') : ''
  }

  const parts = path.split('.')
  let current: unknown = prefs

  for (const part of parts) {
    if (
      current === null ||
      current === undefined ||
      typeof current !== 'object'
    ) {
      return undefined
    }
    current = (current as Record<string, unknown>)[part]
  }

  if (path === 'background.years_experience_by_skill') {
    const map = current as Record<string, number> | undefined
    if (!map) return ''
    return Object.entries(map)
      .map(([skill, years]) => `${skill}: ${years}`)
      .join('\n')
  }

  return current
}

export function writePreferencePath(
  prefs: ApplicationPreferences,
  path: string,
  raw: unknown,
): ApplicationPreferences {
  const next = normalizeApplicationPreferences(prefs)

  if (path === 'preferred_job_titles') {
    next.preferred_job_titles = splitList(String(raw ?? ''))
    return next
  }

  if (path === 'preferred_employment_types') {
    next.preferred_employment_types = splitList(String(raw ?? ''))
    return next
  }

  if (path === 'preferred_locations') {
    next.preferred_locations = splitList(String(raw ?? ''))
    return next
  }

  if (path === 'background.years_experience_by_skill') {
    const map: Record<string, number> = {}
    for (const line of String(raw ?? '').split('\n')) {
      const trimmed = line.trim()
      if (!trimmed) continue
      const [skill, yearsText] = trimmed.split(':')
      if (!skill?.trim()) continue
      const years = Number(yearsText?.trim())
      if (Number.isFinite(years)) {
        map[skill.trim()] = years
      }
    }
    next.background = {
      ...next.background,
      years_experience_by_skill: map,
    }
    return next
  }

  const parts = path.split('.')
  const leaf = parts.pop()
  if (!leaf) return next

  let current: Record<string, unknown> = next as Record<string, unknown>

  for (const part of parts) {
    const existing = current[part]
    if (
      existing === null ||
      existing === undefined ||
      typeof existing !== 'object' ||
      Array.isArray(existing)
    ) {
      current[part] = {}
    }
    current = current[part] as Record<string, unknown>
  }

  if (raw === '' || raw === undefined) {
    current[leaf] = null
  } else {
    current[leaf] = raw
  }

  return next
}