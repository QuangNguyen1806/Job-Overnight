export type CheckInStatus =
  | 'pending'
  | 'sent'
  | 'completed'
  | 'failed'

export interface CheckIn {
  check_in_id: string
  due_date: string
  completion_status: CheckInStatus
  frequency_in_days: number
  user_feedback: string | null
}

export interface FrequencyIn {
  frequency_in_days: number
}

export interface FeedbackIn {
  feedback: string
}