export interface PreparedApplication {
  application_id: string
  listing_id: string
  application_url: string

  status:
    | 'draft'
    | 'pending_review'
    | 'approved'
    | 'discarded'

  autofill_status: string

  submission_status:
    | 'not_submitted'
    | 'submitted'
    | 'failed'

  message?: string
}