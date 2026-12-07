
export interface ApplicationPreferences {
  preferred_job_titles?: string[]
  preferred_employment_types?: string[]
  preferred_locations?: string[]
  work_authorization?: {
    country?: string | null
    legally_authorized_to_work?: boolean | null
    requires_sponsorship_now?: boolean | null
    requires_sponsorship_in_future?: boolean | null
    visa_status?: string | null
    visa_expires?: string | null
  }
  work_arrangement?: {
    remote?: boolean | null
    hybrid?: boolean | null
    on_site?: boolean | null
    willing_to_relocate?: boolean | null
    willing_to_travel?: boolean | null
    max_travel_percentage?: number | null
    able_to_commute?: boolean | null
  }
  compensation?: {
    currency?: string | null
    desired_annual_salary?: number | null
    minimum_annual_salary?: number | null
    salary_negotiable?: boolean | null
  }
  availability?: {
    available_start_date?: string | null
    start_date_flexible?: boolean | null
    notice_period?: string | null
    available_full_time?: boolean | null
    available_part_time?: boolean | null
  }
  contact?: {
    preferred_contact_method?: string | null
    best_time_to_contact?: string | null
    text_messages_ok?: boolean | null
    phone_type?: string | null
    preferred_name?: string | null
    pronouns?: string | null
    timezone?: string | null
  }
  application_source?: {
    source?: string | null
    source_details?: string | null
  }
  qualifications?: {
    years_of_professional_experience?: number | null
    highest_education_level?: string | null
    currently_enrolled?: boolean | null
  }
  background?: {
    took_sat?: boolean | null
    took_act?: boolean | null
    took_gre?: boolean | null
    has_graduate_degree?: boolean | null
    has_doctorate?: boolean | null
    security_clearance?:
      | 'none'
      | 'active'
      | 'expired'
      | 'prefer_not_to_say'
      | null
    can_perform_essential_functions?: boolean | null
    has_drivers_license?: boolean | null
    years_experience_by_skill?: Record<string, number>
  }
  additional_information?: {
    portfolio_url?: string | null
    cover_letter_template?: string | null
    references_available?: boolean | null
    over_18?: boolean | null
  }
}

export type SupplementalFieldType =
  | 'text'
  | 'date'
  | 'number'
  | 'boolean'
  | 'select'
  | 'textarea'
  | 'skills_map'

export interface SupplementalField {
  path: string
  label: string
  field_type: SupplementalFieldType
  help_text?: string | null
  optional?: boolean
  options?: string[] | null
}

export interface SupplementalSection {
  id: string
  title: string
  description?: string | null
  fields: SupplementalField[]
}

export interface SupplementalForm {
  intro: string
  sections: SupplementalSection[]
}