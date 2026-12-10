export interface JobListing {
  listing_id: string
  company_id: string | null
  title: string
  description: string | null
  required_skills: string[]
  salary: number | string | null
  application_url: string | null
  location: string | null
}

export interface LaborEvaluation {
  compliant: boolean | null
  source: string
  status: string
  lookback_years?: number
  cases_checked?: number
  recent_cases?: number
  unknown_cases?: number
  violation_cases?: number[]
  total_violations?: number
  back_wages?: number | null
  penalties?: number | null
  detail?: string
}

export interface CompanyEvaluation {
  company_score: number | null
  score_source?: 'reviews' | 'ai_estimate' | null
  confidence?: 'low' | 'medium' | 'high' | null
  breakdown: Record<string, number>
  status: string
  labor: LaborEvaluation | null
  summary: string | null
  warnings: string[]
}

export interface MatchEvaluationResult {
  match_score: number | null
  resume_score: number | null
  company_score: number | null
  failed_criteria: string[]
  unknown_criteria: string[]
  auto_apply_eligible: boolean | null
  explanation: string
  company_evaluation?: CompanyEvaluation | null
  labor?: LaborEvaluation | null
}

export interface JobEvaluationResult {
  listing: JobListing
  match: MatchEvaluationResult
  company: CompanyEvaluation
}