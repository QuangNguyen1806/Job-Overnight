
import { apiRequest } from './client'

import type {
  ApplicationList,
  ApplicationSummary,
  ApplicationDetail,
  ApplicationFields,
  ApplicationStatus,
  AutofillStatus,
  SubmissionStatus,
} from '../types/applicationTracking'

export interface SubmissionConfirmation {
  application_id: string
  listing_id: string
  status: ApplicationStatus
  autofill_status: AutofillStatus
  submission_status: SubmissionStatus
  message: string | null
}

export function confirmBlockReason(application: {
  status: ApplicationStatus
  autofill_status: AutofillStatus
  submission_status: SubmissionStatus
}): string | null {
  if (application.submission_status === 'submitted') {
    return null
  }

  if (
    (
      application.status !== 'pending_review' &&
      application.status !== 'approved'
    ) ||
    application.submission_status !== 'not_submitted'
  ) {
    return 'Application is not awaiting submission.'
  }

  if (
    application.autofill_status !== 'review_required' &&
    application.autofill_status !== 'ready_for_review' &&
    application.autofill_status !== 'completed'
  ) {
    return 'Autofill review has not been completed.'
  }

  return null
}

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

export function confirmSubmission(applicationId: string) {
  return apiRequest<SubmissionConfirmation>(
    `/api/applications/${applicationId}/confirm-submission`,
    {
      method: 'POST',
      body: JSON.stringify({ confirmed: true }),
    },
  )
}
