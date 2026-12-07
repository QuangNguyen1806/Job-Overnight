import { apiRequest } from './client'

import type {
  PreparedApplication,
} from '../types/application'

import type {
  MatchEvaluationResult,
  LaborEvaluation,
} from '../types/evaluation'

export function prepareApplication(listingId: string) {

  return apiRequest<PreparedApplication>(
    '/api/applications/prepare',
    {
      method: 'POST',

      body: JSON.stringify({
        listing_id: listingId,
      }),
    },
  )
}

export function getApplicationStatus(
  applicationId: string,
) {

  return apiRequest<PreparedApplication>(
    `/api/applications/${applicationId}/status`,
  )
}

export function approveManualAutofill(
  listingId: string,
  evaluation: MatchEvaluationResult,
  labor: LaborEvaluation | null,
) {
  return apiRequest<PreparedApplication>(
    '/api/applications/manual-approval',
    {
      method: 'POST',
      body: JSON.stringify({
        listing_id: listingId,
        acknowledged: true,
        reviewed_evaluation: evaluation,
        reviewed_labor: labor,
      }),
    },
  )
}