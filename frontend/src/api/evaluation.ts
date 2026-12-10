import { apiRequest } from './client'

import type {
  JobListing,
  CompanyEvaluation,
  MatchEvaluationResult,
  JobEvaluationResult,
} from '../types/evaluation'

export function importJob(url: string) {
  return apiRequest<JobListing>('/api/jobs/import', {
    method: 'POST',
    body: JSON.stringify({ url }),
  })
}

export function getJob(listingId: string) {
  return apiRequest<JobListing>(
    `/api/jobs/${listingId}`,
  )
}

export function evaluateMatch(
  userId: string,
  listingId: string,
) {
  return apiRequest<MatchEvaluationResult>(
    `/users/${userId}/listings/${listingId}/evaluation`,
    {
      method: 'POST',
    },
  )
}

export function evaluateCompany(
  userId: string,
  listingId: string,
) {
  return apiRequest<CompanyEvaluation>(
    `/users/${userId}/listings/${listingId}/company-evaluation`,
  )
}

export async function evaluateImportedJob(
  userId: string,
  url: string,
): Promise<JobEvaluationResult> {

  const listing = await importJob(url)

  if (!listing.listing_id) {
    throw new Error(
      'The backend did not return a listing ID.',
    )
  }

  const match = await evaluateMatch(
    userId,
    listing.listing_id,
  )

  const company =
    match.company_evaluation ??
    (await evaluateCompany(userId, listing.listing_id))

  return {
    listing,
    match,
    company,
  }
}