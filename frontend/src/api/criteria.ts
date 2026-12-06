import { apiRequest } from './client'

import type {
  MatchCriteria,
  MatchCriteriaInput,
} from '../types/criteria'

export function getCriteria() {
  return apiRequest<MatchCriteria>('/api/criteria')
}

export function updateCriteria(
  criteria: MatchCriteriaInput,
) {
  return apiRequest<MatchCriteria>('/api/criteria', {
    method: 'PUT',
    body: JSON.stringify(criteria),
  })
}