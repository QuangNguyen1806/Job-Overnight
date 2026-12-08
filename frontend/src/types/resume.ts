import type { ApplicationPreferences } from './applicationPreferences'

export type DegreeLevel =
  | 'High School'
  | "Associate's Degree"
  | "Bachelor's Degree"
  | "Master's Degree"
  | 'Doctorate'
  | 'Certificate'
  | 'Other'

export type EmploymentType =
  | 'Full-time'
  | 'Part-time'
  | 'Internship'
  | 'Contract'
  | 'Freelance'
  | 'Other'

export interface Address {
  street_address: string | null
  city: string | null
  state: string | null
  zip_code: string | null
  country: string | null
}

export interface Education {
  institution: string
  degree: DegreeLevel | null
  degree_title: string | null
  field_of_study: string | null
  start_date: string | null
  end_date: string | null
  currently_enrolled: boolean | null
  gpa: string | null
  coursework: string[]
  honors: string[]
}

export interface Experience {
  company: string
  position: string
  employment_type: EmploymentType | null
  location: string | null
  start_date: string | null
  end_date: string | null
  currently_employed: boolean | null
  responsibilities: string[]
  achievements: string[]
  technologies: string[]
}

export interface Project {
  name: string
  description: string | null
  technologies: string[]
  responsibilities: string[]
  achievements: string[]
  url: string | null
}

export interface Certification {
  name: string
  issuer: string | null
  date: string | null
  expires: string | null
  credential_url: string | null
}

export interface LanguageSkill {
  language: string
  proficiency: string | null
}

export interface Award {
  name: string
  issuer: string | null
  date: string | null
}

export interface Activity {
  organization: string
  role: string | null
  start_date: string | null
  end_date: string | null
}

export interface ResumeProfile {
  name: string | null
  first_name: string | null
  middle_name: string | null
  last_name: string | null

  email: string | null
  phone: string | null
  phone_region: string | null
  phone_country_code: string | null

  location: string | null
  address: Address

  linkedin: string | null
  github: string | null
  portfolio: string | null

  professional_summary: string | null

  education: Education[]
  experience: Experience[]
  projects: Project[]

  technical_skills: string[]
  soft_skills: string[]

  certifications: Certification[]
  languages: LanguageSkill[]
  awards: Award[]
  activities: Activity[]
  application_preferences?: ApplicationPreferences
}

export interface StoredResume {
  profile_id: string
  profile: ResumeProfile
}

export interface Weakness {
  section: string
  issue: string
  severity: 'low' | 'medium' | 'high'
  recommendation: string
}

export interface ResumeAnalysis {
  overall_score: number
  summary: string
  category_scores: Record<string, number>
  strengths: string[]
  weaknesses: Weakness[]
  missing_information: string[]
  improvements: unknown[]
}

export interface RequirementMatch {
  requirement: string
  category:
    | 'technical_skill'
    | 'soft_skill'
    | 'education'
    | 'experience'
    | 'certification'
    | 'other'
  importance: 'required' | 'preferred' | 'unspecified'
  status:
    | 'matched'
    | 'partially_matched'
    | 'not_demonstrated'
    | 'not_assessable'
  evidence: string | null
  explanation: string
}

export interface SkillGap {
  skill: string
  priority: 'high' | 'medium' | 'low'
  gap_type: 'not_demonstrated' | 'insufficient_evidence'
  explanation: string
  recommendation: string
}

export interface JobComparison {
  overall_score: number | null
  required_score: number | null
  preferred_score: number | null
  summary: string
  strengths: string[]
  matched_requirements: RequirementMatch[]
  partially_matched_requirements: RequirementMatch[]
  missing_requirements: RequirementMatch[]
  unassessed_requirements: RequirementMatch[]
  skill_gaps: SkillGap[]
  improvements: unknown[]
}

export interface TailoredResume {
  tailored_resume: string
  highlighted_skills: string[]
  highlighted_experience: string[]
  status: string
}
