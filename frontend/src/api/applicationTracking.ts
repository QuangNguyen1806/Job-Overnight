
import { apiRequest } from './client'

import type {
  ApplicationList,
  ApplicationSummary,
  ApplicationDetail,
  ApplicationFields,
  ApplicationStatus,
  SubmissionStatus,
} from '../types/applicationTracking'

interface ApplicationFilters {
  status?: ApplicationStatus
  submission_status?: SubmissionStatus
  limit?: number
  offset?: number
}

export function getApplications(
  filters: ApplicationFilters = {},
) {
  const params = new URLSearchParams()

  if (filters.status) {
    params.set('status', filters.status)
  }

  if (filters.submission_status) {
    params.set(
      'submission_status',
      filters.submission_status,
    )
  }

  params.set('limit', String(filters.limit ?? 20))
  params.set('offset', String(filters.offset ?? 0))

  return apiRequest<ApplicationList>(
    `/api/applications?${params.toString()}`,
  )
}

export function getApplicationSummary() {
  return apiRequest<ApplicationSummary>(
    '/api/applications/summary',
  )
}

export function getApplicationDetails(
  applicationId: string,
) {
  return apiRequest<ApplicationDetail>(
    `/api/applications/${applicationId}`,
  )
}

export function getApplicationFields(
  applicationId: string,
) {
  return apiRequest<ApplicationFields>(
    `/api/applications/${applicationId}/fields`,
  )
}
