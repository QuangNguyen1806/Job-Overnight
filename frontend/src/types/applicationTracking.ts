
export type ApplicationStatus =
  | 'draft'
  | 'pending_review'
  | 'approved'
  | 'discarded'

export type AutofillStatus =
  | 'not_started'
  | 'form_detected'
  | 'data_retrieved'
  | 'mapping_fields'
  | 'populating_form'
  | 'review_required'
  | 'ready_for_review'
  | 'completed'
  | 'error'

export type SubmissionStatus =
  | 'not_submitted'
  | 'submitted'
  | 'failed'

export interface ApplicationTracking {
  application_id: string
  listing_id: string

  job_title: string
  company_name: string | null
  location: string | null
  application_url: string | null

  status: ApplicationStatus
  autofill_status: AutofillStatus
  submission_status: SubmissionStatus

  created_at: string
  updated_at: string
  submitted_at: string | null

  last_error: string | null
}

export interface ApplicationList {
  total: number
  limit: number
  offset: number
  applications: ApplicationTracking[]
}

export interface ApplicationSummary {
  total_applications: number
  submitted: number
  not_submitted: number
  drafts: number
  pending_review: number
  approved: number
  discarded: number
  failed_submissions: number
  autofill_errors: number
}

export interface ApplicationDetail
  extends ApplicationTracking {
  resume_uploaded: boolean | null
  total_fields: number
  populated_fields: number
  verified_fields: number
  manual_review_count: number
}

export interface ApplicationField {
  field_id: string
  field_name: string
  type: string | null
  role: string | null
  required_field: boolean
  options: string[]
  typeahead: boolean | null
  value: unknown

  validation_status:
    | 'pending'
    | 'valid'
    | 'invalid'
    | 'manual_entry_required'

  review_reason: string | null
}

export interface ApplicationFields {
  application_id: string
  fields: ApplicationField[]
}
