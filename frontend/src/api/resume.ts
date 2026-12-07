
import { apiRequest, ApiError } from './client'

import type { SupplementalForm } from '../types/applicationPreferences'

import type {
  ResumeProfile,
  StoredResume,
  ResumeAnalysis,
  JobComparison,
  TailoredResume,
} from '../types/resume'

const BASE = '/api/resume'

export function getSupplementalQuestions() {
  return apiRequest<SupplementalForm>(
    `${BASE}/profile/supplemental-questions`,
  )
}

export async function getResume(
  signal?: AbortSignal
): Promise<StoredResume | null> {
  try {
    return await apiRequest<StoredResume>(
      `${BASE}/profile`,
      { signal }
    )
  } catch (error) {
    if (
      error instanceof ApiError &&
      error.status === 404
    ) {
      return null
    }

    throw error
  }
}

export function uploadResume(
  file: File
): Promise<StoredResume> {
  const body = new FormData()

  body.append('file', file)

  return apiRequest<StoredResume>(
    `${BASE}/profile`,
    {
      method: 'POST',
      body,
    }
  )
}

export function updateResume(
  profile: ResumeProfile
): Promise<StoredResume> {
  return apiRequest<StoredResume>(
    `${BASE}/profile`,
    {
      method: 'PUT',
      body: JSON.stringify(profile),
    }
  )
}

export function removeResume(): Promise<void> {
  return apiRequest<void>(
    `${BASE}/profile`,
    {
      method: 'DELETE',
    }
  )
}

export function analyzeResume(): Promise<ResumeAnalysis> {
  return apiRequest<ResumeAnalysis>(
    `${BASE}/profile/analyze`,
    {
      method: 'POST',
    }
  )
}

export function compareResume(
  jobListing: string
): Promise<JobComparison> {
  return apiRequest<JobComparison>(
    `${BASE}/profile/compare`,
    {
      method: 'POST',
      body: JSON.stringify({
        job_listing: jobListing,
      }),
    }
  )
}

export function tailorResume(
  listingId: string
): Promise<TailoredResume> {
  return apiRequest<TailoredResume>(
    `${BASE}/listings/${encodeURIComponent(listingId)}/tailor`,
    {
      method: 'POST',
    }
  )
}
