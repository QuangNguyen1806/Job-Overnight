export type WorkArrangement =
  | 'remote'
  | 'hybrid'
  | 'onsite'

export type EmploymentType =
  | 'fulltime'
  | 'parttime'
  | 'internship'
  | 'contract'

export type RequirementValue =
  | string
  | number
  | boolean
  | string[]

export interface MandatoryRequirement {
  field: string
  equals: RequirementValue
}

export interface MatchCriteria {
  criteria_id?: string
  user_id?: string
  minimum_salary: number | string | null
  minimum_match_score: number
  work_preference: Record<string, unknown>
  mandatory_requirements: MandatoryRequirement[]
}

export interface MatchCriteriaInput {
  minimum_salary: number | null
  minimum_match_score: number
  work_preference: Record<string, unknown>
  mandatory_requirements: MandatoryRequirement[]
}