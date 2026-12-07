import { apiRequest } from './client'

import type {
  CheckIn,
  FrequencyIn,
  FeedbackIn,
} from '../types/checkin'

export function getCheckIns(userId: string) {
  return apiRequest<CheckIn[]>(
    `/users/${userId}/checkins`,
  )
}

export function scheduleCheckIn(userId: string) {
  return apiRequest<CheckIn>(
    `/users/${userId}/checkins`,
    {
      method: 'POST',
    },
  )
}

export function updateCheckInFrequency(
  userId: string,
  frequency: number,
) {
  const body: FrequencyIn = {
    frequency_in_days: frequency,
  }

  return apiRequest<CheckIn>(
    `/users/${userId}/checkins/frequency`,
    {
      method: 'PUT',
      body: JSON.stringify(body),
    },
  )
}

export function submitCheckInFeedback(
  checkInId: string,
  feedback: string,
) {
  const body: FeedbackIn = {
    feedback,
  }

  return apiRequest<CheckIn>(
    `/checkins/${checkInId}/feedback`,
    {
      method: 'POST',
      body: JSON.stringify(body),
    },
  )
}